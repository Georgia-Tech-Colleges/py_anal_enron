from src.common import load_yaml
from src.lexicon import compile_lexicon, kept_raw, score_email

LEXICON = compile_lexicon(load_yaml("lexicon.yaml"))


def _hits(text, subject=""):
    return score_email(text, text, subject, LEXICON)["hits"]


def test_server_and_cafeteria_death_star_do_not_count():
    server = "Board replacement for E10K deathstar (chewbacca/skywalker)."
    menu = "Enjoy a $5 lunch: Death Star Dogs, Boba Fett Burgers, or Vader Veggieburgers."
    assert _hits(server) == []
    assert _hits(menu) == []


def test_harley_fat_boy_does_not_count():
    text = "Win a 2002 Harley-Davidson FAT BOY Motorcycle at the exhibit hall."
    assert "fat_boy" not in _hits(text)


def test_company_inc_does_not_count():
    text = 'American Central Gas Companies, Inc. ("Guarantor") for the benefit of Enron.'
    assert _hits(text) == []


def test_fatboy_sheet_counts():
    text = (
        "I made a new fatboy sheet that should fit all our customers profile. "
        "The template is in the new folder P:\\RealTime\\Fatboy\\Fatboysheet Template."
    )
    assert "fat_boy" in _hits(text)


def test_sign2_needs_a_fictional_cue_to_keep_its_points():
    bare = "We put on a counterflow schedule at the ISO and collected the congestion payment."
    owned = bare + " There was no intention to deliver."
    bare_score = score_email(bare, bare, "", LEXICON)
    owned_score = score_email(owned, owned, "", LEXICON)
    assert bare_score["sign2"] > 0
    assert kept_raw(bare_score, bare_score["fictional"]) == 0
    assert kept_raw(owned_score, owned_score["fictional"]) > 0


def test_quote_counts_less_than_the_new_text():
    quoted = "Thanks.\n\nSee the death star schedule with the ISO below."
    direct = "See the death star schedule with the ISO below."
    quoted_score = score_email("Thanks.", quoted, "", LEXICON)
    direct_score = score_email(direct, direct, "", LEXICON)
    assert quoted_score["name"] < direct_score["name"]
    assert quoted_score["name"] > 0


def test_get_shorty_needs_an_ancillary_term():
    assert _hits("Let's watch Get Shorty tonight.") == []
    assert "get_shorty" in _hits("Get Shorty: sell reserves day-ahead and buy them back hour-ahead.")


def test_ricochet_isp_address_does_not_count():
    text = "Service list: pjmuller@ricochet.net, CAISO schedule and MW update."
    assert "ricochet" not in _hits(text)


def test_short_subject_does_not_fuzzy_match():
    assert "ricochet" not in _hits("CAISO schedule MW update.", subject="Me")
    assert "death_star" not in _hits("CAISO schedule MW update.", subject="jforney")
