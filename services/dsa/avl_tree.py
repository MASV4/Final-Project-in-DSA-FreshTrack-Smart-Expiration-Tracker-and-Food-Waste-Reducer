"""AVL tree: a self-balancing binary search tree.

Every node keeps |height(left) - height(right)| <= 1 by rotating after insert/delete, so
search / insert / delete are guaranteed O(log n) (a plain BST degrades to O(n) when keys
arrive already sorted). Several values may share one key (e.g. two items named "Milk").
"""


class _Node:
    __slots__ = ("key", "values", "left", "right", "height")

    def __init__(self, key, value):
        self.key, self.values = key, [value]
        self.left = self.right = None
        self.height = 1


def _h(n):
    return n.height if n else 0


def _update(n):
    n.height = 1 + max(_h(n.left), _h(n.right))


def _balance(n):
    return _h(n.left) - _h(n.right)


def _rot_right(y):
    x = y.left
    y.left, x.right = x.right, y
    _update(y)
    _update(x)
    return x


def _rot_left(x):
    y = x.right
    x.right, y.left = y.left, x
    _update(x)
    _update(y)
    return y


def _rebalance(n):
    _update(n)
    b = _balance(n)
    if b > 1:                              # left heavy
        if _balance(n.left) < 0:           # left-right case
            n.left = _rot_left(n.left)
        return _rot_right(n)
    if b < -1:                             # right heavy
        if _balance(n.right) > 0:          # right-left case
            n.right = _rot_right(n.right)
        return _rot_left(n)
    return n


class AVLTree:
    def __init__(self):
        self._root = None
        self._count = 0          # number of stored values

    def __len__(self):
        return self._count

    @property
    def height(self):
        return _h(self._root)

    # ---- insert -----------------------------------------------------
    def insert(self, key, value):
        self._root = self._insert(self._root, key, value)
        self._count += 1

    def _insert(self, node, key, value):
        if node is None:
            return _Node(key, value)
        if key < node.key:
            node.left = self._insert(node.left, key, value)
        elif key > node.key:
            node.right = self._insert(node.right, key, value)
        else:
            node.values.append(value)
            return node
        return _rebalance(node)

    # ---- search -----------------------------------------------------
    def search(self, key):
        """Return the list of values stored under `key` (empty list if none). O(log n)."""
        node = self._root
        while node:
            if key < node.key:
                node = node.left
            elif key > node.key:
                node = node.right
            else:
                return list(node.values)
        return []

    def __contains__(self, key):
        return bool(self.search(key))

    def prefix_search(self, prefix):
        """All (key, values) whose string key starts with `prefix`, in sorted order."""
        out = []
        self._prefix(self._root, prefix, out)
        return out

    def _prefix(self, node, prefix, out):
        if node is None:
            return
        if node.key >= prefix:                 # left subtree may still hold matches
            self._prefix(node.left, prefix, out)
        if node.key.startswith(prefix):
            out.append((node.key, list(node.values)))
        if node.key < prefix or node.key.startswith(prefix):
            self._prefix(node.right, prefix, out)

    # ---- delete -----------------------------------------------------
    def remove(self, key, value=None):
        """Remove one value (or the whole key if value is None). Returns True if removed."""
        removed = [False]
        self._root = self._remove(self._root, key, value, removed)
        return removed[0]

    def _remove(self, node, key, value, removed):
        if node is None:
            return None
        if key < node.key:
            node.left = self._remove(node.left, key, value, removed)
        elif key > node.key:
            node.right = self._remove(node.right, key, value, removed)
        else:
            if value is not None:
                if value not in node.values:
                    return node
                node.values.remove(value)
                removed[0] = True
                self._count -= 1
                if node.values:
                    return node
            else:
                removed[0] = True
                self._count -= len(node.values)
            # node must go: 0 or 1 child -> splice; 2 children -> copy in-order successor
            if node.left is None:
                return node.right
            if node.right is None:
                return node.left
            succ = node.right
            while succ.left:
                succ = succ.left
            node.key, node.values = succ.key, succ.values
            node.right = self._drop_min(node.right)
        return _rebalance(node)

    def _drop_min(self, node):
        if node.left is None:
            return node.right
        node.left = self._drop_min(node.left)
        return _rebalance(node)

    # ---- traversal --------------------------------------------------
    def inorder(self):
        """Yield (key, values) in ascending key order (iterative: no recursion limit)."""
        stack, node = [], self._root
        while stack or node:
            while node:
                stack.append(node)
                node = node.left
            node = stack.pop()
            yield node.key, list(node.values)
            node = node.right

    def reverse_inorder(self):
        stack, node = [], self._root
        while stack or node:
            while node:
                stack.append(node)
                node = node.right
            node = stack.pop()
            yield node.key, list(node.values)
            node = node.left

    def min_key(self):
        node = self._root
        if node is None:
            raise ValueError("empty tree")
        while node.left:
            node = node.left
        return node.key
