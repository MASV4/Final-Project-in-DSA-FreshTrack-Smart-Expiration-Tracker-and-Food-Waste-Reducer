"""Sorting algorithms written from scratch. Each returns a NEW sorted list and takes an
optional key function, exactly like sorted().

insertion_sort  O(n^2) average/worst, O(n) best, stable, in-place idea
merge_sort      O(n log n) always, stable, O(n) extra memory
heap_sort       O(n log n) always, not stable, uses MinHeap
"""
from .min_heap import MinHeap


def insertion_sort(items, key=None):
    key = key or (lambda x: x)
    a = list(items)
    for i in range(1, len(a)):
        item, k = a[i], key(a[i])
        j = i - 1
        while j >= 0 and key(a[j]) > k:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = item
    return a


def merge_sort(items, key=None):
    key = key or (lambda x: x)
    a = list(items)
    if len(a) <= 1:
        return a
    return _merge_sort(a, key)


def _merge_sort(a, key):
    if len(a) <= 1:
        return a
    mid = len(a) // 2
    left, right = _merge_sort(a[:mid], key), _merge_sort(a[mid:], key)
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if key(right[j]) < key(left[i]):      # strict < keeps equal items in order (stable)
            out.append(right[j]); j += 1
        else:
            out.append(left[i]); i += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out


def heap_sort(items, key=None):
    return MinHeap.heapify(items, key).drain()
