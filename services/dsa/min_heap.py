"""Binary min-heap (priority queue) stored in an array.

Parent of i is (i-1)//2; children are 2i+1 and 2i+2.
push O(log n) | pop O(log n) | peek O(1) | heapify O(n) | k smallest O(n + k log n)
"""


class MinHeap:
    def __init__(self, key=None):
        self._key = key or (lambda x: x)
        self._a = []

    def __len__(self):
        return len(self._a)

    def is_empty(self):
        return not self._a

    def peek(self):
        if not self._a:
            raise IndexError("peek from an empty heap")
        return self._a[0]

    def push(self, item):
        self._a.append(item)
        self._sift_up(len(self._a) - 1)

    def pop(self):
        """Remove and return the smallest item."""
        if not self._a:
            raise IndexError("pop from an empty heap")
        a = self._a
        smallest = a[0]
        last = a.pop()
        if a:
            a[0] = last
            self._sift_down(0)
        return smallest

    @classmethod
    def heapify(cls, items, key=None):
        """Build a heap from existing items in O(n) (bottom-up)."""
        h = cls(key)
        h._a = list(items)
        for i in range(len(h._a) // 2 - 1, -1, -1):
            h._sift_down(i)
        return h

    def smallest(self, k):
        """Return the k smallest items in order WITHOUT modifying this heap."""
        work = MinHeap(self._key)
        work._a = list(self._a)
        return [work.pop() for _ in range(min(k, len(work)))]

    def drain(self):
        """Pop everything: returns all items in ascending order (this is heap sort)."""
        return [self.pop() for _ in range(len(self._a))]

    # ---- internals ---------------------------------------------------
    def _sift_up(self, i):
        a, key = self._a, self._key
        item = a[i]
        k = key(item)
        while i > 0:
            parent = (i - 1) // 2
            if key(a[parent]) <= k:
                break
            a[i] = a[parent]
            i = parent
        a[i] = item

    def _sift_down(self, i):
        a, key = self._a, self._key
        n = len(a)
        item = a[i]
        k = key(item)
        while True:
            child = 2 * i + 1
            if child >= n:
                break
            if child + 1 < n and key(a[child + 1]) < key(a[child]):
                child += 1
            if key(a[child]) >= k:
                break
            a[i] = a[child]
            i = child
        a[i] = item
