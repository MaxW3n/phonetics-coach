"""Picks 400 sounds from deaf speakers for two people to judge.

Only recordings the app would call reliable are used, because the app should hide
its tips for the rest. 250 sounds were flagged as errors and 150 were not. The
page never says which, so judges are not steered.
"""
import json
import pickle
import random
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from phonetics import corpus  # noqa: E402
from phonetics.align import align, raw_error_rate  # noqa: E402
from phonetics.detector import CUTOFF, risks  # noqa: E402
from phonetics.g2p import expected_phones  # noqa: E402
from phonetics.pipeline import UNRELIABLE  # noqa: E402
from phonetics.recognizer import HOP, RATE, load_audio  # noqa: E402
from phonetics.tips import EXAMPLE  # noqa: E402

OUT = corpus.ROOT.parent / "labelling"  # inside data/, which git ignores
FLAGGED, CLEAR, SHARED = 250, 150, 100


def spread(rng, groups, total):
    """Takes `total` items as evenly as possible from the groups."""
    groups = [rng.sample(g, len(g)) for g in groups if g]
    rng.shuffle(groups)
    picked = []
    while len(picked) < total and any(groups):
        for g in groups:
            if g and len(picked) < total:
                picked.append(g.pop())
    return picked


def main():
    if (OUT / "items.json").exists():
        sys.exit(f"{OUT / 'items.json'} already exists. Delete it only if nobody has started judging.")
    rng = random.Random(0)
    flagged, clear, audio = [], [], {}
    for passage, (title, body) in corpus.TEXTS.items():
        options = [expected_phones(t) for t in (body, title + " " + body)]
        for group, number, path in corpus.recordings(passage):
            if group != "deaf":
                continue
            heard, probs = pickle.loads((ROOT / "results" / "per_file" / f"{passage}_deaf_{number}.pkl").read_bytes())
            words, pairs = min(((w, align(e, heard, probs)) for w, e in options), key=lambda x: raw_error_rate(x[1]))
            risk = risks(pairs, probs)
            if (risk > CUTOFF).mean() > UNRELIABLE:
                continue
            spoken = [p for p in pairs if p.expected is not None]
            audio[passage, number] = path
            here = {True: [], False: []}
            for p, r in zip(spoken, risk):
                near = [q for q in spoken if q.expected.word_index == p.expected.word_index]
                i = p.expected.word_index
                here[bool(r > CUTOFF)].append(dict(
                    speaker=number, passage=passage, word=p.expected.word, before=" ".join(words[max(0, i - 3):i]), after=" ".join(words[i + 1:i + 4]),
                    phone=p.expected.phone, example=EXAMPLE[p.expected.phone], position=[q is p for q in near].index(True) + 1, sounds=len(near),
                    start=min(q.start for q in near) * HOP / RATE, end=(max(q.end for q in near) + 1) * HOP / RATE,
                    hidden=dict(flagged=bool(r > CUTOFF), risk=float(r), support=float(p.support), heard=p.heard)))
            flagged.append(here[True])
            clear.append(here[False])
    a, b = spread(rng, flagged, FLAGGED), spread(rng, clear, CLEAR)
    shared = a[:round(SHARED * FLAGGED / 400)] + b[:SHARED - round(SHARED * FLAGGED / 400)]
    ids = {id(x) for x in shared}
    rest = [x for x in a + b if id(x) not in ids]
    rng.shuffle(shared); rng.shuffle(rest)
    items = [dict(x, who=["max", "spencer"]) for x in shared] + [dict(x, who=[["max", "spencer"][k % 2]]) for k, x in enumerate(rest)]
    (OUT / "clips").mkdir(parents=True, exist_ok=True)
    loaded = {}
    for k, x in enumerate(items):
        x["id"] = k
        key = x["passage"], x["speaker"]
        if key not in loaded:
            loaded[key] = load_audio(audio[key])
        for name, margin in (("word", 0.25), ("phrase", 1.2)):
            lo, hi = int(max(0, x["start"] - margin) * RATE), int((x["end"] + margin) * RATE)
            clip = loaded[key][lo:hi]
            sf.write(OUT / "clips" / f"{k}_{name}.wav", clip / max(np.abs(clip).max(), 1e-4) * 0.8, RATE)
    (OUT / "items.json").write_text(json.dumps(items, ensure_ascii=False))
    print(len(items), "sounds,", sum(x["hidden"]["flagged"] for x in items), "flagged, from", len({x["speaker"] for x in items}), "speakers and", len(audio), "recordings")
    lengths = [x["end"] - x["start"] for x in items]
    print("word length in seconds: median", round(float(np.median(lengths)), 2), "longest", round(max(lengths), 2))


if __name__ == "__main__":
    main()
