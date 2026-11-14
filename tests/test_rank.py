from src.classify import fit_classifier
from src.rank import final_score, lexicon_unit, thread_key


def test_thread_key_strips_reply_prefixes():
    assert thread_key("RE: FW: New Fatboy Sheet", "a") == thread_key("New Fatboy Sheet", "b")


def test_empty_subject_stays_its_own_thread():
    assert thread_key("", "one") != thread_key("", "two")
    assert thread_key("   ", "one") == "id:one"


def test_lexicon_unit_is_capped():
    assert lexicon_unit(0, 8) == 0
    assert lexicon_unit(4, 8) == 0.5
    assert lexicon_unit(20, 8) == 1


def test_final_score_uses_each_weight():
    weights = {
        "lexicon": 0.5,
        "semantic": 0.35,
        "classifier": 0.15,
        "conceal": 0.05,
        "seed": 0.05,
        "peak": 0.05,
        "lexicon_cap": 8,
    }
    quiet = final_score(0, 0, 0, False, False, False, weights)
    loud = final_score(8, 1, 1, True, True, True, weights)
    assert quiet == 0
    assert loud == 0.5 + 0.35 + 0.15 + 0.05 + 0.05 + 0.05


def test_classifier_fits_two_obvious_classes():
    scheme = "fictitious load counterflow congestion payment no intention to deliver"
    ordinary = "lunch tomorrow in the cafeteria see you at noon"
    texts = [scheme] * 12 + [ordinary] * 12
    labels = [1] * 12 + [0] * 12
    vectorizer, model, metrics = fit_classifier(texts, labels)
    assert metrics is not None
    assert metrics["precision"] > 0.9
    assert model.predict(vectorizer.transform([scheme]))[0] == 1
    assert model.predict(vectorizer.transform([ordinary]))[0] == 0
