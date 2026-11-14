"""Stage 6: merge two reviewer sheets, kappa, and pick five threads."""


def parse_yes(value):
    """Return True, False, or None when the cell is blank."""
    if value is None:
        return None
    text = str(value).strip().lower()
    if not text:
        return None
    if text in {"y", "yes", "1", "true", "t"}:
        return True
    if text in {"n", "no", "0", "false", "f"}:
        return False
    return None


def primary_scheme(hits):
    """One scheme bucket per thread for the max-two-per-scheme rule."""
    if not hits:
        return "unknown"
    return str(hits).split(",")[0].strip() or "unknown"


def cohen_kappa(series_a, series_b):
    """Kappa on paired yes/no lists. None pairs are dropped."""
    from sklearn.metrics import cohen_kappa_score

    a, b = [], []
    for left, right in zip(series_a, series_b):
        if left is None or right is None:
            continue
        a.append(1 if left else 0)
        b.append(1 if right else 0)
    if len(a) < 2 or len(set(a + b)) < 2:
        return None, len(a)
    return float(cohen_kappa_score(a, b)), len(a)


def all_yes(values):
    return all(v is True for v in values)


def agrees(r1, r2, field):
    return parse_yes(r1.get(field)) == parse_yes(r2.get(field))


def merged_checklist(r1, r2, resolved):
    """Four booleans after discussion, or None if still disputed."""
    out = {}
    for field in ("scheme", "people", "time", "conduct"):
        if resolved and parse_yes(resolved.get(field)) is not None:
            out[field] = parse_yes(resolved.get(field))
        else:
            a, b = parse_yes(r1.get(field)), parse_yes(r2.get(field))
            if a is None or b is None:
                out[field] = None
            elif a != b:
                out[field] = None
            else:
                out[field] = a
    return out


def qualifies(checks):
    return all_yes(list(checks.values()))


def rank_key(row):
    try:
        return int(row.get("rank") or row.get("Rank") or 9999)
    except ValueError:
        return 9999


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
