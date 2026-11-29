def normalize_text(text):
    return re.sub(r"\s+", " ", text or "").strip().lower()


def body_hash(text, message_id, min_chars):
    """Hash a long body. Short bodies stay unique so 'thanks' does not collapse."""
    norm = normalize_text(text)
    if len(norm) < min_chars:
        return "id:" + message_id
    return hashlib.md5(norm.encode()).hexdigest()
