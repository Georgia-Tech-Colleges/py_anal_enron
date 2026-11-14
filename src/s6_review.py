"""Stage 6. Export review sheets, merge two reviewers, Cohen's kappa, pick five."""

import csv
from pathlib import Path

import pyarrow as pa

from src.common import REPORTS, ROOT, connect, load_yaml, update_stats
from src.review_util import (
    cohen_kappa,
    merged_checklist,
    parse_yes,
    pick_final,
    qualifies,
    rank_key,
)

LABELS = ROOT / "labels"
EXPORT_COLUMNS = [
    "rank",
    "message_id",
    "subject",
    "sender",
    "date",
    "hits",
    "preview",
    "scheme",
    "people",
    "time",
    "conduct",
    "notes",
]
CHECKLIST = ("scheme", "people", "time", "conduct")


def _read_csv(path):
    if not path.exists():
        return []
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def _has_labels(rows):
    if not rows:
        return False
    for row in rows:
        if any(parse_yes(row.get(col)) is not None for col in CHECKLIST):
            return True
    return False


def _index_by_id(rows):
    return {row["message_id"]: row for row in rows if row.get("message_id")}


def _export_reviewer(con, path, overwrite_filled):
    rows = con.execute(
        """
        SELECT t.rank, t.message_id, t.subject, t.sender, t.hits,
               CAST(e.date_utc AS VARCHAR) AS date,
               left(coalesce(e.new_text, e.text), 500) AS preview
        FROM top_threads t
        JOIN emails e USING (message_id)
        ORDER BY t.rank
        """
    ).fetchall()
    if not rows:
        raise SystemExit("top_threads is empty. Run make s5 first.")

    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and _has_labels(_read_csv(path)) and not overwrite_filled:
        print(f"  kept {path.name} (labels already present)")
        return

    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=EXPORT_COLUMNS)
        writer.writeheader()
        for rank, message_id, subject, sender, hits, date, preview in rows:
            preview = (preview or "").replace("\n", " ").replace("\r", " ")
            writer.writerow(
                {
                    "rank": rank,
                    "message_id": message_id,
                    "subject": subject or "",
                    "sender": sender or "",
                    "date": date or "",
                    "hits": hits or "",
                    "preview": preview,
                    "scheme": "",
                    "people": "",
                    "time": "",
                    "conduct": "",
                    "notes": "",
                }
            )
    print(f"  wrote {path.name} ({len(rows)} rows)")


def _export_all(cfg):
    con = connect()
    try:
        overwrite = bool(cfg.get("export", {}).get("overwrite_filled", False))
        for reviewer in cfg["reviewers"]:
            _export_reviewer(con, ROOT / reviewer["file"], overwrite)
    finally:
        con.close()


def _overlap_ids(r1_rows, r2_rows):
    return sorted(set(_index_by_id(r1_rows)) & set(_index_by_id(r2_rows)))


def _build_rows(cfg):
    r1 = _read_csv(ROOT / cfg["reviewers"][0]["file"])
    r2 = _read_csv(ROOT / cfg["reviewers"][1]["file"])
    resolved = _index_by_id(_read_csv(ROOT / cfg["resolved_file"]))
    idx1, idx2 = _index_by_id(r1), _index_by_id(r2)
    overlap = _overlap_ids(r1, r2)
    merged = []
    disagreements = []
    incomplete = []

    for message_id in overlap:
        a, b = idx1[message_id], idx2[message_id]
        checks = merged_checklist(a, b, resolved.get(message_id))
        row = {
            "message_id": message_id,
            "rank": a.get("rank") or b.get("rank"),
            "subject": a.get("subject") or b.get("subject"),
            "sender": a.get("sender") or b.get("sender"),
            "date": a.get("date") or b.get("date"),
            "hits": a.get("hits") or b.get("hits"),
            "preview": a.get("preview") or b.get("preview"),
        }
        if any(v is None for v in checks.values()):
            if message_id in resolved:
                disagreements.append({**row, "reason": "resolved row still incomplete"})
            elif any(parse_yes(a.get(f)) is None or parse_yes(b.get(f)) is None for f in CHECKLIST):
                incomplete.append(row)
            else:
                disagreements.append({**row, "reason": "reviewers disagree"})
            continue
        if qualifies(checks):
            merged.append(row)
    return r1, r2, overlap, merged, disagreements, incomplete


def _kappa_block(r1, r2, overlap, idx1, idx2):
    lines = ["## Cohen's kappa", ""]
    if len(overlap) < 2:
        lines.append("Need at least two threads with both review sheets.")
        return lines, {}
    stats = {}
    for field in CHECKLIST:
        series_a = [parse_yes(idx1[mid].get(field)) for mid in overlap]
        series_b = [parse_yes(idx2[mid].get(field)) for mid in overlap]
        kappa, n = cohen_kappa(series_a, series_b)
        stats[f"kappa_{field}"] = kappa
        label = f"- **{field}**: "
        if kappa is None:
            lines.append(f"{label}not enough variation (n={n})")
        else:
            lines.append(f"{label}{kappa:.3f} (n={n})")
    return lines, stats


