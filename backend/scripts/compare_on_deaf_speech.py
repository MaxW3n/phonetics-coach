"""Does the trained detector beat the fixed rule on deaf speech?

The rule gets a 2% false-alarm budget on hearing speakers 1-5. The detector uses
the cutoff the app uses.
"""
import json
import pickle
import random
import statistics as st
import sys
from copy import deepcopy
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[1]))
sys.path.insert(0, str(Path(__file__).parent))
from evaluate import CACHE, OUT, TARGET, spearman  # noqa: E402
from phonetics import corpus  # noqa: E402
from phonetics.align import align, is_error, raw_error_rate  # noqa: E402
from phonetics.detector import CUTOFF, risks  # noqa: E402
from phonetics.g2p import expected_phones  # noqa: E402
from phonetics.phones import CONSONANTS, VOWELS  # noqa: E402

labels = corpus.ratings()


def both(pairs, probs):
    return {"rule": np.array([1 - p.support if is_error(p, 2) else 0 for p in pairs if p.expected is not None]), "detector": risks(pairs, probs)}


rows, planted = [], {"rule": [], "detector": []}
rng = random.Random(0)
for passage, (title, body) in corpus.TEXTS.items():
    options = [expected_phones(t)[1] for t in (body, title + " " + body)]
    for group, number, _ in corpus.recordings(passage):
        heard, probs = pickle.loads((CACHE / f"{passage}_{group}_{number}.pkl").read_bytes())
        expected, pairs = min(((e, align(e, heard, probs)) for e in options), key=lambda x: raw_error_rate(x[1]))
        g = "hearing" if group == "hearing" else labels.get(number, "?")
        rows.append((passage, g, number, group == "deaf" and number in corpus.DISPUTED, both(pairs, probs)))
        if g == "hearing" and number > 5:
            good = {id(p.expected) for p in pairs if p.expected and p.heard == p.expected.phone and len(p.expected.accept) == 1}
            spots = [i for i, e in enumerate(expected) if id(e) in good]
            for _ in range(5):
                trial = deepcopy(expected)
                chosen = set()
                for i in rng.sample(spots, 12):
                    new = rng.choice([c for c in (CONSONANTS if trial[i].phone in CONSONANTS else VOWELS) if c != trial[i].phone])
                    trial[i].phone, trial[i].accept = new, {new}
                    chosen.add(id(trial[i]))
                tp = align(trial, heard, probs)
                mask = [id(p.expected) in chosen for p in tp if p.expected is not None]
                for k, v in both(tp, probs).items():
                    planted[k] += list(v[mask])

report = {}
for k in ("rule", "detector"):
    calibration = np.concatenate([r[4][k] for r in rows if r[1] == "hearing" and r[2] <= 5])
    cut = CUTOFF if k == "detector" else max(float(np.quantile(calibration, 1 - TARGET)), 1e-9)
    rate = {(r[0], r[1], r[2]): float((r[4][k] > cut).mean()) for r in rows if not r[3]}
    out = {"cut": round(cut, 5), "planted_errors_caught": round(float(np.mean(np.array(planted[k]) > cut)), 3)}
    for p in corpus.TEXTS:
        out[p] = {n: round(st.mean(v for (a, b, c), v in rate.items() if a == p and b == g and (g != "hearing" or c > 5)), 3)
                  for g, n in (("hearing", "hearing"), ("H", "high"), ("M", "medium"), ("L", "low"))}
        deaf = [(v, "HML".index(b)) for (a, b, c), v in rate.items() if a == p and b in "HML"]
        out[p]["spearman"] = round(spearman(*zip(*deaf)), 3)
    report[k] = out
(OUT / "detector_deaf.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=1))
