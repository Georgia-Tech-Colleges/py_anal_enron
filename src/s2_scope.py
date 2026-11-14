"""Stage 2. Keep the date window and the west-desk neighborhood."""

import re
from collections import defaultdict

import networkx as nx

from src.common import REPORTS, connect, load_config, update_stats
from src.owners import select_fallback, select_owners

def _excluded(address, patterns):
    return any(p.search(address) for p in patterns)


def _derive_owners(con, cfg):
    """Return {mailbox: [(address, count), ...]} for enabled mailboxes."""
    enabled = {m["id"]: m for m in cfg["mailboxes"] if m.get("enabled", True)}
    min_count = cfg["min_owner_count"]
    sent_rows = con.execute(
        """
        SELECT mailbox, sender, count(*) AS n
        FROM emails
        WHERE is_sent AND sender IS NOT NULL AND mailbox IS NOT NULL
        GROUP BY 1, 2
        """
    ).fetchall()
    by_box = defaultdict(list)
    for mailbox, sender, n in sent_rows:
        if mailbox in enabled:
            by_box[mailbox].append((sender, n))

    owners = {}
    for mailbox in enabled:
        found = select_owners(by_box.get(mailbox, []), mailbox, min_count)
        if not found:
            found = _owners_from_participants(con, mailbox, min_count)
        owners[mailbox] = found
        if not found:
            print(f"  warning: no owner address for {mailbox}")
    return enabled, owners


def _owners_from_participants(con, mailbox, min_count):
    rows = con.execute(
        """
        SELECT sender, recipients FROM emails
        WHERE mailbox = ? AND (sender IS NOT NULL OR length(recipients) > 0)
        """,
        [mailbox],
    ).fetchall()
    counts = defaultdict(int)
    for sender, recipients in rows:
        if sender:
            counts[sender] += 1
        for addr in recipients or []:
            counts[addr] += 1
    return select_fallback(list(counts.items()), mailbox, min_count)


def _neighbors(con, expansion, blocked, patterns, min_messages):
    """Ego graph of the expansion seeds. Weight is messages exchanged both ways."""
    if not expansion:
        return []
    con.execute("DROP TABLE IF EXISTS expansion_seed")
    con.execute("CREATE TEMP TABLE expansion_seed (address VARCHAR)")
    con.executemany("INSERT INTO expansion_seed VALUES (?)", [(a,) for a in expansion])
    rows = con.execute(
        """
        SELECT sender, recipient, count(*) AS n
        FROM (
            SELECT sender, unnest(recipients) AS recipient
            FROM emails
            WHERE date_ok AND sender IS NOT NULL
        )
        WHERE sender IN (SELECT address FROM expansion_seed)
           OR recipient IN (SELECT address FROM expansion_seed)
        GROUP BY 1, 2
        """
    ).fetchall()

    weights = defaultdict(int)
    for sender, recipient, n in rows:
        if not recipient or sender == recipient:
            continue
        if sender not in expansion and recipient not in expansion:
            continue
        weights[tuple(sorted((sender, recipient)))] += n

    graph = nx.Graph()
    for (a, b), n in weights.items():
        graph.add_edge(a, b, weight=n)

    found = {}
    for seed in sorted(expansion):
        if seed not in graph:
            continue
        for other, attr in graph[seed].items():
            weight = attr["weight"]
            if weight < min_messages or other in blocked:
                continue
            if _excluded(other, patterns):
                continue
            if weight > found.get(other, (0, ""))[0]:
                found[other] = (weight, seed)
    return [(addr, weight, seed) for addr, (weight, seed) in found.items()]


def _write_report(con, owners, neighbor_rows, smoke):
    REPORTS.mkdir(parents=True, exist_ok=True)
    lines = ["# Stage 2 scope", ""]
    lines.append("## Seed addresses")
    lines.append("")
    lines.append("| Mailbox | Address | Messages |")
    lines.append("|---|---|---:|")
    for mailbox, found in sorted(owners.items()):
        if not found:
            lines.append(f"| {mailbox} | — | 0 |")
        for addr, n in found:
            lines.append(f"| {mailbox} | {addr} | {n:,} |")

    lines += ["", "## Neighbors", "", f"{len(neighbor_rows):,} addresses.", ""]
    lines.append("| Address | Messages with seed | Strongest seed |")
    lines.append("|---|---:|---|")
    top = sorted(neighbor_rows, key=lambda r: -r[1])[:25]
    for addr, weight, seed in top:
        lines.append(f"| {addr} | {weight:,} | {seed} |")

    lines += ["", "## Scope by seed mailbox", ""]
    lines.append("| Mailbox | Emails in scope |")
    lines.append("|---|---:|")
    counts = con.execute(
        """
        SELECT e.mailbox, count(*)
        FROM scope s JOIN emails e USING (message_id)
        WHERE e.mailbox IN (SELECT mailbox FROM seed_mailbox)
        GROUP BY 1 ORDER BY 2 DESC
        """
    ).fetchall()
    for mailbox, n in counts:
        lines.append(f"| {mailbox} | {n:,} |")

    reasons = con.execute(
        "SELECT keep_reason, count(*) FROM scope GROUP BY 1 ORDER BY 2 DESC"
    ).fetchall()
    lines += ["", "## Why an email was kept", ""]
    for reason, n in reasons:
        lines.append(f"- {reason}: {n:,}")

    lines += ["", "## Smoke check", ""]
    for item in smoke:
        lines.append(f"- {item['note']}: {item['status']}")
    (REPORTS / "stage2.md").write_text("\n".join(lines) + "\n")


