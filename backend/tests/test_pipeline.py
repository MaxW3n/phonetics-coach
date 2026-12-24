import numpy as np
import pytest

from phonetics.align import align, is_error
from phonetics.g2p import expected_phones, words_of
from phonetics.phones import CLASSES, INDEX, distance, fold
from phonetics.pipeline import THRESHOLD, InputError, analyze
from phonetics.tips import EXAMPLE, HOW, tip


class Fake:
    """Pretends the speaker said exactly `phones`, ten frames each."""

    def __init__(self, phones):
        self.phones = phones

    def recognize(self, audio):
        probs = np.full((len(self.phones) * 10 + 10, len(CLASSES)), 1e-4, np.float32)
        heard = []
        for i, p in enumerate(self.phones):
            probs[i * 10 + 4:i * 10 + 6, INDEX[p]] = 0.95
            heard.append((p, i * 10 + 4, i * 10 + 5, 0.95))
        return heard, probs


AUDIO = np.zeros(32_000, np.float32)


def say(text, change=lambda p: p):
    phones = [e.phone for e in expected_phones(text)[1]]
    return analyze(AUDIO, text, Fake(change(phones)))


def test_folding():
    assert fold("ɔːɹ") == ["ɑ", "ɹ"]
    assert fold("tʃʲ") == ["tʃ"]
    assert fold("ɑu5") == ["aʊ"]
    assert fold("s^") == ["s"]
    assert fold("eː") == ["eɪ"]
    assert fold("ç") == ["ʃ"]


def test_distance_is_symmetric_and_ordered():
    assert all(distance(a, b) == distance(b, a) for a in CLASSES for b in CLASSES)
    assert distance("s", "z") < distance("s", "m") < distance("s", "i")


def test_every_phone_has_text():
    assert set(CLASSES) == set(EXAMPLE) == set(HOW)
    assert all(tip(a, b) for a in CLASSES for b in [None, *CLASSES] if a != b)


def test_words_keep_apostrophes():
    assert words_of("Don’t stop, ninety-three!") == ["Don't", "stop", "ninety-three"]


def test_correct_speech_has_no_errors():
    r = say("The sun shone out warmly")
    assert r["errors"] == [] and r["score"] == 100 and all(w["ok"] for w in r["words"])


def test_substitution_names_word_and_sound():
    r = say("The sun", lambda p: ["θ" if x == "s" else x for x in p])
    (e,) = r["errors"]
    assert (e["word"], e["expected"], e["heard"], e["type"]) == ("sun", "s", "θ", "substitution")


def test_deletion():
    r = say("The sun", lambda p: [x for x in p if x != "s"])
    (e,) = r["errors"]
    assert (e["word"], e["expected"], e["heard"], e["type"]) == ("sun", "s", None, "deletion")


def test_repeated_word_is_located():
    r = say("sun and sun", lambda p: p[:-3] + ["θ"] + p[-2:])
    assert [e["word_index"] for e in r["errors"]] == [2]


def test_low_support_is_needed():
    expected = expected_phones("sun")[1]
    probs = np.zeros((30, len(CLASSES)), np.float32)
    probs[5, INDEX["s"]] = 0.45
    pairs = align(expected, [("θ", 5, 5, 0.5), ("ʌ", 15, 15, 0.9), ("n", 25, 25, 0.9)], probs)
    assert not is_error(pairs[0], THRESHOLD)


def test_unreliable_when_mostly_wrong():
    assert say("The sun shone out warmly", lambda p: ["m"] * 4)["reliable"] is False


@pytest.mark.parametrize("text,audio", [("", AUDIO), ("...", AUDIO), ("sun", AUDIO[:100]), ("sun " * 301, AUDIO)])
def test_bad_input(text, audio):
    with pytest.raises(InputError):
        analyze(audio, text, Fake(["s"]))


def test_no_speech():
    with pytest.raises(InputError):
        analyze(AUDIO, "sun", Fake([]))


def test_consonants_never_pair_with_vowels():
    r = say("sun", lambda p: ["i", *p[1:]])
    assert [(e["expected"], e["heard"]) for e in r["errors"]] == [("s", None)]


@pytest.mark.parametrize("text,said,word", [("Give me the van", ("v", "f"), "van"), ("The big pig", ("ɡ", "k"), "pig")])
def test_voicing_errors_are_caught(text, said, word):
    def change(p):
        i = len(p) - 1 - p[::-1].index(said[0])
        return p[:i] + [said[1]] + p[i + 1:]
    assert [(e["word"], e["expected"], e["heard"]) for e in say(text, change)["errors"]] == [(word, *said)]


@pytest.mark.parametrize("text,drop", [("traveller", "ʌ"), ("grandfather", "d"), ("ninety", "t"), ("north", "ɹ"), ("more", "ɹ")])
def test_normal_dropped_sounds_are_not_errors(text, drop):
    def change(p):
        i = p.index(drop)
        return p[:i] + p[i + 1:]
    assert say(text, change)["errors"] == []


def test_stressed_t_after_n_still_counts():
    assert not next(e for e in expected_phones("contain")[1] if e.phone == "t").optional


def test_skipped_word_is_one_entry():
    r = say("the soup was warm", lambda p: p[:2] + p[5:])
    (e,) = r["errors"]
    assert e["skipped"] and e["word"] == "soup" and "soup" in e["tip"]
    assert r["words"][1]["score"] == 0 and r["focus"] == []


def test_skipped_word_survives_a_stray_sound():
    r = say("Is the chicken spicy", lambda p: p[:5] + p[-5:])
    (e,) = r["errors"]
    assert e["skipped"] and e["word"] == "chicken" and r["reliable"]


def test_mostly_skipped_sentence_is_unreliable():
    assert say("Is the chicken spicy", lambda p: p[:2])["reliable"] is False
