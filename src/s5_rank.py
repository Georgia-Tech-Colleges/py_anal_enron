"""Stage 5. Weighted score, one row per thread, top 50."""

import pyarrow as pa

from src.common import REPORTS, connect, load_config, load_yaml, update_stats
from src.rank import final_score, thread_key


def _cell(value, limit=80):
    text = ("" if value is None else str(value)).replace("|", "/").replace("\n", " ")
    return text[:limit]


def main():
    weights = load_yaml("weights.yaml")
    smoke_ids = {item["id"] for item in load_config().get("smoke_message_ids", [])}
    con = connect()
    seed_addresses = {
        row[0]
        for row in con.execute("SELECT address FROM people WHERE kind = 'seed'").fetchall()
    }
    seed_mailboxes = {row[0] for row in con.execute("SELECT mailbox FROM seed_mailbox").fetchall()}
    cursor = con.execute(
        """
        SELECT f.message_id, f.lexicon_kept, f.semantic, f.classifier, f.conceal, f.hits,
               e.subject, e.sender, e.recipients, e.date_utc, e.mailbox,
               left(coalesce(e.new_text, ''), 400)
        FROM filtered f JOIN emails e USING (message_id)
        WHERE f.rank_eligible
        """
    )
    best = {}
    while True:
        chunk = cursor.fetchmany(2000)
        if not chunk:
            break
        for row in chunk:
            (
                message_id, lexicon_kept, semantic, classifier, conceal, hits,
                subject, sender, recipients, date_utc, mailbox, preview,
            ) = row
            people = set(recipients or [])
            if sender:
                people.add(sender)
            is_seed = mailbox in seed_mailboxes or bool(people & seed_addresses)
            is_peak = bool(date_utc) and date_utc.year in (2000, 2001)
            # Sign 5 only moves a thread that already shows a scheme sign.
            conceal_counts = bool(conceal) and lexicon_kept > 0
            score = final_score(
                lexicon_kept, semantic, classifier, conceal_counts, is_seed, is_peak, weights
            )
            key = thread_key(subject, message_id)
            current = best.get(key)
            if current is None or score > current["score"]:
                best[key] = {
                    "thread": key,
                    "message_id": message_id,
                    "score": score,
                    "lexicon": lexicon_kept,
                    "semantic": semantic,
                    "classifier": classifier,
                    "hits": hits or "",
                    "subject": subject or "",
                    "sender": sender or "",
                    "date": date_utc,
                    "preview": preview or "",
                }

    ranked = sorted(best.values(), key=lambda item: (-item["score"], str(item["date"]), item["message_id"]))
    top_n = int(weights["top_threads"])
    top = ranked[:top_n]
    table = pa.table(
        {
            "rank": list(range(1, len(top) + 1)),
            "thread": [row["thread"] for row in top],
            "message_id": [row["message_id"] for row in top],
            "score": [row["score"] for row in top],
            "lexicon": [row["lexicon"] for row in top],
            "semantic": [row["semantic"] for row in top],
            "classifier": [row["classifier"] for row in top],
            "hits": [row["hits"] for row in top],
            "subject": [row["subject"] for row in top],
            "sender": [row["sender"] for row in top],
        }
    )
    con.register("top_batch", table)
    con.execute("CREATE OR REPLACE TABLE top_threads AS SELECT * FROM top_batch")
    con.unregister("top_batch")
    con.close()

    smoke_lines = []
    for message_id in sorted(smoke_ids):
        place = next((i for i, row in enumerate(ranked, 1) if row["message_id"] == message_id), None)
        if place is None:
            smoke_lines.append(f"- `{message_id}` is not in an eligible thread")
        else:
            smoke_lines.append(f"- `{message_id}` is thread rank {place} of {len(ranked):,}")

    lines = [
        "# Top threads",
        "",
        "One row per thread. The score uses the weights in `config/weights.yaml`.",
        "Classifier values are 0 until `labels/labels.csv` exists.",
        "",
        "## Smoke email",
        "",
        *smoke_lines,
        "",
        "| Rank | Score | Lexicon | Semantic | Date | Sender | Hits | Subject |",
        "|---:|---:|---:|---:|---|---|---|---|",
    ]
    for rank, row in enumerate(top, 1):
        when = row["date"].date().isoformat() if row["date"] else ""
        lines.append(
            f"| {rank} | {row['score']:.3f} | {row['lexicon']:.1f} | {row['semantic']:.3f} "
            f"| {when} | {_cell(row['sender'], 40)} | {_cell(row['hits'], 40)} | {_cell(row['subject'])} |"
        )
    lines += ["", "## What the top message says", ""]
    for rank, row in enumerate(top, 1):
        lines.append(f"### {rank}. {_cell(row['subject'], 120)}")
        lines.append("")
        lines.append(_cell(row["preview"], 400))
        lines.append("")
    (REPORTS / "top50.md").write_text("\n".join(lines) + "\n")
    update_stats(threads=len(ranked), top_threads=len(top))
    print(f"stage 5 done: {len(ranked):,} threads, wrote top {len(top)}")
    for line in smoke_lines:
        print(" ", line)


if __name__ == "__main__":
    main()
