"""Paths, config, and the funnel report shared by every stage."""

import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import yaml

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
STATS = DATA / "stats.json"

FUNNEL = [
    ("files_read", "Files read"),
    ("bad_json", "Unreadable files"),
    ("id_dupes", "Duplicate message ids skipped"),
    ("after_dedup", "After body-hash dedup"),
    ("bad_date", "Impossible dates, flagged and excluded later"),
    ("in_window", "Inside the date window"),
    ("in_scope", "Inside the people scope"),
    ("lexicon_hits", "Lexicon hit, before look-alikes"),
    ("lookalikes", "Flagged as look-alikes"),
    ("sign2_zeroed", "Sign-2 score zeroed, no fictional cue"),
    ("eligible", "Eligible to rank"),
    ("threads", "Threads among eligible mail"),
    ("top_threads", "Threads written to the top list"),
    ("review_qualified", "Threads both reviewers accepted"),
    ("final_five", "Final evidence emails"),
]


def load_yaml(name):
    with open(ROOT / "config" / name) as handle:
        return yaml.safe_load(handle)


def load_config():
    with open(ROOT / "config" / "scope.yaml") as f:
        cfg = yaml.safe_load(f)
    cfg["dataset_path"] = (ROOT / cfg["dataset"]).resolve()
    # YAML reads bare dates as datetime.date. Stages expect YYYY-MM-DD strings.
    for key in ("plausible_start", "plausible_end", "window_start", "window_end"):
        cfg[key] = str(cfg[key])[:10]
    return cfg


def connect():
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "tmp").mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DATA / "enron.duckdb"))
    con.execute("SET memory_limit='4GB'")
    con.execute(f"SET temp_directory='{(DATA / 'tmp').as_posix()}'")
    return con


def update_stats(**kwargs):
    DATA.mkdir(parents=True, exist_ok=True)
    stats = json.loads(STATS.read_text()) if STATS.exists() else {}
    stats.update(kwargs)
    STATS.write_text(json.dumps(stats, indent=2) + "\n")
    write_funnel(stats)
    return stats


def write_funnel(stats):
    REPORTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = ["# Funnel", "", f"Updated {stamp}.", "", "| Stage | Emails |", "|---|---:|"]
    for key, label in FUNNEL:
        if key in stats:
            lines.append(f"| {label} | {stats[key]:,} |")
    (REPORTS / "funnel.md").write_text("\n".join(lines) + "\n")
