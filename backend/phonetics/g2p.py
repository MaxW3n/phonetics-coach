"""Text -> the phonemes a General American speaker would be expected to say."""
import os
import re
import threading
from dataclasses import dataclass, field

import espeakng_loader

os.environ.setdefault("ESPEAK_DATA_PATH", espeakng_loader.get_data_path())
from phonemizer.backend import EspeakBackend  # noqa: E402
from phonemizer.backend.espeak.wrapper import EspeakWrapper  # noqa: E402
from phonemizer.separator import Separator  # noqa: E402

from .phones import VOWELS, fold  # noqa: E402

EspeakWrapper.set_library(espeakng_loader.get_library_path())
_SEP = Separator(phone=" ", word=" | ", syllable="")
_WEAK = set("a an and the of to for from at as was were is are his her him he them that than but or can could would should had has have you your with in it".split())
_lock = threading.Lock()
_backend = None


@dataclass
class Expected:
    phone: str
    word_index: int
    word: str
    accept: set = field(default_factory=set)  # classes that count as correct
    optional: bool = False  # fluent speakers often drop it


def _phonemize(lines):
    global _backend
    with _lock:
        if _backend is None:
            _backend = EspeakBackend("en-us", with_stress=True, language_switch="remove-flags")
        return _backend.phonemize(lines, separator=_SEP)


def words_of(text: str) -> list[str]:
    text = text.replace("’", "'").replace("‘", "'")
    return re.findall(r"[A-Za-z0-9]+(?:['-][A-Za-z0-9]+)*", text)


def _allow_variants(items: list[Expected], stressed: list[bool], word: str) -> None:
    """Marks pronunciations many fluent speakers use, so they are never called errors."""
    last = len(items) - 1
    vowels = [e.phone in VOWELS for e in items]
    for k, e in enumerate(items):
        before = items[k - 1].phone if k else None
        weak_vowel_next = k < last and vowels[k + 1] and not stressed[k + 1]
        consonant_next = k < last and not vowels[k + 1]
        if e.phone in ("ʌ", "ɪ"):  # reduced vowels vary freely
            e.accept |= {"ʌ", "ɪ"}
        if e.phone in ("t", "d") and k == last and last > 0:
            e.accept |= {"t", "d"}
            e.optional = True
        if before == "n" and e.phone in ("t", "d") and (weak_vowel_next or consonant_next):  # "ninedy", "granfather"
            e.accept.add("d")
            e.optional = True
        if sum(vowels) >= 3 and vowels[k] and not stressed[k] and 0 < k < last:  # "trav'ler", "us'ly"
            if e.phone == "ʌ" and items[k + 1].phone in ("l", "ɹ", "n") or e.phone == "u" and items[k + 1].phone == "ʌ":
                e.optional = True
        if e.phone == "ɹ" and k and vowels[k - 1] and (k == last or consonant_next):  # "mo'", "nawth"
            e.optional = True
        if e.phone == "ɚ":
            e.accept |= {"ɹ"} | (set() if stressed[k] else {"ʌ"})
        if e.phone == "ɔɪ":  # the model mixes these up even for clear hearing speakers
            e.accept |= {"ɑ", "oʊ"}
        if e.phone == "ŋ" and k == last and word.endswith("ing") and len(items) > 3:
            e.accept.add("n")
        if word in _WEAK:
            if e.phone in ("eɪ", "ʌ", "æ", "ɑ", "u", "ʊ", "ɛ", "ɪ", "i"):
                e.accept |= {"ʌ", "ɪ", "ʊ", "i", "ɛ", "ɚ"}
            if e.phone in ("h", "d", "v"):
                e.optional = True


def expected_phones(text: str) -> tuple[list[str], list[Expected]]:
    """Each word is converted on its own so every phoneme keeps its word."""
    words = words_of(text)
    if not words:
        return [], []
    out = []
    for i, (word, line) in enumerate(zip(words, _phonemize(words), strict=True)):
        items, stressed = [], []
        for symbol in line.replace("|", " ").split():
            plain = symbol.strip("ˈˌ")
            for c in fold(plain):
                items.append(Expected(c, i, word, {c, "t", "d"} if plain in ("ɾ", "ʔ") else {c}))
                stressed.append(plain != symbol)
        _allow_variants(items, stressed, word.lower())
        out.extend(items)
    return words, out
