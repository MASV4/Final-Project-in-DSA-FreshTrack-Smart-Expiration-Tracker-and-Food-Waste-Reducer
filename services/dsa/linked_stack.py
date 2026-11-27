"""LIFO stack built on a singly linked list. push/pop/peek are all O(1)."""


class _Node:
    __slots__ = ("value", "next")

    def __init__(self, value, next_node=None):
        self.value, self.next = value, next_node


class LinkedStack:
    def __init__(self):
        self._top = None
        self._size = 0

    def __len__(self):
        return self._size

    def is_empty(self):
        return self._top is None

    def push(self, value):
        self._top = _Node(value, self._top)
        self._size += 1

    def pop(self):
        if self._top is None:
            raise IndexError("pop from an empty stack")
        node = self._top
        self._top = node.next
        self._size -= 1
        return node.value

    def peek(self):
        if self._top is None:
            raise IndexError("peek from an empty stack")
        return self._top.value

    def __iter__(self):
        """Iterate from top (most recent) to bottom."""
        node = self._top
        while node:
            yield node.value
            node = node.next