def _write_final_table(chosen):
    con = connect()
    try:
        if not chosen:
            con.execute("DROP TABLE IF EXISTS final_five")
            return
        table = pa.table(
            {
                "pick": list(range(1, len(chosen) + 1)),
                "rank": [rank_key(r) for r in chosen],
                "message_id": [r["message_id"] for r in chosen],
                "sender": [r.get("sender") or "" for r in chosen],
                "hits": [r.get("hits") or "" for r in chosen],
                "subject": [r.get("subject") or "" for r in chosen],
            }
        )
        con.register("final_batch", table)
        con.execute("CREATE OR REPLACE TABLE final_five AS SELECT * FROM final_batch")
        con.unregister("final_batch")
    finally:
        con.close()


def _write_reports(cfg, r1, r2, overlap, qualified, disagreements, incomplete, chosen, pick_notes, kappa_stats):
    REPORTS.mkdir(parents=True, exist_ok=True)
    idx1, idx2 = _index_by_id(r1), _index_by_id(r2)
    kappa_lines, _ = _kappa_block(r1, r2, overlap, idx1, idx2)

    stage6 = [
        "# Stage 6 review",
        "",
        "Two reviewers work from separate CSV files. Each cell in the checklist uses Y or N.",
        "If reviewers disagree, fill `labels/review_resolved.csv` after discussion.",
        "",
        f"- Reviewer 1 rows: {len(r1)}",
        f"- Reviewer 2 rows: {len(r2)}",
        f"- Both reviewed: {len(overlap)}",
        f"- Qualified (all four yes): {len(qualified)}",
        f"- Disagreements: {len(disagreements)}",
        f"- Incomplete (blank cell): {len(incomplete)}",
        "",
        *kappa_lines,
        "",
    ]
    if disagreements:
        stage6 += ["## Disagreements", ""]
        for row in disagreements[:30]:
            stage6.append(f"- rank {row.get('rank')}: {row.get('subject', '')[:80]} ({row.get('reason')})")
        stage6.append("")

    if incomplete:
        stage6 += ["## Incomplete", ""]
        for row in incomplete[:20]:
            stage6.append(f"- rank {row.get('rank')}: {row.get('subject', '')[:80]}")
        stage6.append("")

    (REPORTS / "stage6.md").write_text("\n".join(stage6) + "\n")

    final_lines = [
        "# Final five",
        "",
        "Picked from threads both reviewers marked yes on scheme, people, time, and conduct.",
        "At most two per primary lexicon hit, ranked by pipeline order among qualified threads.",
        "",
    ]
    if pick_notes:
        final_lines += ["## Notes", ""] + [f"- {note}" for note in pick_notes] + [""]

    if not chosen:
        final_lines.append("No final set yet. Export sheets with `make s6-export`, label both CSV files, then run `make s6`.")
    else:
        final_lines += [
            "| Pick | Pipeline rank | Sender | Hits | Subject |",
            "|---:|---:|---|---|---|",
        ]
        for i, row in enumerate(chosen, 1):
            subj = (row.get("subject") or "").replace("|", "/")[:80]
            hits = (row.get("hits") or "").replace("|", "/")[:40]
            sender = (row.get("sender") or "").replace("|", "/")[:40]
            final_lines.append(
                f"| {i} | {rank_key(row)} | {sender} | {hits} | {subj} |"
            )
        final_lines += ["", "## Preview", ""]
        for i, row in enumerate(chosen, 1):
            final_lines.append(f"### {i}. {row.get('subject', '')[:120]}")
            final_lines.append("")
            final_lines.append((row.get("preview") or "")[:500])
            final_lines.append("")

    (REPORTS / "final5.md").write_text("\n".join(final_lines) + "\n")

    stats = {
        "review_overlap": len(overlap),
        "review_qualified": len(qualified),
        "final_five": len(chosen),
        **{k: v for k, v in kappa_stats.items() if v is not None},
    }
    update_stats(**stats)


def run_merge(cfg):
    if not _has_labels(_read_csv(ROOT / cfg["reviewers"][0]["file"])):
        print("  reviewer 1 has no Y/N labels yet")
        _write_reports(cfg, [], [], [], [], [], [], [], ["waiting for labels"], {})
        return
    if not _has_labels(_read_csv(ROOT / cfg["reviewers"][1]["file"])):
        print("  reviewer 2 has no Y/N labels yet")
        r1 = _read_csv(ROOT / cfg["reviewers"][0]["file"])
        _write_reports(cfg, r1, [], [], [], [], [], [], ["waiting for reviewer 2"], {})
        return

    r1, r2, overlap, qualified, disagreements, incomplete = _build_rows(cfg)
    idx1, idx2 = _index_by_id(r1), _index_by_id(r2)
    _, kappa_stats = _kappa_block(r1, r2, overlap, idx1, idx2)
    sel = cfg.get("selection", {})
    chosen, pick_notes = pick_final(
        qualified,
        int(sel.get("final_count", 5)),
        int(sel.get("max_per_scheme", 2)),
        int(sel.get("min_senders", 3)),
    )
    _write_final_table(chosen)
    _write_reports(cfg, r1, r2, overlap, qualified, disagreements, incomplete, chosen, pick_notes, kappa_stats)
    print(f"stage 6 done: {len(qualified)} qualified, final {len(chosen)}")


def main():
    import sys

    cfg = load_yaml("review.yaml")
    if len(sys.argv) > 1 and sys.argv[1] == "export":
        _export_all(cfg)
        print("stage 6 export done")
        return
    _export_all(cfg)
    run_merge(cfg)


if __name__ == "__main__":
    main()
