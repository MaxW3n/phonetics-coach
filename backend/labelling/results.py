"""What the judges' answers say about the app. Run it at any point."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from phonetics.corpus import ROOT  # noqa: E402

DATA = ROOT.parent / "labelling"
items = json.loads((DATA / "items.json").read_text())
answers = {w: json.loads(p.read_text()) if (p := DATA / f"answers_{w}.json").exists() else {} for w in ("max", "spencer")}


def share(rows):
    """Share judged wrong, with a 95% range that resamples whole speakers."""
    if not rows:
        return "no answers yet"
    speakers = sorted({s for s, _ in rows})
    by = {s: [w for t, w in rows if t == s] for s in speakers}
    rng, draws = random.Random(0), []
    for _ in range(2000):
        x = [w for s in rng.choices(speakers, k=len(speakers)) for w in by[s]]
        draws.append(sum(x) / len(x))
    draws.sort()
    return f"{sum(w for _, w in rows) / len(rows):.0%} (95% range {draws[50]:.0%} to {draws[1949]:.0%}, {len(rows)} sounds, {len(speakers)} speakers)"


both = [(answers["max"][k], answers["spencer"][k]) for x in items if len(x["who"]) == 2 and (k := str(x["id"])) in answers["max"] and k in answers["spencer"]]
sure = [(a, b) for a, b in both if {a, b} <= {"right", "wrong"}]
print(f"Judged: Max {len(answers['max'])}, Spencer {len(answers['spencer'])}. Unsure: {sum(v == 'unsure' for a in answers.values() for v in a.values())}")
skipped = [x for x in items if any(a.get(str(x["id"])) == "skipped" for a in answers.values())]
print(f"Word skipped: {len(skipped)} sounds, {sum(x['hidden']['flagged'] for x in skipped)} of them flagged. Left out below, because skipping a word is not a pronunciation error.")
if sure:
    agree = sum(a == b for a, b in sure) / len(sure)
    p, q = (sum(x[i] == "wrong" for x in sure) / len(sure) for i in (0, 1))
    chance = p * q + (1 - p) * (1 - q)
    print(f"Agreement on shared sounds: {agree:.0%} of {len(sure)}; kappa {(agree - chance) / (1 - chance):.2f} (0 is chance, 1 is perfect)" if chance < 1 else f"Agreement: {agree:.0%} of {len(sure)}")
rows = {True: [], False: []}
for x in items:
    votes = [a[str(x["id"])] for a in answers.values() if a.get(str(x["id"])) in ("right", "wrong")]
    if votes and len(set(votes)) == 1:  # shared sounds count once, and only when the judges agree
        rows[x["hidden"]["flagged"]].append((x["speaker"], votes[0] == "wrong"))
print("Flagged sounds that really were wrong:", share(rows[True]))
print("Unflagged sounds that were actually wrong:", share(rows[False]))
