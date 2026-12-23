"""Audio + target text -> the JSON the frontend shows."""
from collections import Counter

import numpy as np

from .align import align
from .detector import CUTOFF, risks
from .g2p import expected_phones
from .phones import CLASSES
from .recognizer import HOP, RATE, Recognizer
from .tips import EXAMPLE, tip

THRESHOLD = 0.25  # the original fixed rule, kept for the comparisons in scripts/
UNRELIABLE = 0.45  # above this, sounds can no longer be matched to words with confidence
MIN_SECONDS, MAX_SECONDS, MAX_WORDS = 0.3, 180, 300
PAD = 0.25  # seconds of silence at each end, so a sound at the very edge is not missed

_recognizer = None


class InputError(ValueError):
    """The request cannot be analysed. The message is safe to show the user."""


def get_recognizer() -> Recognizer:
    global _recognizer
    if _recognizer is None:
        _recognizer = Recognizer()
    return _recognizer


def analyze(audio, text: str, recognizer=None) -> dict:
    words, expected = expected_phones(text)
    if not expected:
        raise InputError("Enter a sentence in English letters.")
    if len(words) > MAX_WORDS:
        raise InputError(f"Use {MAX_WORDS} words or fewer.")
    seconds = len(audio) / RATE
    if not MIN_SECONDS <= seconds <= MAX_SECONDS:
        raise InputError(f"The recording must be between {MIN_SECONDS} and {MAX_SECONDS} seconds long.")
    heard, probs = (recognizer or get_recognizer()).recognize(np.pad(audio, int(PAD * RATE)))
    if not heard:
        raise InputError("No speech was detected. Check the microphone and try again.")

    def at(frame):
        return round(min(max(frame * HOP / RATE - PAD, 0), seconds), 2)

    errors, totals, wrong = [], Counter(), Counter()
    pairs = align(expected, heard, probs)
    focus = Counter()
    spoken = [p for p in pairs if p.expected is not None]
    for p, risk in zip(spoken, risks(pairs, probs), strict=True):
        e = p.expected
        totals[e.word_index] += 1
        if risk > CUTOFF:
            focus[e.phone] += float(risk)
            wrong[e.word_index] += 1
            errors.append({
                "word": e.word, "word_index": e.word_index,
                "expected": e.phone, "expected_example": EXAMPLE[e.phone],
                "heard": p.heard, "heard_example": EXAMPLE.get(p.heard),
                "type": "deletion" if p.heard is None else "substitution",
                "tip": tip(e.phone, p.heard),
                "start": at(p.start), "end": at(p.end + 1),
                "confidence": round(float(risk), 2),
            })
    rate = len(errors) / len(expected)
    counts = Counter(x["expected"] for x in errors)
    return {
        "score": round(100 * (1 - rate)),
        "reliable": rate <= UNRELIABLE,
        "words": [{"word": w, "index": i, "ok": wrong[i] == 0, "score": round(100 * (1 - wrong[i] / totals[i])) if totals[i] else None}
                  for i, w in enumerate(words)],
        "errors": errors,
        "focus": [{"phone": p, "example": EXAMPLE[p], "count": counts[p]} for p, _ in sorted(focus.items(), key=lambda x: (-x[1], CLASSES.index(x[0])))[:3]],
    }
