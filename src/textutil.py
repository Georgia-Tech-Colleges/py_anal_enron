"""Text, date, and folder cleanup used by stage 1."""

import hashlib
import re
from datetime import datetime, timezone

# Outlook / Notes quote markers. The text above the marker is the new message.
_QUOTE = re.compile(
    r"(?im)^[ \t]*(-{5,}\s*original message\s*-{5,}|-{5,}\s*forwarded by\b|_{10,})"
)
_SENT_LEAF = re.compile(r"(^|[^a-z])sent([^a-z]|$)")


def split_new_text(text):
    """Return the text the sender wrote, without the quoted trail."""
    if not text:
        return ""
    match = _QUOTE.search(text)
    head = text[: match.start()] if match else text
    lines = [ln for ln in head.splitlines() if not ln.lstrip().startswith(">")]
    return "\n".join(lines).strip()


def normalize_text(text):
    return re.sub(r"\s+", " ", text or "").strip().lower()


def body_hash(text, message_id, min_chars):
    """Hash a long body. Short bodies stay unique so 'thanks' does not collapse."""
    norm = normalize_text(text)
    if len(norm) < min_chars:
        return "id:" + message_id
    return hashlib.md5(norm.encode()).hexdigest()


def parse_date(value):
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def date_is_ok(dt, start, end):
    """start inclusive, end exclusive. Both are YYYY-MM-DD strings."""
    if dt is None:
        return False
    lo = datetime.fromisoformat(start).replace(tzinfo=timezone.utc)
    hi = datetime.fromisoformat(end).replace(tzinfo=timezone.utc)
    return lo <= dt < hi


def is_sent_folder(folder):
    """True when the last path piece is a Sent folder, not 'consent' or 'presentations'."""
    if not folder:
        return False
    leaf = str(folder).replace("/", "\\").split("\\")[-1].lower()
    return bool(_SENT_LEAF.search(leaf))


def clean_address(value):
    if not value:
        return None
    addr = str(value).strip().lower()
    return addr or None


def recipient_list(*groups):
    out = []
    seen = set()
    for group in groups:
        for item in group or []:
            addr = clean_address((item or {}).get("address"))
            if addr and addr not in seen:
                seen.add(addr)
                out.append(addr)
    return out
