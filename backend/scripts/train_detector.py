"""Trains the error detector and compares it with the fixed rule.

Labels are expert scores from speechocean762 plus planted errors (planted.py).

Fixed before looking at test results:
- A sound is wrong when the five experts' average score is below 1 out of 2.
- The model is chosen by speaker-grouped cross-validation on the training speakers.
"""
import json
import pickle
import statistics as st
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).parents[1]))
from phonetics.align import align, is_error  # noqa: E402
from phonetics.detector import MODEL, features  # noqa: E402
from phonetics.pipeline import THRESHOLD  # noqa: E402

RESULTS = Path(__file__).parents[1] / "results"
CACHE = RESULTS / "per_file"
WRONG_BELOW = 1.0
PLANTED_WEIGHT = 0.3  # chosen by cross-validation: large gain on planted errors, small loss on real ones

MODELS = {
    "logistic": lambda: make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000)),
    "trees": lambda: HistGradientBoostingClassifier(max_iter=250, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=60, l2_regularization=5, random_state=0),
    "network": lambda: make_pipeline(StandardScaler(), MLPClassifier((64,), alpha=3.0, batch_size=512, learning_rate_init=5e-4, max_iter=25, random_state=0)),
}


def load(split):
    X, scores, rule, support, speaker, shown = [], [], [], [], [], []
    for r in pickle.loads((CACHE / f"scored_{split}.pkl").read_bytes()):
        probs = r["probs"].astype(np.float32)
        pairs = align(r["expected"], r["heard"], probs)
        X.append(features(pairs, probs))
        spoken = [p for p in pairs if p.expected is not None]
        rule += [is_error(p, THRESHOLD) for p in spoken]
        support += [p.support for p in spoken]
        shown += [is_error(p, 2) for p in spoken]  # a mismatch the app could explain
        scores += r["scores"]
        speaker += [r["speaker"]] * len(spoken)
    scores = np.array(scores)
    return dict(X=np.concatenate(X), y=scores < WRONG_BELOW, scores=scores, rule=np.array(rule), support=np.array(support), speaker=np.array(speaker), shown=np.array(shown))


def fit(name, X, y, extra, weight):
    model = MODELS[name]()
    if not weight:
        return model.fit(X, y)
    if name != "trees":
        raise ValueError("Planted errors need a model that accepts sample weights directly.")
    return model.fit(np.concatenate([X, extra]), np.concatenate([y, np.ones(len(extra), bool)]),
                     sample_weight=np.concatenate([np.ones(len(y)), np.full(len(extra), weight)]))


def ranking(d, risk):
    return dict(average_precision=round(float(average_precision_score(d["y"], risk)), 3), auc=round(float(roc_auc_score(d["y"], risk)), 3),
                score_correlation=round(float(np.corrcoef(-risk, d["scores"])[0, 1]), 3))


def main():
    from planted import planted  # planted.py imports this module

    warnings.filterwarnings("ignore")
    train, test = load("train"), load("test")
    assert not set(train["speaker"]) & set(test["speaker"])
    report = {"cross_validation": {"rule": ranking(train, 1 - train["support"])}}
    folds = list(GroupKFold(5).split(train["X"], train["y"], train["speaker"]))
    for name, make in MODELS.items():
        risk = np.zeros(len(train["y"]))
        for a, b in folds:
            risk[b] = make().fit(train["X"][a], train["y"][a]).predict_proba(train["X"][b])[:, 1]
        report["cross_validation"][name] = ranking(train, risk)
        print(name, report["cross_validation"][name], flush=True)
    best = max(MODELS, key=lambda n: report["cross_validation"][n]["average_precision"])

    # How much should planted errors count? Shares of real and planted errors caught at 5% false alarms.
    extra = planted("train")
    report["planted_weight"] = {}
    for weight in (0, 0.03, 0.1, 0.3, 1):
        risk, extra_risk = np.zeros(len(train["y"])), np.zeros(len(extra["X"]))
        for a, b in folds:
            mine = np.isin(extra["speaker"], train["speaker"][a])
            m = fit(best, train["X"][a], train["y"][a], extra["X"][mine], weight)
            risk[b], extra_risk[~mine] = m.predict_proba(train["X"][b])[:, 1], m.predict_proba(extra["X"][~mine])[:, 1]
        risk, extra_risk = np.where(train["shown"], risk, 0), np.where(extra["shown"], extra_risk, 0)
        cut = np.quantile(risk[~train["y"]], 0.95)
        report["planted_weight"][weight] = dict(real=round(float((risk[train["y"]] > cut).mean()), 3), planted=round(float((extra_risk > cut).mean()), 3))
        print("planted weight", weight, report["planted_weight"][weight], flush=True)

    model = fit(best, train["X"], train["y"], extra["X"], PLANTED_WEIGHT)
    risk = model.predict_proba(test["X"])[:, 1]

    y = test["y"]
    report |= {"chosen": best, "chosen_planted_weight": PLANTED_WEIGHT, "planted_sounds": len(extra["X"]), "test_sounds": len(y),
               "test_wrong": int(y.sum()), "test_speakers": len(set(test["speaker"])), "test_rule": ranking(test, 1 - test["support"]), "test_detector": ranking(test, risk)}
    speakers = sorted(set(test["speaker"]))
    where = {s: np.flatnonzero(test["speaker"] == s) for s in speakers}
    rng, gains = np.random.default_rng(0), []
    for _ in range(300):
        i = np.concatenate([where[s] for s in rng.choice(speakers, len(speakers))])
        gains.append(average_precision_score(y[i], risk[i]) - average_precision_score(y[i], 1 - test["support"][i]))
    report["test_average_precision_gain_95"] = [round(float(v), 3) for v in np.quantile(gains, [0.025, 0.975])]
    MODEL.write_bytes(pickle.dumps(model))
    (CACHE / "detector_without_planted.pkl").write_bytes(pickle.dumps(fit(best, train["X"], train["y"], extra["X"], 0)))
    (RESULTS / "detector.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
