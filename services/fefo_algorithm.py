"""FEFO - First Expired, First Out prioritisation.

Workflow (implemented in :func:`build_fefo`):
 1. take the user's inventory records,
 2. drop completed records and records with no quantity left,
 3. compute remaining days from the expiration date (``classify``),
 4. attach a priority (Expired / Critical / High / Medium / Low),
 5. sort by expiration date ascending, then food name alphabetically,
 6. split already-expired items into their own list (they need inspection, not eating).
"""
from dataclasses import dataclass, field

from .dsa import MinHeap
from .expiration_monitor import Status, classify, today


@dataclass
class FefoEntry:
    item: object
    status: Status

    @property
    def sort_key(self):
        return (self.item.expiration_date, self.item.food_name.casefold(), self.item.id or 0)


@dataclass
class FefoResult:
    expired: list = field(default_factory=list)   # already expired, oldest first
    active: list = field(default_factory=list)    # not expired, FEFO order

    @property
    def all(self):
        return self.expired + self.active

    def top(self, n: int = 5):
        return self.active[:n]


def build_fefo(items, ref=None) -> FefoResult:
    ref = ref or today()
    entries = []                       # (1-3) filter + classify
    for it in items:
        if getattr(it, "is_completed", False) or (it.quantity or 0) <= 0:
            continue
        entries.append(FefoEntry(it, classify(it.expiration_date, ref)))
    # Priority queue: the item with the smallest (expiration date, name) is always on top.
    # Draining the heap yields FEFO order (heap sort, O(n log n)).
    expired_heap = MinHeap(key=lambda e: e.sort_key)
    active_heap = MinHeap(key=lambda e: e.sort_key)
    for e in entries:
        (expired_heap if e.status.is_expired else active_heap).push(e)
    return FefoResult(expired=expired_heap.drain(), active=active_heap.drain())


def top_k(items, k=5, ref=None):
    """The k most urgent non-expired entries using heapify + k pops: O(n + k log n),
    cheaper than sorting everything when k is small."""
    ref = ref or today()
    entries = [FefoEntry(it, classify(it.expiration_date, ref)) for it in items
               if not getattr(it, "is_completed", False) and (it.quantity or 0) > 0]
    heap = MinHeap.heapify([e for e in entries if not e.status.is_expired],
                           key=lambda e: e.sort_key)
    return heap.smallest(k)


def fefo_for_user(user_id: int, ref=None) -> FefoResult:
    from models import FoodItem
    items = FoodItem.query.filter_by(user_id=user_id, is_completed=False).all()
    return build_fefo(items, ref)
