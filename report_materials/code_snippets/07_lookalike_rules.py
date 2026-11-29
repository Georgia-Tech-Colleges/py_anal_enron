def lookalike_reason(sender, subject, body, rules):
    """Id of the first rule that matches, or None."""
    sender = sender or ""
    subject = subject or ""
    body = body or ""
    for rule in rules:
        if rule["sender"] and rule["sender"].search(sender):
            return rule["id"]
        if rule["subject"] and rule["subject"].search(subject):
            return rule["id"]
        if rule["body"] and rule["body"].search(body):
            return rule["id"]
    return None
