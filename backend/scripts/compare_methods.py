"""Rule, trained detector and an equal mix of both, on real voices.

1. Expert-scored learners of English (speechocean762 test speakers).
2. Planted errors in clear hearing speech, split by kind. Voicing swaps (v/f, z/s,
   g/k) matter most here: they are typical of deaf speech and rare in the training data.
Cutoffs for part 2 give each method 2% false alarms on hearing speakers 1-5.
The mix was tried once, with equal weights and no tuning.
"""
import json
import pickle
import random
import sys
from copy import deepcopy
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from train_detector import CACHE, RESULTS, load  # noqa: E402

from phonetics import corpus  # noqa: E402
from phonetics.align import align, raw_error_rate  # noqa: E402
from phonetics.detector import _saved, mix, separate_risks  # noqa: E402
from phonetics.g2p import expected_phones  # noqa: E402
from phonetics.phones import CONSONANTS, VOWELS, distance  # noqa: E402

test = load("test")
trees = _saved()["model"]


def methods(rule, detector):
    return {"rule": rule, "detector": detector, "mix": mix(rule, detector)}


report = {"expert_scored": {}, "planted": {}}
y = test["y"]
for name, s in methods(np.where(test["shown"], 1 - test["support"], 0), np.where(test["shown"], trees.predict_proba(test["X"])[:, 1], 0)).items():
    report["expert_scored"][name] = {}
    for rate in (0.02, 0.05, 0.10):
        flagged = s > np.quantile(s[~y], 1 - rate)
        report["expert_scored"][name][f"caught at {rate:.0%} false alarms"] = round(float(flagged[y].mean()), 3)


def recording(passage, number):
    title, body = corpus.TEXTS[passage]
    heard, probs = pickle.loads((CACHE / f"{passage}_hearing_{number}.pkl").read_bytes())
    expected = min((expected_phones(t)[1] for t in (body, title + " " + body)), key=lambda e: raw_error_rate(align(e, heard, probs)))
    return expected, heard, probs


def run(expected, heard, probs):
    pairs = align(expected, heard, probs)
    spoken = [p for p in pairs if p.expected is not None]
    return spoken, methods(*separate_risks(pairs, probs))


calibration = [run(*recording(p, n))[1] for p in corpus.TEXTS for n in range(1, 6)]
cut = {k: float(np.quantile(np.concatenate([c[k] for c in calibration]), 0.98)) for k in ("rule", "detector", "mix")}


def kind(a, b):
    if a in CONSONANTS:
        (pa, ma, va), (pb, mb, vb) = CONSONANTS[a], CONSONANTS[b]
        return "voicing" if (pa, ma) == (pb, mb) and va != vb else "place" if (ma, va) == (mb, vb) else "other consonant"
    return "similar vowel" if distance(a, b) <= 0.45 else "other vowel"


rng, caught = random.Random(1), {}
for passage in corpus.TEXTS:
    for number in range(6, 11):
        expected, heard, probs = recording(passage, number)
        spoken, _ = run(expected, heard, probs)
        good = {id(p.expected) for p in spoken if p.heard == p.expected.phone and len(p.expected.accept) == 1}
        for wanted in ("voicing", "place", "other consonant", "similar vowel", "other vowel"):
            spots = [(i, c) for i, e in enumerate(expected) if id(e) in good for c in (CONSONANTS if e.phone in CONSONANTS else VOWELS)
                     if c != e.phone and kind(e.phone, c) == wanted]
            for _ in range(4):
                trial, chosen = deepcopy(expected), set()
                for i, c in rng.sample(spots, min(12, len(spots))):
                    trial[i].phone, trial[i].accept = c, {c}
                    chosen.add(id(trial[i]))
                spoken, s = run(trial, heard, probs)
                mask = np.array([id(p.expected) in chosen for p in spoken])
                for k in s:
                    caught.setdefault(wanted, {}).setdefault(k, []).extend(s[k][mask] > cut[k])
for wanted, by in caught.items():
    report["planted"][wanted] = {"n": len(by["rule"])} | {k: round(float(np.mean(v)), 3) for k, v in by.items()}
(RESULTS / "methods.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=1)); print(cut)