def main():
    cfg = load_config()
    patterns = [re.compile(p, re.I) for p in cfg["exclude_address_regex"]]
    con = connect()
    enabled, owners = _derive_owners(con, cfg)

    con.execute("CREATE OR REPLACE TABLE seed_mailbox (mailbox VARCHAR, role VARCHAR, expand BOOLEAN)")
    con.execute("CREATE OR REPLACE TABLE seed_address (mailbox VARCHAR, address VARCHAR, n INTEGER)")
    con.executemany(
        "INSERT INTO seed_mailbox VALUES (?, ?, ?)",
        [(m, enabled[m]["role"], bool(enabled[m].get("expand", False))) for m in enabled],
    )
    address_rows = [(box, addr, n) for box, found in owners.items() for addr, n in found]
    con.executemany("INSERT INTO seed_address VALUES (?, ?, ?)", address_rows)

    expansion = {
        addr
        for box, found in owners.items()
        if enabled[box].get("expand", False)
        for addr, _ in found
    }
    seed_addresses = {addr for _, addr, _ in address_rows}
    print(f"  {len(seed_addresses)} seed addresses, {len(expansion)} used for expansion", flush=True)

    neighbor_rows = _neighbors(con, expansion, seed_addresses, patterns, cfg["min_messages"])
    print(f"  {len(neighbor_rows)} neighbors", flush=True)

    con.execute(
        """
        CREATE OR REPLACE TABLE people (
            address VARCHAR PRIMARY KEY, kind VARCHAR, detail VARCHAR, weight INTEGER
        )
        """
    )
    con.executemany(
        "INSERT INTO people VALUES (?, 'seed', ?, ?)",
        _collapse_seeds(address_rows),
    )
    con.executemany(
        "INSERT INTO people VALUES (?, 'neighbor', ?, ?)",
        [(addr, seed, weight) for addr, weight, seed in neighbor_rows],
    )

    con.execute(
        f"""
        CREATE OR REPLACE TABLE scope AS
        SELECT e.message_id,
               CASE
                   WHEN e.mailbox IN (SELECT mailbox FROM seed_mailbox) THEN 'seed_mailbox'
                   WHEN e.sender IN (SELECT address FROM people) THEN 'sender'
                   ELSE 'recipient'
               END AS keep_reason
        FROM emails e
        WHERE e.date_ok
          AND e.date_utc >= TIMESTAMPTZ '{cfg["window_start"]}'
          AND e.date_utc <  TIMESTAMPTZ '{cfg["window_end"]}'
          AND (
              e.mailbox IN (SELECT mailbox FROM seed_mailbox)
              OR e.sender IN (SELECT address FROM people)
              OR EXISTS (
                  SELECT 1 FROM unnest(e.recipients) u(r)
                  WHERE r IN (SELECT address FROM people)
              )
          )
        """
    )
    in_window = con.execute(
        f"""
        SELECT count(*) FROM emails
        WHERE date_ok
          AND date_utc >= TIMESTAMPTZ '{cfg["window_start"]}'
          AND date_utc <  TIMESTAMPTZ '{cfg["window_end"]}'
        """
    ).fetchone()[0]
    in_scope = con.execute("SELECT count(*) FROM scope").fetchone()[0]

    smoke = []
    failed = False
    for item in cfg.get("smoke_message_ids", []):
        status = _smoke(con, item["id"])
        smoke.append({**item, "status": status})
        print(f"  smoke {item['id'][:24]}… {status}")
        if not status.startswith("in scope"):
            failed = True

    _write_report(con, owners, neighbor_rows, smoke)
    con.close()
    update_stats(in_window=in_window, in_scope=in_scope, neighbors=len(neighbor_rows))
    print(f"stage 2 done: {in_window:,} in window, {in_scope:,} in scope")
    if failed:
        raise SystemExit("smoke check failed: a known email dropped out of scope")


def _collapse_seeds(address_rows):
    """One people-row per address. Detail lists the mailboxes, weight sums the counts."""
    folded = {}
    for mailbox, addr, n in address_rows:
        box, total = folded.get(addr, ("", 0))
        folded[addr] = (f"{box},{mailbox}".strip(","), total + n)
    return [(addr, box, total) for addr, (box, total) in folded.items()]


def _smoke(con, message_id):
    row = con.execute(
        """
        SELECT e.mailbox, e.sender,
               (s.message_id IS NOT NULL) AS in_scope
        FROM emails e LEFT JOIN scope s USING (message_id)
        WHERE e.message_id = ?
        """,
        [message_id],
    ).fetchone()
    if row is None:
        return "MISSING from emails (lost in ingest or dedup)"
    mailbox, sender, in_scope = row
    if not in_scope:
        return f"NOT in scope (mailbox={mailbox}, sender={sender})"
    return f"in scope (mailbox={mailbox}, sender={sender})"


if __name__ == "__main__":
    main()
