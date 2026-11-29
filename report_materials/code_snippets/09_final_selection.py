def pick_final(qualified, final_count, max_per_scheme, min_senders):
    """Greedy pick by pipeline rank with scheme caps and sender diversity."""
    ordered = sorted(qualified, key=rank_key)
    chosen = []
    scheme_count = {}
    senders = set()

    def can_add(row):
        scheme = primary_scheme(row.get("hits"))
        if scheme_count.get(scheme, 0) >= max_per_scheme:
            return False
        sender = (row.get("sender") or "").strip().lower()
        return True

    for row in ordered:
        if len(chosen) >= final_count:
            break
        if not can_add(row):
            continue
        scheme = primary_scheme(row.get("hits"))
        sender = (row.get("sender") or "").strip().lower()
        chosen.append(row)
        scheme_count[scheme] = scheme_count.get(scheme, 0) + 1
        if sender:
            senders.add(sender)

    notes = []
    if len(chosen) < final_count:
        notes.append(f"only {len(chosen)} threads met every checklist item")
    if len(senders) < min_senders:
        notes.append(f"senders {len(senders)} is below min_senders {min_senders}")
    return chosen, notes
