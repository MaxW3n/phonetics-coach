"""The fixed rule against our detector, trained with and without planted errors.

1. Expert-scored learners of English (speechocean762 test speakers).
2. Planted errors in clear hearing speech, split by kind. Voicing swaps (v/f, z/s,
   g/k) matter most here: they are typical of deaf speech and rare in the training data.
In part 2 the detector uses the app's cutoff, and the others get the same false-alarm
rate on hearing speakers 1-5.
"""
import json
import pickle
import random
import sys
from copy import deepcopy
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from planted import kind  # noqa: E402
from train_detector import CACHE, RESULTS, load  # noqa: E402

from phonetics import corpus  # noqa: E402
from phonetics.align import align, is_error, raw_error_rate  # noqa: E402
from phonetics.detector import CUTOFF, _model, risks  # noqa: E402
from phonetics.g2p import expected_phones  # noqa: E402
from phonetics.phones import CONSONANTS, VOWELS  # noqa: E402

test = load("test")
plain = pickle.loads((CACHE / "detector_without_planted.pkl").read_bytes())


def rule(pairs):
    return np.array([1 - p.support if is_error(p, 2) else 0 for p in pairs if p.expected is not None])


report = {"expert_scored": {}, "planted": {}}
y = test["y"]
both = {"rule": np.where(test["shown"], 1 - test["support"], 0),
        "without planted errors": np.where(test["shown"], plain.predict_proba(test["X"])[:, 1], 0),
        "detector": np.where(test["shown"], _model().predict_proba(test["X"])[:, 1], 0)}
for name, s in both.items():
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
    return spoken, {"rule": rule(pairs), "without planted errors": risks(pairs, probs, plain), "detector": risks(pairs, probs)}


calibration = [run(*recording(p, n))[1] for p in corpus.TEXTS for n in range(1, 6)]
pooled = {k: np.concatenate([c[k] for c in calibration]) for k in calibration[0]}
rate = float((pooled["detector"] > CUTOFF).mean())  # what the app's cutoff allows
cut = {k: CUTOFF if k == "detector" else float(np.quantile(v, 1 - rate)) for k, v in pooled.items()}
report["planted_false_alarm_rate"] = round(rate, 4)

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
