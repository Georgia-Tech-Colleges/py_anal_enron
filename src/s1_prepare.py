"""Stage 1. Load the JSON dump, clean it, and dedupe by body hash into DuckDB."""

import json

import pyarrow as pa
import pyarrow.parquet as pq

from src.common import connect, load_config, update_stats
from src.textutil import (
    body_hash,
    clean_address,
    date_is_ok,
    is_sent_folder,
    parse_date,
    recipient_list,
    split_new_text,
)

SCHEMA = pa.schema(
    [
        ("message_id", pa.string()),
        ("mailbox", pa.string()),
        ("folder", pa.string()),
        ("is_sent", pa.bool_()),
        ("date_utc", pa.string()),
        ("date_ok", pa.bool_()),
        ("sender", pa.string()),
        ("recipients", pa.list_(pa.string())),
        ("subject", pa.string()),
        ("text", pa.string()),
        ("new_text", pa.string()),
        ("body_hash", pa.string()),
    ]
)


def _row(payload, message_id, cfg):
    headers = payload.get("headers") or {}
    mailbox = (headers.get("x-origin") or "").strip().upper() or None
    folder = headers.get("x-folder") or ""
    text = payload.get("text") or ""
    dt = parse_date(payload.get("date"))
    sender_items = payload.get("from") or []
    sender = clean_address((sender_items[0] or {}).get("address")) if sender_items else None
    return {
        "message_id": message_id,
        "mailbox": mailbox,
        "folder": folder,
        "is_sent": is_sent_folder(folder),
        "date_utc": dt.isoformat() if dt else None,
        "date_ok": date_is_ok(dt, cfg["plausible_start"], cfg["plausible_end"]),
        "sender": sender,
        "recipients": recipient_list(payload.get("to"), payload.get("cc")),
        "subject": payload.get("subject"),
        "text": text,
        "new_text": split_new_text(text),
        "body_hash": body_hash(text, message_id, cfg["dedup_min_chars"]),
    }


def _flush(rows, raw_dir, part):
    columns = {name: [row[name] for row in rows] for name in SCHEMA.names}
    table = pa.table(columns, schema=SCHEMA)
    pq.write_table(table, raw_dir / f"part-{part:05d}.parquet")


def _scan(dataset):
    for entry in dataset.iterdir():
        if entry.name.endswith(".json"):
            yield entry


def _load(entry):
    try:
        return json.loads(entry.read_text(errors="replace"))
    except json.JSONDecodeError:
        return None


def _keep_key(date_utc, message_id):
    """Earliest dated copy wins. A missing date loses to any real date."""
    return (date_utc is None, date_utc or "", message_id)


def main():
    cfg = load_config()
    dataset = cfg["dataset_path"]
    if not dataset.is_dir():
        raise SystemExit(f"dataset not found: {dataset}")

    from src.common import DATA

    # Pass 1 picks the copy to keep for each body. Bodies are not stored.
    best = {}
    seen = set()
    files_read = bad_json = id_dupes = 0
    for entry in _scan(dataset):
        files_read += 1
        payload = _load(entry)
        if payload is None:
            bad_json += 1
            continue
        message_id = payload.get("messageId") or entry.stem
        if message_id in seen:
            id_dupes += 1
            continue
        seen.add(message_id)
        digest = body_hash(payload.get("text") or "", message_id, cfg["dedup_min_chars"])
        dt = parse_date(payload.get("date"))
        key = _keep_key(dt.isoformat() if dt else None, message_id)
        prev = best.get(digest)
        if prev is None or key < prev[0]:
            best[digest] = (key, message_id)
        if files_read % 25000 == 0:
            print(f"  scanned {files_read:,}", flush=True)
    keep = {message_id for _, message_id in best.values()}
    del best
    print(f"keeping {len(keep):,} of {len(seen):,}, writing", flush=True)

    raw_dir = DATA / "raw"
    if raw_dir.exists():
        for old in raw_dir.glob("*.parquet"):
            old.unlink()
    raw_dir.mkdir(parents=True, exist_ok=True)

    buf = []
    part = quoted = 0
    seen.clear()
    for entry in _scan(dataset):
        payload = _load(entry)
        if payload is None:
            continue
        message_id = payload.get("messageId") or entry.stem
        if message_id in seen or message_id not in keep:
            continue
        seen.add(message_id)
        row = _row(payload, message_id, cfg)
        if row["new_text"] != (row["text"] or "").strip():
            quoted += 1
        buf.append(row)
        if len(buf) >= 2000:
            _flush(buf, raw_dir, part)
            part += 1
            buf = []
    if buf:
        _flush(buf, raw_dir, part)

    con = connect()
    con.execute(
        f"""
        CREATE OR REPLACE TABLE emails AS
        SELECT message_id, mailbox, folder, is_sent,
               CAST(date_utc AS TIMESTAMPTZ) AS date_utc,
               date_ok, sender, recipients, subject, text, new_text, body_hash
        FROM read_parquet('{raw_dir.as_posix()}/*.parquet')
        """
    )
    after_dedup, bad_date = con.execute(
        "SELECT count(*), count(*) FILTER (WHERE NOT date_ok) FROM emails"
    ).fetchone()
    con.close()

    for old in raw_dir.glob("*.parquet"):
        old.unlink()
    raw_dir.rmdir()

    update_stats(
        files_read=files_read,
        bad_json=bad_json,
        id_dupes=id_dupes,
        after_dedup=after_dedup,
        bad_date=bad_date,
        quoted_split=quoted,
    )
    print(
        f"stage 1 done: {after_dedup:,} emails, {bad_date:,} impossible dates, "
        f"{quoted:,} with a split-off quote"
    )


if __name__ == "__main__":
    main()
