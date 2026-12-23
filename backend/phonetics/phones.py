"""One shared English phoneme set for the text side and the audio side.

The model knows 392 symbols from many languages. Each one is folded into the
38 classes below, so "expected" and "heard" are always comparable.
"""
import re
import unicodedata

# class: (type, place, manner, voiced)
CONSONANTS = {
    "p": ("lips", "stop", False), "b": ("lips", "stop", True), "m": ("lips", "nasal", True),
    "w": ("lips", "glide", True), "f": ("lip-teeth", "fricative", False), "v": ("lip-teeth", "fricative", True),
    "θ": ("teeth", "fricative", False), "ð": ("teeth", "fricative", True),
    "t": ("ridge", "stop", False), "d": ("ridge", "stop", True), "n": ("ridge", "nasal", True),
    "s": ("ridge", "fricative", False), "z": ("ridge", "fricative", True), "l": ("ridge", "liquid", True),
    "ɹ": ("palate", "liquid", True), "ʃ": ("palate", "fricative", False), "ʒ": ("palate", "fricative", True),
    "tʃ": ("palate", "affricate", False), "dʒ": ("palate", "affricate", True), "j": ("palate", "glide", True),
    "k": ("back", "stop", False), "ɡ": ("back", "stop", True), "ŋ": ("back", "nasal", True),
    "h": ("throat", "fricative", False),
}
# class: (height 0 close..3 open, backness 0 front..2 back, rounded, glides)
VOWELS = {
    "i": (0, 0, False, False), "ɪ": (0.7, 0.3, False, False), "eɪ": (1.2, 0, False, True), "ɛ": (2, 0.2, False, False),
    "æ": (2.7, 0.3, False, False), "ʌ": (1.8, 1.2, False, False), "ɚ": (1.5, 1, False, False), "ɑ": (3, 1.8, False, False),
    "oʊ": (1.2, 2, True, True), "ʊ": (0.7, 1.7, True, False), "u": (0, 2, True, False),
    "aɪ": (2.5, 0.8, False, True), "aʊ": (2.5, 1.2, True, True), "ɔɪ": (1.8, 1.6, True, True),
}
CLASSES = list(CONSONANTS) + list(VOWELS)
INDEX = {c: i for i, c in enumerate(CLASSES)}

# Symbol -> class or classes. Compounds such as "ɔːɹ" become vowel + r.
_EXACT = {
    "əl": "ʌ l", "n̩": "ʌ n", "l̩": "ʌ l", "r̩": "ɚ", "iə": "i ʌ", "aɪɚ": "aɪ ɚ", "aɪə": "aɪ ʌ", "ɔːɹ": "ɑ ɹ", "oːɹ": "ɑ ɹ",
    "ɑːɹ": "ɑ ɹ", "ɛɹ": "ɛ ɹ", "ɪɹ": "ɪ ɹ", "ʊɹ": "ʊ ɹ", "eə": "ɛ ɹ", "ʊə": "ʊ ɹ", "ju": "j u", "ts": "t s", "pf": "p f",
    "dZ": "dʒ", "tS": "tʃ", "S": "ʃ", "N": "ŋ", "X": "h", "tɕ": "tʃ", "dʑ": "dʒ", "ph": "p", "th": "t", "kh": "k",
    "tɕh": "tʃ", "tsh": "t s", "ts.": "tʃ", "ts.h": "tʃ", "s.": "ʃ", "əʊ": "oʊ", "ər": "ɚ", "sx": "ʃ",
    "ei": "eɪ", "ai": "aɪ", "au": "aʊ", "ɑu": "aʊ", "ou": "oʊ", "oe": "ʊ", "oɪ": "ɔɪ", "ɔø": "ɔɪ", "onɡ": "oʊ ŋ", "eʊ": "oʊ",
}
_UNITS = ["tʃ", "dʒ", "aɪ", "aʊ", "ɔɪ", "eɪ", "oʊ"]
_SINGLE = {
    **{c: c for c in "pbmwfvθðtdnszlɹʃʒjkɡŋhiɪɛæʌɚʊu"},
    "ɾ": "d", "ʔ": "t", "r": "ɹ", "ʁ": "ɹ", "ɻ": "ɹ", "ɽ": "ɹ", "β": "v", "ʋ": "v", "ɸ": "f", "x": "h", "χ": "h", "ħ": "h",
    "ɕ": "ʃ", "ʂ": "ʃ", "ʑ": "ʒ", "ʐ": "ʒ", "ʝ": "j", "ʎ": "l", "ɭ": "l", "ɫ": "l", "ɬ": "l", "ɲ": "n", "ɳ": "n",
    "ɴ": "ŋ", "ɣ": "ɡ", "ɟ": "ɡ", "g": "ɡ", "c": "k", "q": "k", "ʈ": "t", "ɖ": "d", "ʕ": "h",
    "ə": "ʌ", "ɐ": "ʌ", "ɵ": "ʌ", "ɜ": "ɚ", "ɑ": "ɑ", "a": "ɑ", "ä": "ɑ", "ɒ": "ɑ", "ɔ": "ɑ", "o": "oʊ", "e": "ɛ",
    "ᵻ": "ɪ", "ɨ": "ɪ", "ʉ": "u", "ɯ": "u", "y": "u", "ø": "ʊ", "œ": "ʊ",
}


def fold(symbol: str) -> list[str]:
    """Fold any model or espeak symbol into zero or more classes."""
    if symbol in _EXACT:
        return _EXACT[symbol].split()
    if symbol in INDEX:
        return [symbol]
    if symbol in ("eː", "e:"):
        return ["eɪ"]
    s = re.sub(r"[0-9ːː:.\[\]^\"ʲʰᵝˤ]", "", symbol)
    if s in _EXACT:
        return _EXACT[s].split()
    s = s.replace("ç", "ɕ")  # stripping accents would turn it into c
    s = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))
    if s.endswith("ɜ") and len(s) > 1:  # Mandarin tone mark in this vocabulary
        s = s[:-1]
    out, i = [], 0
    while i < len(s):
        if s[i:i + 2] in _UNITS:
            out.append(s[i:i + 2]); i += 2
            continue
        c = _SINGLE.get(s[i])
        if c and (not out or out[-1] != c):
            out.append(c)
        i += 1
    return out


def distance(a: str, b: str) -> float:
    """0 for identical sounds, up to 1 for unrelated ones of the same kind.

    A consonant against a vowel costs more than two gaps, so they never pair up.
    """
    if a == b:
        return 0.0
    if a in CONSONANTS and b in CONSONANTS:
        (pa, ma, va), (pb, mb, vb) = CONSONANTS[a], CONSONANTS[b]
        return min(1.0, 0.1 + 0.35 * (pa != pb) + 0.35 * (ma != mb) + 0.2 * (va != vb))
    if a in VOWELS and b in VOWELS:
        x, y = VOWELS[a], VOWELS[b]
        return min(0.9, 0.15 + 0.15 * abs(x[0] - y[0]) + 0.12 * abs(x[1] - y[1]) + 0.08 * (x[2] != y[2]) + 0.08 * (x[3] != y[3]))
    if {a, b} in ({"ɹ", "ɚ"}, {"w", "u"}, {"j", "i"}, {"l", "ʊ"}):
        return 0.4
    return 1.3
