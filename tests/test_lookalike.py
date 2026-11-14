from src.common import load_yaml
from src.lookalike import compile_rules, lookalike_reason

RULES = compile_rules(load_yaml("lookalike.yaml"))


def test_known_lookalikes():
    assert lookalike_reason("pete.davis@enron.com", "Schedules", "load", RULES) == "pete_davis"
    assert lookalike_reason("a@ftenergy.com", "Conference", "join us", RULES) == "newsletter_sender"
    assert lookalike_reason("a@enron.com", "Weekend Outage Report", "server", RULES) == "outage_report"
    assert lookalike_reason("a@enron.com", "FYI", "Reprinted from the Los Angeles Times", RULES) == "article"
    assert lookalike_reason("ann.schmidt@enron.com", "Enron Mentions", "ricochet", RULES) == "news_clip"
    assert lookalike_reason("jeff.dasovich@enron.com", "A.00-11-038 ALJ Pulsifer Ruling", "docket", RULES) == "cpuc_docket"


def test_ordinary_desk_mail_is_not_a_lookalike():
    assert lookalike_reason("geir.solberg@enron.com", "New Fatboy Sheet", "realtime template", RULES) is None
