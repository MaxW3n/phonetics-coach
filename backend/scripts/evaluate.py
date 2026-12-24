"""Does the error score track how intelligible speakers are?

The threshold is set on hearing speakers 1-5 only, then tested on hearing
speakers 6-10 and all deaf speakers, so the hearing false-alarm rate is honest.
"""
import json
import pickle
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from phonetics import corpus  # noqa: E402
from phonetics.align import align, flagged_rate, raw_error_rate  # noqa: E402
from phonetics.g2p import expected_phones  # noqa: E402

OUT = Path(__file__).parents[1] / "results"
CACHE = OUT / "per_file"
TARGET = 0.02  # accepted false-alarm rate on the hearing calibration speakers


def spearman(x, y):
    def rank(v):
        s = sorted(v)
        return [s.index(a) + (s.count(a) - 1) / 2 for a in v]
    return st.correlation(rank(x), rank(y))


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    recognizer, rows = None, []
    labels = corpus.ratings()
    for passage, (title, body) in corpus.TEXTS.items():
        options = [expected_phones(t)[1] for t in (body, title + " " + body)]
        for group, number, path in corpus.recordings(passage):
            cached = CACHE / f"{passage}_{group}_{number}.pkl"
            if cached.exists():
                heard, probs = pickle.loads(cached.read_bytes())
            else:
                from phonetics.recognizer import Recognizer, load_audio
                recognizer = recognizer or Recognizer()
                heard, probs = recognizer.recognize(load_audio(path))
                cached.write_bytes(pickle.dumps((heard, probs)))
            pairs = min((align(e, heard, probs) for e in options), key=raw_error_rate)
            rows.append(dict(passage=passage, speaker=number, disputed=group == "deaf" and number in corpus.DISPUTED,
                             group="hearing" if group == "hearing" else labels.get(number, "?"), pairs=pairs))

    calibration = [r for r in rows if r["group"] == "hearing" and r["speaker"] <= 5]
    grid = [10 ** (e / 10) for e in range(-50, 0)]
    threshold = max([t for t in grid if st.mean(flagged_rate(r["pairs"], t) for r in calibration) <= TARGET], default=grid[0])
    for r in rows:
        r["raw"], r["flagged"] = raw_error_rate(r["pairs"]), flagged_rate(r["pairs"], threshold)

    test = [r for r in rows if r not in calibration]
    summary = {"threshold": threshold, "target_false_alarm": TARGET, "groups": {}, "spearman": {}}
    for p in corpus.TEXTS:
        for g, name in (("hearing", "hearing (held out)"), ("H", "deaf, high"), ("M", "deaf, medium"), ("L", "deaf, low")):
            sel = [r for r in test if r["passage"] == p and r["group"] == g and not r["disputed"]]
            if sel:
                summary["groups"][f"{p} | {name}"] = {k: v for k, v in dict(
                    n=len(sel), raw=round(st.mean(r["raw"] for r in sel), 3), flagged=round(st.mean(r["flagged"] for r in sel), 3),
                    flagged_min=round(min(r["flagged"] for r in sel), 3), flagged_max=round(max(r["flagged"] for r in sel), 3)).items()}
        deaf = [r for r in test if r["passage"] == p and r["group"] in "HML" and not r["disputed"]]
        order = {"H": 0, "M": 1, "L": 2}
        summary["spearman"][p] = {k: round(spearman([r[k] for r in deaf], [order[r["group"]] for r in deaf]), 3) for k in ("raw", "flagged")}
        summary["spearman"][p]["n"] = len(deaf)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    if "-v" in sys.argv:
        for r in sorted(rows, key=lambda r: (r["passage"], r["group"], r["flagged"])):
            print(r["passage"], r["group"], r["speaker"], "disputed" if r["disputed"] else "", round(r["raw"], 3), round(r["flagged"], 3))


if __name__ == "__main__":
    main()
