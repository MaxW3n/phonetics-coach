"""Can it name the exact sound that was wrong?

No recording in the corpus has per-sound labels, so this swaps sounds in the
expected text of clear held-out hearing speech. The speaker then "said" a known
different sound. It is easier than real deaf speech: treat it as an upper bound.
"""
import json
import pickle
import random
import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from phonetics import corpus  # noqa: E402
from phonetics.align import align, is_error, raw_error_rate  # noqa: E402
from phonetics.g2p import expected_phones  # noqa: E402
from phonetics.phones import CONSONANTS, VOWELS, distance  # noqa: E402
from phonetics.pipeline import THRESHOLD  # noqa: E402

OUT = Path(__file__).parents[1] / "results"
rng = random.Random(0)
n = {k: {"swapped": 0, "flagged": 0, "named": 0} for k in ("similar sound", "different sound")}
for passage, (title, body) in corpus.TEXTS.items():
    options = [expected_phones(t)[1] for t in (body, title + " " + body)]
    for number in range(6, 11):
        heard, probs = pickle.loads((OUT / "per_file" / f"{passage}_hearing_{number}.pkl").read_bytes())
        expected = min(options, key=lambda e: raw_error_rate(align(e, heard, probs)))
        clean = {id(p.expected) for p in align(expected, heard, probs) if p.expected and p.heard == p.expected.phone}
        spots = [i for i, e in enumerate(expected) if id(e) in clean and len(e.accept) == 1]
        for _ in range(10):
            trial = deepcopy(expected)
            chosen = {}
            for i in rng.sample(spots, 12):
                true = trial[i].phone
                pool = [c for c in (CONSONANTS if true in CONSONANTS else VOWELS) if c != true]
                new = rng.choice(pool)
                chosen[id(trial[i])] = (true, "similar sound" if distance(true, new) <= 0.45 else "different sound")
                trial[i].phone, trial[i].accept = new, {new}
            for p in align(trial, heard, probs):
                if p.expected is not None and id(p.expected) in chosen:
                    true, kind = chosen[id(p.expected)]
                    n[kind]["swapped"] += 1
                    n[kind]["flagged"] += is_error(p, THRESHOLD)
                    n[kind]["named"] += is_error(p, THRESHOLD) and p.heard == true
for v in n.values():
    v["flagged_rate"], v["named_rate"] = round(v["flagged"] / v["swapped"], 3), round(v["named"] / v["swapped"], 3)
(OUT / "diagnosis.json").write_text(json.dumps(n, indent=2) + "\n")
print(json.dumps(n, indent=1))
