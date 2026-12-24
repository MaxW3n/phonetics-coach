"""Makes labelled errors without human labelling.

Take a sound that experts scored as correct and change the expected text instead
of the audio: a clear "fan" checked against "van" is a voicing error by construction.
"""
import pickle
import random
from copy import deepcopy

import numpy as np
from train_detector import CACHE

from phonetics.align import align, is_error
from phonetics.detector import features
from phonetics.phones import CONSONANTS, VOWELS, distance

GOOD_SCORE = 1.8


def kind(a, b):
    if a in CONSONANTS:
        (pa, ma, va), (pb, mb, vb) = CONSONANTS[a], CONSONANTS[b]
        return "voicing" if (pa, ma) == (pb, mb) and va != vb else "place" if (ma, va) == (mb, vb) else "other consonant"
    return "similar vowel" if distance(a, b) <= 0.45 else "other vowel"


# Weighted towards mistakes that are common in deaf speech.
WEIGHTS = {"voicing": 6, "place": 2, "other consonant": 1, "similar vowel": 2, "other vowel": 1}


def options(phone):
    pool = [c for c in (CONSONANTS if phone in CONSONANTS else VOWELS) if c != phone]
    counts = {}
    for c in pool:
        counts[kind(phone, c)] = counts.get(kind(phone, c), 0) + 1
    return pool, [WEIGHTS[kind(phone, c)] / counts[kind(phone, c)] for c in pool]


def planted(split, share=0.2, seed=0):
    """Features of swapped sounds only, with speaker and whether the app could show them."""
    rng = random.Random(seed)
    X, speaker, shown, support = [], [], [], []
    for r in pickle.loads((CACHE / f"scored_{split}.pkl").read_bytes()):
        probs = r["probs"].astype(np.float32)
        score = {id(e): s for e, s in zip(r["expected"], r["scores"])}
        good = {id(p.expected) for p in align(r["expected"], r["heard"], probs) if p.expected and p.heard in p.expected.accept and score[id(p.expected)] >= GOOD_SCORE}
        spots = [i for i, e in enumerate(r["expected"]) if id(e) in good and len(e.accept) == 1]
        if not spots:
            continue
        trial, chosen = deepcopy(r["expected"]), set()
        for i in rng.sample(spots, max(1, round(len(spots) * share))):
            new = rng.choices(*options(trial[i].phone))[0]
            trial[i].phone, trial[i].accept = new, {new}
            chosen.add(id(trial[i]))
        pairs = align(trial, r["heard"], probs)
        spoken = [p for p in pairs if p.expected is not None]
        mask = np.array([id(p.expected) in chosen for p in spoken])
        X.append(features(pairs, probs)[mask])
        shown += [is_error(p, 2) for p, m in zip(spoken, mask) if m]
        support += [p.support for p, m in zip(spoken, mask) if m]
        speaker += [r["speaker"]] * int(mask.sum())
    return dict(X=np.concatenate(X), speaker=np.array(speaker), shown=np.array(shown), support=np.array(support))
