from src.owners import address_matches_mailbox, select_owners


def test_forney_keeps_both_real_addresses():
    # Counts observed in this dump's Sent Items.
    found = select_owners(
        [
            ("m..forney@enron.com", 375),
            ("john.forney@enron.com", 27),
            ("no.address@enron.com", 1),
        ],
        "FORNEY-J",
        min_count=5,
    )
    assert [a for a, _ in found] == ["m..forney@enron.com", "john.forney@enron.com"]


def test_sanders_drops_assistant():
    found = select_owners(
        [
            ("richard.sanders@enron.com", 1571),
            ("b..sanders@enron.com", 315),
            ("twanda.sweet@enron.com", 129),
        ],
        "SANDERS-R",
        min_count=5,
    )
    assert [a for a, _ in found] == ["richard.sanders@enron.com", "b..sanders@enron.com"]


def test_crandell_spelling():
    assert address_matches_mailbox("sean.crandall@enron.com", "CRANDELL-S")
    found = select_owners([("sean.crandall@enron.com", 149)], "CRANDELL-S", min_count=5)
    assert found == [("sean.crandall@enron.com", 149)]


def test_guzman_fallback_ignores_other_people_and_personal_mail():
    from src.owners import select_fallback

    found = select_fallback(
        [
            ("mark.guzman@enron.com", 1035),
            ("dave.guzman@fluor.com", 18),
            ("guzman27@email.msn.com", 15),
            ("thinkguzman@yahoo.com", 6),
        ],
        "GUZMAN-M",
        min_count=5,
    )
    assert found == [("mark.guzman@enron.com", 1035)]


def test_steffes_double_dot():
    assert address_matches_mailbox("d..steffes@enron.com", "STEFFES-J")
    assert not address_matches_mailbox("elizabeth.sager@enron.com", "STEFFES-J")
