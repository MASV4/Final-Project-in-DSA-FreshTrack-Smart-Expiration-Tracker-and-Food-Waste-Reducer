"""AVL-tree name index over a user's inventory."""
from .dsa import AVLTree


def norm(name: str) -> str:
    return (name or "").strip().casefold()


def build_name_index(items) -> AVLTree:
    """Index items by normalised name. Items sharing a name share a tree node."""
    tree = AVLTree()
    for it in items:
        tree.insert(norm(it.food_name), it)
    return tree


def sorted_by_name(items, descending=False):
    """Items in name order via in-order (or reverse in-order) traversal of the AVL tree."""
    tree = build_name_index(items)
    walk = tree.reverse_inorder() if descending else tree.inorder()
    out = []
    for _, group in walk:
        out.extend(sorted(group, key=lambda i: i.id, reverse=descending))
    return out
