"""Matplotlib chart rendering (server side, PNG files). No JavaScript involved."""
import os
import threading
from pathlib import Path

from matplotlib.figure import Figure

GREEN, SAGE, RED, YELLOW, ORANGE, CHAR = ("#3a6b3a", "#A5C9A5", "#c8352d", "#F4C95D",
                                          "#F2994A", "#26332A")

CHARTS = ("consumed_vs_discarded", "waste_by_category", "consumption_trend",
          "waste_trend", "money_saved_lost")
TITLES = {
    "consumed_vs_discarded": "Consumed vs discarded food",
    "waste_by_category": "Food waste by category",
    "consumption_trend": "Food consumption trend",
    "waste_trend": "Food waste trend",
    "money_saved_lost": "Estimated money saved vs lost",
}


def _fig():
    fig = Figure(figsize=(5.6, 3.6), dpi=110)
    fig.patch.set_facecolor("white")
    return fig


def _style(ax, title):
    ax.set_title(title, fontsize=12, fontweight="bold", color=CHAR, pad=12)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.tick_params(colors=CHAR, labelsize=9)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)


def _empty(fig, title):
    ax = fig.add_subplot(111)
    ax.set_axis_off()
    ax.set_title(title, fontsize=12, fontweight="bold", color=CHAR)
    ax.text(0.5, 0.5, "No data for this period yet.\nConsume or discard some food to see it here.",
            ha="center", va="center", fontsize=10, color="#6b7a6e", transform=ax.transAxes)


def _pie(fig, s, currency):
    c, d = s["consumed_fraction"], s["discarded_fraction"]
    if c + d <= 0:
        return _empty(fig, TITLES["consumed_vs_discarded"])
    ax = fig.add_subplot(111)
    vals, labels, colors = [], [], []
    if c > 0:
        vals.append(c); labels.append("Consumed"); colors.append(GREEN)
    if d > 0:
        vals.append(d); labels.append("Discarded"); colors.append(RED)
    ax.pie(vals, labels=labels, colors=colors, startangle=90, counterclock=False,
           autopct=lambda p: f"{p:.1f}%", textprops={"color": CHAR, "fontsize": 10},
           wedgeprops={"edgecolor": "white", "linewidth": 2})
    ax.set_title(TITLES["consumed_vs_discarded"], fontsize=12, fontweight="bold", color=CHAR)


def _waste_by_category(fig, s, currency):
    data = sorted(s["discarded_fraction_by_category"].items(), key=lambda kv: kv[1])
    if not data:
        return _empty(fig, TITLES["waste_by_category"])
    ax = fig.add_subplot(111)
    ax.barh([k for k, _ in data], [v for _, v in data], color=RED)
    _style(ax, TITLES["waste_by_category"])
    ax.grid(axis="x", alpha=0.25); ax.grid(axis="y", visible=False)
    ax.set_xlabel("Discarded (item-equivalents)", fontsize=9, color=CHAR)
    if data:
        max_val = max(v for _, v in data)
        if max_val > 0:
            ax.set_xlim(0, max_val * 1.18)
    for i, (_, v) in enumerate(data):
        ax.text(v, i, f" {v:.2f}", va="center", fontsize=8, color=CHAR)
    fig.subplots_adjust(left=0.25)


def _trend(fig, s, which, currency):
    idx, color, title = (2, GREEN, TITLES["consumption_trend"]) if which == "c" else \
        (3, RED, TITLES["waste_trend"])
    buckets = s["buckets"]
    if not buckets or not any(b[idx] for b in buckets):
        return _empty(fig, title)
    ax = fig.add_subplot(111)
    xs = list(range(len(buckets)))
    ys = [b[idx] for b in buckets]
    ax.plot(xs, ys, color=color, marker="o", markersize=4, linewidth=2)
    ax.fill_between(xs, ys, color=color, alpha=0.12)
    _style(ax, f"{title} (per {s['granularity']})")
    step = max(1, len(xs) // 8)
    ax.set_xticks(xs[::step])
    ax.set_xticklabels([b[1] for b in buckets][::step], rotation=30, ha="right")
    ax.set_ylabel("Item-equivalents", fontsize=9, color=CHAR)
    ax.set_ylim(bottom=0)
    fig.subplots_adjust(bottom=0.22)


def _money(fig, s, currency):
    saved, lost, late = s["money_saved"], s["money_lost"], s["consumed_value"] - s["money_saved"]
    if saved + lost + late <= 0:
        return _empty(fig, TITLES["money_saved_lost"])
    ax = fig.add_subplot(111)
    names = ["Saved\n(eaten in time)", "Lost\n(discarded)"]
    vals, cols = [saved, lost], [GREEN, RED]
    ax.bar(names, vals, color=cols, width=0.5)
    _style(ax, TITLES["money_saved_lost"])
    ax.set_ylabel(f"Estimated value ({currency})", fontsize=9, color=CHAR)
    for i, v in enumerate(vals):
        ax.text(i, v, f"{currency}{v:,.2f}", ha="center", va="bottom", fontsize=9, color=CHAR)
    ax.set_ylim(top=max(vals) * 1.15 if max(vals) > 0 else 1)


# Matplotlib's text layout cache is not thread-safe and browsers request every chart at once.
_RENDER_LOCK = threading.Lock()


def render(name: str, summary: dict, user_id: int, folder: str, currency: str = "$") -> Path:
    """Render chart `name` to <folder>/u<user>_<name>.png and return the path."""
    if name not in CHARTS:
        raise KeyError(name)
    with _RENDER_LOCK:
        return _render(name, summary, user_id, folder, currency)


def _render(name, summary, user_id, folder, currency):
    fig = _fig()
    if name == "consumed_vs_discarded":
        _pie(fig, summary, currency)
    elif name == "waste_by_category":
        _waste_by_category(fig, summary, currency)
    elif name == "consumption_trend":
        _trend(fig, summary, "c", currency)
    elif name == "waste_trend":
        _trend(fig, summary, "w", currency)
    else:
        _money(fig, summary, currency)
    os.makedirs(folder, exist_ok=True)
    path = Path(folder) / f"u{user_id}_{name}.png"
    fig.savefig(path, format="png", facecolor="white")
    return path
