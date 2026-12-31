"""How well a set of piles agrees with the real bugs."""
from collections import Counter, defaultdict


def score(bugs, piles):
    """Of the pairs of crashes put together, how many share a bug; of the pairs that share a bug, how many were put together."""
    pairs = lambda n: n * (n - 1) // 2
    by = defaultdict(Counter)
    for b, p in zip(bugs, piles):
        by[p][b] += 1
    good = sum(pairs(n) for c in by.values() for n in c.values())
    put = sum(pairs(sum(c.values())) for c in by.values())
    real = sum(pairs(n) for n in Counter(bugs).values())
    right, found = good / put if put else 1.0, good / real if real else 1.0
    return {"right": right, "found": found, "both": 2 * right * found / (right + found) if right + found else 0.0, "piles": len(by), "bugs": len(set(bugs))}
