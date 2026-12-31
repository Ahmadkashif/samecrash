"""Compare crashes by their call lists and put the alike ones in one pile."""
import heapq
import math
from collections import Counter

CUT, FADE, SAME, CALLER = 0.5, 0.1, 0.7, 0.2


def rarity(crashes):
    """How telling each call is: a call that every kind of crash goes through says little."""
    lists = {c.calls for c in crashes}
    seen = Counter(f for calls in lists for f in calls)
    return {f: math.log(1 + len(lists) / n) for f, n in seen.items()}


def alike(a, b, rare, fade=FADE, same=SAME, caller=CALLER):
    """0 to 1. Shared calls count by how telling they are and how near the crash they sit."""
    if not a.calls or not b.calls:
        return float(a.kind == b.kind and a.calls == b.calls)
    pa, pb = ({f: i for i, f in enumerate(c.calls)} for c in (a, b))
    w = lambda f, i: rare.get(f, 1.0) * math.exp(-fade * i)
    whole = sum(w(f, min(pa.get(f, 99), pb.get(f, 99))) for f in pa.keys() | pb.keys())
    both = sum(w(f, max(pa[f], pb[f])) for f in pa.keys() & pb.keys())
    s = both / whole
    if a.calls[0] == b.calls[0]:
        s += same * (1 - s)
    elif a.calls[0] in b.calls[1:3] or b.calls[0] in a.calls[1:3] or a.calls[1:2] == b.calls[1:2] != ():
        s += caller * (1 - s)
    return s


def piles(crashes, cut=CUT, fade=FADE, same=SAME, caller=CALLER):
    """A pile number for each crash. The two most alike piles are joined until none are alike enough."""
    kinds = {}
    for n, c in enumerate(crashes):
        kinds.setdefault(c.calls, []).append(n)
    keys = list(kinds)
    first = [crashes[kinds[k][0]] for k in keys]
    rare = rarity(crashes)
    group = {i: [i] for i in range(len(keys))}
    sim = {i: {} for i in group}
    heap = []
    for i in group:
        for j in range(i):
            v = sim[i][j] = sim[j][i] = alike(first[i], first[j], rare, fade, same, caller)
            if v >= cut:
                heap.append((-v, j, i))
    heapq.heapify(heap)
    new = len(keys)
    while heap:
        v, i, j = heapq.heappop(heap)
        if i not in group or j not in group:
            continue
        a, b = group.pop(i), group.pop(j)
        sim[new] = {}
        for k in group:                     # average likeness to the joined pile
            v = sim[new][k] = sim[k][new] = (len(a) * sim[i][k] + len(b) * sim[j][k]) / (len(a) + len(b))
            if v >= cut:
                heapq.heappush(heap, (-v, k, new))
        group[new] = a + b
        new += 1
    out = [0] * len(crashes)
    order = sorted(group.values(), key=lambda g: (-sum(len(kinds[keys[i]]) for i in g), min(g)))
    for n, g in enumerate(order, 1):
        for i in g:
            for c in kinds[keys[i]]:
                out[c] = n
    return out
