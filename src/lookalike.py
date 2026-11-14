"""Stage 4 rules that flag ordinary mail the lexicon can mistake for a scheme."""

import re


def compile_rules(raw):
    compiled = []
    for rule in raw["rules"]:
        compiled.append(
            {
                "id": rule["id"],
                "sender": re.compile(rule["sender"]) if rule.get("sender") else None,
                "subject": re.compile(rule["subject"]) if rule.get("subject") else None,
                "body": re.compile(rule["body"]) if rule.get("body") else None,
            }
        )
    return compiled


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
