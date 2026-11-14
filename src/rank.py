"""Thread key and the stage 5 weighted score."""

import re

_PREFIX = re.compile(r"(?i)^\s*(re|fw|fwd)\s*:\s*")


def thread_key(subject, message_id):
    """Group replies. An empty subject stays its own thread."""
    text = subject or ""
    previous = None
    while previous != text:
        previous = text
        text = _PREFIX.sub("", text)
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text if text else "id:" + message_id


def lexicon_unit(raw, cap):
    if raw <= 0 or cap <= 0:
        return 0.0
    return min(raw, cap) / cap


def final_score(lexicon_raw, semantic, classifier, conceal, seed, peak, weights):
    """Weighted sum. Classifier is 0 until labels/labels.csv exists."""
    semantic = 0.0 if semantic is None else max(0.0, semantic)
    classifier = 0.0 if classifier is None else classifier
    return (
        weights["lexicon"] * lexicon_unit(lexicon_raw, weights["lexicon_cap"])
        + weights["semantic"] * semantic
        + weights["classifier"] * classifier
        + weights["conceal"] * (1.0 if conceal else 0.0)
        + weights["seed"] * (1.0 if seed else 0.0)
        + weights["peak"] * (1.0 if peak else 0.0)
    )
