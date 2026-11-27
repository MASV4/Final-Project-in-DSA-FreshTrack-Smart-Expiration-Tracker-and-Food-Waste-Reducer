"""Performance comparison of the project's algorithms on equivalent inputs.

Problem 1 - ORDER inventory by FEFO key (expiration date, name):
    insertion sort  vs  merge sort  vs  heap sort   (Python's built-in sorted() = reference)
Problem 2 - SELECT the 5 most urgent items:
    full merge sort then slice   vs   heapify + 5 pops
Problem 3 - FIND all items with a given name:
    linear search  vs  binary search (sorted list)  vs  AVL tree lookup
All algorithms receive copies of the SAME dataset; outputs are checked to be identical.
"""
import random
import time
from datetime import date, timedelta

from .dsa import AVLTree, MinHeap
from .dsa.searching import binary_search, linear_search
from .dsa.sorting import heap_sort, insertion_sort, merge_sort

DEFAULT_SIZES = (100, 1000, 10000)
NAMES = ["milk", "eggs", "rice", "apple", "bread", "tuna", "beef", "lettuce", "yogurt", "tomato",
         "cheese", "banana", "chicken", "salmon", "spinach", "juice", "pasta", "butter", "carrot", "onion"]


def make_dataset(n: int, seed: int = 42):
    """n fake inventory records: (expiration_date, name, id). Same seed => same data."""
    rng = random.Random(seed)
    base = date(2026, 11, 12)
    return [(base + timedelta(days=rng.randint(-5, 400)), f"{rng.choice(NAMES)}{rng.randint(0, n // 4)}", i)
            for i in range(n)]


def _time(fn, repeats=3):
    best = float("inf")
    for _ in range(repeats):
        t0 = time.perf_counter()
        result = fn()
        best = min(best, time.perf_counter() - t0)
    return best * 1000, result            # milliseconds


def run(sizes=DEFAULT_SIZES, lookups=200):
    rows = {"sort": [], "topk": [], "search": []}
    for n in sizes:
        data = make_dataset(n)
        reps = 1 if n >= 5000 else 3      # insertion sort at 10,000 is slow; one run is enough
        expected = sorted(data)
        sort_row = {"n": n}
        for name, fn in (("insertion", insertion_sort), ("merge", merge_sort),
                         ("heap", heap_sort), ("builtin", sorted)):
            ms, out = _time(lambda fn=fn: fn(list(data)), reps)
            assert out == expected, f"{name} sort gave a wrong result for n={n}"
            sort_row[name] = ms
        rows["sort"].append(sort_row)

        ms_sort, top_a = _time(lambda: merge_sort(list(data))[:5])
        ms_heap, top_b = _time(lambda: MinHeap.heapify(list(data)).smallest(5))
        assert top_a == top_b == expected[:5]
        rows["topk"].append({"n": n, "sort_then_slice": ms_sort, "heap": ms_heap})

        rng = random.Random(7)
        targets = [rng.choice(data)[1] for _ in range(lookups)]
        ordered = sorted(data, key=lambda r: r[1])                 # binary search needs sorted-by-name
        t0 = time.perf_counter()
        tree = AVLTree()
        for r in data:
            tree.insert(r[1], r)
        build_ms = (time.perf_counter() - t0) * 1000
        key = lambda r: r[1]
        ms_lin, a = _time(lambda: [len(linear_search(data, t, key)) for t in targets])
        ms_bin, b = _time(lambda: [binary_search(ordered, t, key) >= 0 for t in targets])
        ms_avl, c = _time(lambda: [len(tree.search(t)) for t in targets])
        assert [x > 0 for x in a] == b == [x > 0 for x in c] and a == c
        rows["search"].append({"n": n, "linear": ms_lin / lookups, "binary": ms_bin / lookups,
                               "avl": ms_avl / lookups, "avl_build": build_ms,
                               "avl_height": tree.height})
    return {"sizes": list(sizes), "lookups": lookups, **rows}


def verdict(res):
    big = res["sort"][-1]
    fastest = min(("insertion", "merge", "heap"), key=lambda k: big[k])
    s = res["search"][-1]
    return {
        "n": big["n"], "fastest_sort": fastest,
        "insertion_vs_heap": big["insertion"] / big["heap"] if big["heap"] else 0,
        "insertion_vs_merge": big["insertion"] / big["merge"] if big["merge"] else 0,
        "linear_vs_avl": s["linear"] / s["avl"] if s["avl"] else 0,
    }
