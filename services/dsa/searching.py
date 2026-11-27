"""Searching algorithms written from scratch.

linear_search   O(n)      works on any list
binary_search   O(log n)  needs a list already sorted by the same key
"""


def linear_search(items, target, key=None):
    """Return indexes of every item whose key equals target."""
    key = key or (lambda x: x)
    return [i for i, it in enumerate(items) if key(it) == target]


def binary_search(sorted_items, target, key=None):
    """Return the index of the FIRST item whose key equals target, or -1."""
    key = key or (lambda x: x)
    lo, hi = 0, len(sorted_items)
    while lo < hi:                         # lower-bound search
        mid = (lo + hi) // 2
        if key(sorted_items[mid]) < target:
            lo = mid + 1
        else:
            hi = mid
    if lo < len(sorted_items) and key(sorted_items[lo]) == target:
        return lo
    return -1
