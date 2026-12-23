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

from .phones import fold  # noqa: E402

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
            _backend = EspeakBackend("en-us", with_stress=False, language_switch="remove-flags")
        return _backend.phonemize(lines, separator=_SEP)


def words_of(text: str) -> list[str]:
    text = text.replace("’", "'").replace("‘", "'")
    return re.findall(r"[A-Za-z0-9]+(?:['-][A-Za-z0-9]+)*", text)


def expected_phones(text: str) -> tuple[list[str], list[Expected]]:
    """Each word is converted on its own so every phoneme keeps its word."""
    words = words_of(text)
    if not words:
        return [], []
    out = []
    for i, (word, line) in enumerate(zip(words, _phonemize(words), strict=True)):
        items = []
        weak = word.lower() in _WEAK
        for symbol in line.replace("|", " ").split():
            for c in fold(symbol):
                e = Expected(c, i, word, {c})
                if symbol in ("ɾ", "ʔ"):
                    e.accept |= {"t", "d"}
                if c in ("ʌ", "ɪ") or symbol == "ᵻ":  # reduced vowels vary freely
                    e.accept |= {"ʌ", "ɪ"}
                items.append(e)
        for k, e in enumerate(items):
            if e.phone in ("t", "d") and k == len(items) - 1 and len(items) > 1:
                e.accept |= {"t", "d"}
                e.optional = True
            if e.phone == "ŋ" and k == len(items) - 1 and word.lower().endswith("ing") and len(items) > 3:
                e.accept.add("n")  # "disputin'" is a normal accent
            if weak:
                if e.phone in ("eɪ", "ʌ", "æ", "ɑ", "u", "ʊ", "ɛ", "ɪ", "i"):
                    e.accept |= {"ʌ", "ɪ", "ʊ", "i", "ɛ", "ɚ"}
                if e.phone in ("h", "d", "v"):
                    e.optional = True
        out.extend(items)
    return words, out
