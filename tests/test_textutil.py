from datetime import datetime, timezone

from src.textutil import (
    body_hash,
    date_is_ok,
    is_sent_folder,
    parse_date,
    split_new_text,
)


def test_split_original_message():
    text = "Thanks so much.\n\n -----Original Message-----\nFrom: Keiser, Kam\n"
    assert split_new_text(text) == "Thanks so much."


def test_split_forward():
    text = (
        "Please see below.\n"
        "----- Forwarded by Carol St Clair/HOU/ECT on 05/09/2000 04:37 PM -----\n"
        "Hello"
    )
    assert split_new_text(text) == "Please see below."


def test_split_keeps_unquoted_body():
    text = "I made a new fatboy sheet that should fit all our customers profile."
    assert split_new_text(text) == text


def test_split_drops_quoted_lines():
    assert split_new_text("OK\n> older message\n> more") == "OK"


def test_sent_folder_word_only():
    assert is_sent_folder(r"\Smith, Matt\Sent Items")
    assert is_sent_folder(r"\Notes Folders\Sent")
    assert is_sent_folder(r"\Saved Sent")
    assert not is_sent_folder(r"\Notes inbox")
    assert not is_sent_folder(r"\Discussion threads")
    assert not is_sent_folder(r"\consent forms")


def test_short_bodies_do_not_collapse():
    a = body_hash("thanks", "id-a", 80)
    b = body_hash("thanks", "id-b", 80)
    assert a != b


def test_long_identical_bodies_collapse():
    text = "schedule " * 30
    assert body_hash(text, "id-a", 80) == body_hash(text.upper(), "id-b", 80)


def test_date_window():
    ok = parse_date("2000-12-12T02:18:00.000Z")
    assert date_is_ok(ok, "1997-01-01", "2005-01-01")
    ancient = datetime(1980, 1, 1, tzinfo=timezone.utc)
    assert not date_is_ok(ancient, "1997-01-01", "2005-01-01")
    assert not date_is_ok(None, "1997-01-01", "2005-01-01")
