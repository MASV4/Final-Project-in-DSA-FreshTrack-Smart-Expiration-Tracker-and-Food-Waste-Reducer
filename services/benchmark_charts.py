"""Matplotlib graphs for benchmark results."""
import threading
from pathlib import Path

from matplotlib.figure import Figure

COL = {"insertion": "#c8352d", "merge": "#3a6b3a", "heap": "#F2994A", "builtin": "#6b7a6e",
       "linear": "#c8352d", "binary": "#3a6b3a", "avl": "#F2994A",
       "sort_then_slice": "#c8352d"}
CHARTS = ("sorting", "topk", "search")


def _ax(title, ylabel):
    fig = Figure(figsize=(5.6, 3.6), dpi=110)
    ax = fig.add_subplot(111)
    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_xlabel("Number of inventory items (n)")
    ax.set_ylabel(ylabel)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.grid(alpha=.3, which="both")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    return fig, ax


def _lines(ax, rows, series, labels):
    ns = [r["n"] for r in rows]
    for k in series:
        ax.plot(ns, [max(r[k], 1e-6) for r in rows], marker="o", color=COL.get(k, "#3a6b3a"),
                label=labels.get(k, k), linewidth=2)
    ax.set_xticks(ns)
    ax.set_xticklabels([f"{n:,}" for n in ns])
    ax.legend(frameon=False, fontsize=9)


_LOCK = threading.Lock()   # matplotlib text layout is not thread-safe


def render(name, res, path):
    with _LOCK:
        _render(name, res, path)


def _render(name, res, path):
    if name == "sorting":
        fig, ax = _ax("Ordering the inventory (FEFO key)", "Time (ms, log scale)")
        _lines(ax, res["sort"], ["insertion", "merge", "heap", "builtin"],
               {"insertion": "Insertion sort O(n²)", "merge": "Merge sort O(n log n)",
                "heap": "Heap sort O(n log n)", "builtin": "Python sorted() (reference)"})
    elif name == "topk":
        fig, ax = _ax("Finding the 5 most urgent items", "Time (ms, log scale)")
        _lines(ax, res["topk"], ["sort_then_slice", "heap"],
               {"sort_then_slice": "Merge sort, then take 5", "heap": "Heapify + 5 pops"})
    else:
        fig, ax = _ax("Finding an item by name (per lookup)", "Time per lookup (ms, log scale)")
        _lines(ax, res["search"], ["linear", "binary", "avl"],
               {"linear": "Linear search O(n)", "binary": "Binary search O(log n)",
                "avl": "AVL tree lookup O(log n)"})
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, format="png", facecolor="white")
