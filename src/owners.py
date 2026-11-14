"""Map a mailbox id such as FORNEY-J to the addresses that person actually used."""

import re

def surname(mailbox):
    base = mailbox.split("-")[0].lower()
    return re.sub(r"\d+$", "", base)


def _tokens(address):
    local = address.split("@")[0].lower()
    return [t for t in re.split(r"[^a-z]+", local) if len(t) >= 4]


def address_matches_mailbox(address, mailbox):
    """True if the address looks like this mailbox's owner.

    Handles the corpus quirks: m..forney@enron.com, b..sanders@enron.com,
    and CRANDELL-S vs sean.crandall@enron.com (one letter).
    """
    name = surname(mailbox)
    if not name or not address:
        return False
    for token in _tokens(address):
        if name == token or name in token:
            return True
        if len(name) == len(token) and sum(a != b for a, b in zip(name, token)) == 1:
            return True
    return False


def select_owners(candidates, mailbox, min_count):
    """candidates is a list of (address, count), highest count first or not."""
    matched = [
        (addr, n)
        for addr, n in candidates
        if addr and n >= min_count and address_matches_mailbox(addr, mailbox)
    ]
    return sorted(matched, key=lambda item: (-item[1], item[0]))


def select_fallback(candidates, mailbox, min_count):
    """Owner guess for a mailbox with no Sent folder.

    Counts here include everyone who merely wrote to the mailbox, so a shared
    surname is not enough. Keep @enron.com addresses that are at least a fifth
    of the leading one.
    """
    matched = select_owners(candidates, mailbox, min_count)
    enron = [(addr, n) for addr, n in matched if addr.endswith("@enron.com")]
    if not enron:
        return matched[:1]
    leading = enron[0][1]
    return [(addr, n) for addr, n in enron if n >= max(min_count, 0.2 * leading)]
