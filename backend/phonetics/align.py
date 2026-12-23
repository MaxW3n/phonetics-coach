"""Line up expected and heard phonemes, then decide which mismatches are real."""
from dataclasses import dataclass

import numpy as np

from .g2p import Expected
from .phones import INDEX, distance

GAP = 0.6


@dataclass
class Pair:
    expected: Expected | None
    heard: str | None
    start: int
    end: int
    support: float  # highest probability the model gave the expected sound here
    heard_prob: float


def _cost(e: Expected, h: str) -> float:
    return min(distance(a, h) for a in e.accept)


def align(expected: list[Expected], heard: list[tuple], class_probs: np.ndarray) -> list[Pair]:
    n, m = len(expected), len(heard)
    memo = {}
    prev = [j * GAP for j in range(m + 1)]
    B = [bytearray([0]) + bytearray([2]) * m]  # 0 pair, 1 not heard, 2 extra sound
    for i in range(1, n + 1):
        e = expected[i - 1]
        key = (e.phone, frozenset(e.accept))
        costs = memo.get(key)
        if costs is None:
            by_class = {h: _cost(e, h) for h in {x[0] for x in heard}}
            costs = memo[key] = [by_class[x[0]] for x in heard]
        row, back = [i * GAP], bytearray([1]) + bytearray(m)
        left = row[0]
        for j in range(1, m + 1):
            best, k = prev[j - 1] + costs[j - 1], 0
            if prev[j] + GAP < best: best, k = prev[j] + GAP, 1
            if left + GAP < best: best, k = left + GAP, 2
            row.append(best); back[j] = k; left = best
        prev = row; B.append(back)
    steps, i, j = [], n, m
    while i or j:
        k = B[i][j]
        if k == 0: i, j = i - 1, j - 1; steps.append((i, j))
        elif k == 1: i -= 1; steps.append((i, None))
        else: j -= 1; steps.append((None, j))
    steps.reverse()

    T = len(class_probs)
    pairs = []
    for s, (i, j) in enumerate(steps):
        if j is not None:
            a, b, hp = heard[j][1], heard[j][2], heard[j][3]
        else:  # nothing heard: search between the neighbouring sounds
            before = next((heard[y][2] for _, y in reversed(steps[:s]) if y is not None), -1)
            after = next((heard[y][1] for _, y in steps[s + 1:] if y is not None), T)
            a, b, hp = min(before + 1, T - 1), max(before + 1, after - 1), 0.0
        support = 0.0
        if i is not None and T:
            lo, hi = max(0, a - 3), min(T, b + 4)
            columns = [INDEX[c] for c in expected[i].accept]
            support = float(min(1.0, class_probs[lo:hi][:, columns].sum(1).max())) if hi > lo else 0.0
        pairs.append(Pair(expected[i] if i is not None else None, heard[j][0] if j is not None else None, a, b, support, hp))
    return pairs


def raw_error_rate(pairs: list[Pair]) -> float:
    """Plain phoneme error rate: every mismatch counts."""
    n = sum(p.expected is not None for p in pairs)
    bad = sum(p.expected is None or p.heard is None or p.heard not in p.expected.accept for p in pairs)
    return bad / n if n else 0.0


def is_error(p: Pair, threshold: float) -> bool:
    if p.expected is None or p.heard in p.expected.accept:
        return False
    if p.heard is None and p.expected.optional:
        return False
    return p.support < threshold


def flagged_rate(pairs: list[Pair], threshold: float) -> float:
    n = sum(p.expected is not None for p in pairs)
    return sum(is_error(p, threshold) for p in pairs) / n if n else 0.0
