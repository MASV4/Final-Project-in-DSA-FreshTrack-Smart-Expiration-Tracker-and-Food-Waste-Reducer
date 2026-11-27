"""Hand-written data structures and algorithms used by FreshTrack (no library helpers).

MinHeap      -> priority queue behind the FEFO "Consume First" list
AVLTree      -> self-balancing name index (sorted inventory, duplicate detection)
LinkedStack  -> LIFO stack behind "Undo last action"
sorting      -> insertion sort, merge sort, heap sort (compared in the Algorithm Lab)
searching    -> linear search, binary search (compared against AVL lookups)
"""
from .avl_tree import AVLTree
from .linked_stack import LinkedStack
from .min_heap import MinHeap

__all__ = ["MinHeap", "AVLTree", "LinkedStack"]
