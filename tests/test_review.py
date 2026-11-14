from src.review_util import (
    cohen_kappa,
    merged_checklist,
    parse_yes,
    pick_final,
    primary_scheme,
    qualifies,
)


def test_parse_yes():
    assert parse_yes("Y") is True
    assert parse_yes("n") is False
    assert parse_yes("") is None
    assert parse_yes(None) is None


def test_merge_agreement():
    r1 = {"scheme": "Y", "people": "Y", "time": "Y", "conduct": "Y"}
    r2 = {"scheme": "y", "people": "1", "time": "yes", "conduct": "Y"}
    assert qualifies(merged_checklist(r1, r2, None))


def test_merge_needs_resolution():
    r1 = {"scheme": "Y", "people": "Y", "time": "Y", "conduct": "Y"}
    r2 = {"scheme": "Y", "people": "Y", "time": "Y", "conduct": "N"}
    assert not qualifies(merged_checklist(r1, r2, None))
    fixed = {"scheme": "Y", "people": "Y", "time": "Y", "conduct": "Y"}
    assert qualifies(merged_checklist(r1, r2, fixed))


def test_kappa_perfect():
    kappa, n = cohen_kappa([True, False, True], [True, False, True])
    assert n == 3
    assert kappa == 1.0


def test_pick_respects_scheme_cap():
    rows = [
        {"rank": "1", "hits": "ricochet", "sender": "a@enron.com"},
        {"rank": "2", "hits": "ricochet", "sender": "b@enron.com"},
        {"rank": "3", "hits": "ricochet", "sender": "c@enron.com"},
        {"rank": "4", "hits": "fat_boy", "sender": "d@enron.com"},
    ]
    chosen, _ = pick_final(rows, 5, 2, 3)
    assert len(chosen) == 3
    assert sum(1 for r in chosen if primary_scheme(r["hits"]) == "ricochet") == 2


def test_pick_three_senders():
    rows = [
        {"rank": "1", "hits": "fat_boy", "sender": "a@enron.com"},
        {"rank": "2", "hits": "death_star", "sender": "b@enron.com"},
        {"rank": "3", "hits": "load_shift", "sender": "c@enron.com"},
        {"rank": "4", "hits": "counterflow", "sender": "d@enron.com"},
    ]
    chosen, notes = pick_final(rows, 3, 2, 3)
    assert len(chosen) == 3
    senders = {r["sender"] for r in chosen}
    assert len(senders) == 3
    assert not notes
