"""Lexicon score for scheme names and mechanism phrases."""

import re

from rapidfuzz import fuzz


def _compile_list(patterns):
    return [re.compile(p) for p in patterns or []]


def compile_lexicon(raw):
    families = []
    for item in raw["families"]:
        families.append(
            {
                "id": item["id"],
                "sign": int(item["sign"]),
                "weight": float(item["weight"]),
                "patterns": _compile_list(item.get("patterns")),
                "reject": _compile_list(item.get("reject")),
                "require_any": _compile_list(item.get("require_any")),
                "require_all": _compile_list(item.get("require_all")),
                "require_market": bool(item.get("require_market", False)),
                "fuzzy": [name.lower() for name in item.get("fuzzy") or []],
            }
        )
    return {
        "quote_weight": float(raw.get("quote_weight", 0.35)),
        "fuzzy_threshold": int(raw.get("fuzzy_threshold", 92)),
        "market": re.compile(raw["market"]),
        "fictional": _compile_list(raw.get("fictional")),
        "conceal": _compile_list(raw.get("conceal")),
        "families": families,
    }


def _matches(family, text, market):
    if not text:
        return False
    if any(p.search(text) for p in family["reject"]):
        return False
    if not any(p.search(text) for p in family["patterns"]):
        return False
    if family["require_market"] and not market.search(text):
        return False
    if family["require_all"] and not all(p.search(text) for p in family["require_all"]):
        return False
    if family["require_any"] and not any(p.search(text) for p in family["require_any"]):
        return False
    return True


def _fuzzy_hit(family, subject, context, market, threshold):
    if not subject or not family["fuzzy"]:
        return False
    folded = subject.lower().strip()
    if not any(
        len(folded) >= len(name) - 2 and fuzz.partial_ratio(name, folded) >= threshold
        for name in family["fuzzy"]
    ):
        return False
    if any(p.search(context) for p in family["reject"]):
        return False
    if family["require_market"] and not market.search(context):
        return False
    if family["require_all"] and not all(p.search(context) for p in family["require_all"]):
        return False
    if family["require_any"] and not any(p.search(context) for p in family["require_any"]):
        return False
    return True


def score_email(new_text, full_text, subject, lexicon):
    """Return raw points split by sign, plus the hit ids.

    Sign 1 is a scheme name. Sign 2 is a mechanism description.
    Signs 3 and 4 are schedule-mismatch and uneconomic-profit language.
    """
    new_text = new_text or ""
    full_text = full_text or ""
    subject = subject or ""
    context = subject + "\n" + new_text
    market = lexicon["market"]
    points = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0}
    hits = []
    for family in lexicon["families"]:
        if _matches(family, new_text, market) or _matches(family, subject, market):
            weight = family["weight"]
        elif _matches(family, full_text, market):
            weight = family["weight"] * lexicon["quote_weight"]
        elif _fuzzy_hit(family, subject, context, market, lexicon["fuzzy_threshold"]):
            weight = family["weight"]
        else:
            continue
        points[family["sign"]] += weight
        hits.append(family["id"])
    fictional = any(p.search(full_text) or p.search(subject) for p in lexicon["fictional"])
    conceal = any(p.search(full_text) or p.search(subject) for p in lexicon["conceal"])
    return {
        "name": points[1],
        "sign2": points[2],
        "other": points[3] + points[4],
        "hits": hits,
        "fictional": fictional,
        "conceal": conceal,
    }


def kept_raw(parts, fictional):
    """Sign 2 counts only together with a fictional-element cue."""
    sign2 = parts["sign2"] if fictional else 0.0
    return parts["name"] + sign2 + parts["other"]
