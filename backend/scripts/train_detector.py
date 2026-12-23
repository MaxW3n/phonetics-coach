"""Trains the error detector on speechocean762 and compares it with the fixed rule.

Fixed before looking at test results:
- A sound is wrong when the five experts' average score is below 1 out of 2.
- The model is chosen by speaker-grouped cross-validation on the training speakers.
- On the test speakers both methods are compared at the same false-alarm rate.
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


def at_false_alarms(y, risk, rate, shown=True):
    """Share of wrong sounds caught when `rate` of the correct sounds are flagged."""
    risk = np.where(shown, risk, -1.0)
    flagged = risk > max(np.quantile(risk[~y], 1 - rate), 0)
    return dict(caught=round(float(flagged[y].mean()), 3), precision=round(float(y[flagged].mean()), 3), false_alarms=round(float(flagged[~y].mean()), 4))


def ranking(d, risk):
    return dict(average_precision=round(float(average_precision_score(d["y"], risk)), 3), auc=round(float(roc_auc_score(d["y"], risk)), 3),
                score_correlation=round(float(np.corrcoef(-risk, d["scores"])[0, 1]), 3))


def main():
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
    model = MODELS[best]().fit(train["X"], train["y"])
    risk = model.predict_proba(test["X"])[:, 1]

    y, rule = test["y"], test["rule"]
    rate = float(rule[~y].mean())
    report |= {"chosen": best, "test_sounds": len(y), "test_wrong": int(y.sum()), "test_speakers": len(set(test["speaker"])),
               "test_rule": ranking(test, 1 - test["support"]) | dict(caught=round(float(rule[y].mean()), 3), precision=round(float(y[rule].mean()), 3), false_alarms=round(rate, 4)),
               "test_detector": ranking(test, risk) | at_false_alarms(y, risk, rate),
               "test_detector_explainable_only": at_false_alarms(y, risk, rate, test["shown"])}
    speakers = sorted(set(test["speaker"]))
    where = {s: np.flatnonzero(test["speaker"] == s) for s in speakers}
    rng, gains = np.random.default_rng(0), []
    for _ in range(300):
        i = np.concatenate([where[s] for s in rng.choice(speakers, len(speakers))])
        gains.append(average_precision_score(y[i], risk[i]) - average_precision_score(y[i], 1 - test["support"][i]))
    report["test_average_precision_gain_95"] = [round(float(v), 3) for v in np.quantile(gains, [0.025, 0.975])]
    grid = np.linspace(0, 1, 1001)
    shown = train["shown"]
    MODEL.write_bytes(pickle.dumps({"model": model, "rule_ranks": np.quantile(1 - train["support"][shown], grid),
                                    "tree_ranks": np.quantile(model.predict_proba(train["X"][shown])[:, 1], grid)}))
    (RESULTS / "detector.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
