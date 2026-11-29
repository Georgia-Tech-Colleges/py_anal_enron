import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
OUTPUT = ROOT / "report_materials/reproduction"
PROJECT = OUTPUT / "local/run/project"


def check_reviews():
    import duckdb
    from src.review_util import merged_checklist, qualifies

    with duckdb.connect(str(PROJECT / "data/enron.duckdb"), read_only=True) as connection:
        values = connection.execute("SELECT message_id, rank, subject, sender, hits FROM top_threads").fetchall()
        current = {row[0]: row[1] for row in values}
        metadata = {row[0]: (row[2], row[3], row[4]) for row in values}
    comparison = []
    sheets = []
    membership_matches = True
    metadata_matches = True
    for filename in ("review_r1.csv", "review_r2.csv"):
        with (PROJECT / "labels" / filename).open(newline="") as handle:
            saved = list(csv.DictReader(handle))
        sheets.append({row["message_id"]: row for row in saved})
        for row in saved:
            new_rank = current.get(row["message_id"])
            metadata_matches = metadata_matches and metadata.get(row["message_id"]) == (row["subject"], row["sender"], row["hits"])
            comparison.append({"review_file": filename, "message_id": row["message_id"],
                               "saved_rank": int(row["rank"]), "current_rank": new_rank,
                               "matches": new_rank == int(row["rank"])})
        saved_ids = {row["message_id"] for row in saved}
        membership_matches = membership_matches and saved_ids == set(current) and len(saved) == len(current)
        for message_id in sorted(set(current) - saved_ids):
            comparison.append({"review_file": filename, "message_id": message_id,
                               "saved_rank": None, "current_rank": current[message_id], "matches": False})
    with (PROJECT / "labels/review_resolved.csv").open(newline="") as handle:
        resolved = {row["message_id"]: row for row in csv.DictReader(handle)}
    qualified_ids = []
    for message_id in sorted(set(sheets[0]) & set(sheets[1])):
        checks = merged_checklist(sheets[0][message_id], sheets[1][message_id], resolved.get(message_id))
        if qualifies(checks):
            qualified_ids.append(message_id)
    qualified_ranks_match = all(current.get(message_id) == int(sheet[message_id]["rank"]) for message_id in qualified_ids for sheet in sheets)
    supported = membership_matches and metadata_matches and qualified_ranks_match
    result = {"matches": all(row["matches"] for row in comparison), "membership_matches": membership_matches,
              "metadata_matches": metadata_matches, "qualified_ranks_match": qualified_ranks_match,
              "selection_replay_supported": supported, "qualified_ids": qualified_ids, "rows": comparison,
              "rationale": "Original selection uses only qualified rows. Changed ranks among rejected rows cannot affect the selected set when membership, metadata, and every qualified rank match.",
              "interpretation": "Existing human decisions are replayed, not a new independent review."}
    (OUTPUT / "review_alignment.json").write_text(json.dumps(result, indent=2) + "\n")
    return supported


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["s1", "s2", "s3", "s4", "s5", "s6"])
    args = parser.parse_args()
    manifest = json.loads((OUTPUT / "run_manifest.json").read_text())
    for name, expected in manifest["source_sha256"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise SystemExit(f"Original tracked source/label changed: {name}")
    if args.stage == "s6" and not check_reviews():
        (OUTPUT / "logs/s6_alignment_gate.log").write_text("Stage 6 not executed. Saved reviewer IDs/ranks differ from current top_threads; review_alignment.json records the differences. No reviewer decisions or ranks were changed.\n")
        raise SystemExit("Stage 6 blocked: saved reviewer IDs/ranks differ from the current top 50. See review_alignment.json.")
    modules = {"s1": "s1_prepare", "s2": "s2_scope", "s3": "s3_score", "s4": "s4_lookalike", "s5": "s5_rank", "s6": "s6_review"}
    command = [sys.executable, "-u", "-m", "src." + modules[args.stage]]
    environment = dict(os.environ)
    environment["HF_HOME"] = str(ROOT / "data/model_cache")
    environment["HF_HUB_OFFLINE"] = "1"
    log_path = OUTPUT / "logs" / f"{args.stage}.log"
    result_path = OUTPUT / "stages.json"
    results = json.loads(result_path.read_text()) if result_path.exists() else []
    if any(row["stage"] == args.stage and row["exit_code"] == 0 for row in results):
        raise SystemExit("This stage already succeeded. Preserve the run instead of overwriting its record.")
    started = datetime.now(timezone.utc).isoformat()
    start = time.perf_counter()
    with log_path.open("a") as log:
        log.write(f"\nStarted {started}; command: .venv-py311/bin/python -u -m src.{modules[args.stage]}\n")
        log.flush()
        result = subprocess.run(command, cwd=PROJECT, env=environment, stdout=log, stderr=subprocess.STDOUT)
    record = {"stage": args.stage, "command": f".venv-py311/bin/python -u -m src.{modules[args.stage]}",
              "command_path_base": "Repository root; interpreter is resolved to an absolute path before execution",
              "reproduction_command": f".venv-py311/bin/python report_materials/scripts/run_stage.py {args.stage}",
              "working_directory": str(PROJECT.relative_to(ROOT)), "started_utc": started,
              "finished_utc": datetime.now(timezone.utc).isoformat(), "seconds": time.perf_counter() - start,
              "exit_code": result.returncode, "log": str(log_path.relative_to(ROOT))}
    if args.stage == "s6":
        alignment = json.loads((OUTPUT / "review_alignment.json").read_text())
        record["review_replay"] = {key: alignment[key] for key in ("matches", "membership_matches", "qualified_ranks_match", "selection_replay_supported", "interpretation")}
    stats_path = PROJECT / "data/stats.json"
    if stats_path.exists():
        record["statistics_after_stage"] = json.loads(stats_path.read_text())
    if result.returncode == 0:
        import duckdb

        with duckdb.connect(str(PROJECT / "data/enron.duckdb"), read_only=True) as connection:
            tables = [row[0] for row in connection.execute("SHOW TABLES").fetchall()]
            record["table_counts"] = {table: connection.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0] for table in tables}
            record["duckdb_timezone"] = connection.execute("SELECT current_setting('TimeZone')").fetchone()[0]
    results.append(record)
    result_path.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(record, indent=2))
    print(log_path.read_text()[-3000:])
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
