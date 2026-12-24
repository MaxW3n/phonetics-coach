"""Our trained detector: decides which mismatches are real errors.

Gradient-boosted trees on top of the unchanged phoneme model, trained by
scripts/train_detector.py on two kinds of label: expert scores of 47,000 sounds,
and planted errors (scripts/planted.py), which teach it the voicing mistakes that
are common in deaf speech but rare in the expert-scored speech.
"""
import pickle
from functools import cache
from pathlib import Path

import numpy as np

from .align import Pair, is_error
from .phones import CLASSES, INDEX, distance

WINDOW = 3  # extra frames searched each side of a sound, as in align.py
MODEL = Path(__file__).with_name("detector.pkl")
# Raised from 0.0436 after a listener found most weak flags on deaf speech were false.
CUTOFF = 0.15
SCALARS = ["support", "average", "rival", "margin", "matched", "missing", "distance", "heard_prob", "length", "gap_before", "gap_after", "support_before", "support_after"]


def features(pairs: list[Pair], class_probs: np.ndarray) -> np.ndarray:
    """One row per expected sound: scalars, phone identity, then every class's peak log probability.

    Nothing here describes the speaker overall, so a correct sound is not
    marked down because the rest of the sentence was unclear.
    """
    T = len(class_probs)
    rows = []
    for k, p in enumerate(pairs):
        if p.expected is None:
            continue
        lo, hi = max(0, p.start - WINDOW), min(T, p.end + WINDOW + 1)
        window = class_probs[lo:hi] if hi > lo else np.zeros((1, len(CLASSES)), np.float32)
        good = [INDEX[c] for c in p.expected.accept]
        logs = np.log(np.maximum(window.max(0), 1e-5))
        others = np.delete(logs, good)
        support = np.log(max(p.support, 1e-5))
        scalars = [
            support, np.log(max(float(window[:, good].sum(1).mean()), 1e-5)), others.max(), support - others.max(),
            float(p.heard in p.expected.accept), float(p.heard is None),
            1.3 if p.heard is None else min(distance(a, p.heard) for a in p.expected.accept),
            p.heard_prob, min(p.end - p.start + 1, 50) / 10,
            min(max(p.start - pairs[k - 1].end, 0), 50) / 10 if k else 0.0,
            min(max(pairs[k + 1].start - p.end, 0), 50) / 10 if k + 1 < len(pairs) else 0.0,
            np.log(max(pairs[k - 1].support, 1e-5)) if k and pairs[k - 1].expected else 0.0,
            np.log(max(pairs[k + 1].support, 1e-5)) if k + 1 < len(pairs) and pairs[k + 1].expected else 0.0,
        ]
        one_hot = np.zeros(len(CLASSES)); one_hot[INDEX[p.expected.phone]] = 1
        rows.append(np.concatenate([scalars, one_hot, logs]))
    return np.array(rows, np.float32).reshape(-1, len(SCALARS) + 2 * len(CLASSES))



@cache
def _model():
    return pickle.loads(MODEL.read_bytes())  # our own file, shipped with the code


def risks(pairs: list[Pair], class_probs: np.ndarray, model=None) -> np.ndarray:
    """0 to 1 per expected sound. Above CUTOFF counts as an error.

    Always 0 when the expected sound was heard, because there is nothing to explain.
    """
    spoken = [p for p in pairs if p.expected is not None]
    if not spoken:
        return np.zeros(0)
    shown = np.array([is_error(p, 2) for p in spoken])  # 2: any mismatch, however uncertain
    return np.where(shown, (model or _model()).predict_proba(features(pairs, class_probs))[:, 1], 0.0)
