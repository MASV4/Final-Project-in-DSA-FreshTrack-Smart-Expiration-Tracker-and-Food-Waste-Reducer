"""Rule-based grocery recommendations computed from the user's real data only."""
from collections import defaultdict

from models import FoodItem

from . import analytics_service
from .expiration_monitor import today
from .fefo_algorithm import build_fefo
from .constants import CATEGORIES
from .inventory_index import build_name_index

MIN_WASTE_RATIO = 0.25      # >=25% of a category's handled food was discarded
OVERBUY_RATIO = 0.40        # >=40% of finished items in a category ended up unused
OVERBUY_MIN_ITEMS = 3

REASON_TIPS = {
    "Expired": "Check the Consume First list before every shop and buy smaller quantities.",
    "Spoiled": "Check your storage: refrigerate or freeze perishable food sooner.",
    "Excess Food": "Plan meals before shopping so you only buy what you will cook.",
    "Damaged": "Inspect packaging and produce at the store before buying.",
}


def _q(v):
    return f"{v:g}"


def build(user_id: int, ref=None) -> dict:
    ref = ref or today()
    all_items = FoodItem.query.filter_by(user_id=user_id).all()
    active = [i for i in all_items if i.is_active]
    fefo = build_fefo(active, ref)
    out = {"duplicates": [], "prioritize": [], "wasted": [], "overbuying": [],
           "suggestions": []}

    # A. avoid duplicate purchases ------------------------------------------
    # In-order traversal of the AVL name index: each node already groups same-name items.
    for _, its in build_name_index(active).inorder():
        name = its[0].food_name
        total = ", ".join(f"{_q(i.quantity)} {i.unit.lower()}" for i in its)
        if len(its) > 1:
            msg = (f"You have {len(its)} separate entries of {name} ({total}). "
                   "Check your existing stock before buying more.")
        else:
            msg = (f"You already have {name} in your inventory ({total}). "
                   "Consider using it before buying more.")
        out["duplicates"].append({"level": "info", "text": msg})

    # B. prioritise existing food --------------------------------------------
    for e in fefo.expired:
        out["prioritize"].append({"level": "danger", "text":
            f"Your {e.item.food_name} expired ({e.status.days_text.lower()}). "
            "Inspect it, discard it if unsafe, and record it so your analytics stay accurate."})
    for e in fefo.active:
        s = e.status
        if s.key == "critical":
            when = "today" if s.days_left == 0 else f"in {s.days_left} day{'s' if s.days_left != 1 else ''}"
            out["prioritize"].append({"level": "danger", "text":
                f"Your {e.item.food_name} expires {when}. Use it first!"})
        elif s.key == "soon":
            out["prioritize"].append({"level": "warn", "text":
                f"Your {e.item.food_name} is expiring soon ({s.days_left} days). "
                "Prioritize consuming it."})
        elif s.key == "upcoming":
            out["prioritize"].append({"level": "tip", "text":
                f"{e.item.food_name} expires in {s.days_left} days. Keep it in this week's meal plan."})

    # C. frequently wasted categories ----------------------------------------
    s = analytics_service.summary(user_id, *analytics_service.resolve_period(
        "all", user_id=user_id, ref=ref)[:2])
    discard_events = dict(s["discarded_by_category"])
    for cat, d_frac in sorted(s["discarded_fraction_by_category"].items(),
                              key=lambda kv: -kv[1]):
        c_frac = s["consumed_fraction_by_category"].get(cat, 0.0)
        ratio = d_frac / (c_frac + d_frac) if (c_frac + d_frac) else 0
        n = discard_events.get(cat, 0)
        if ratio >= MIN_WASTE_RATIO:
            word = "frequently discard" if n >= 2 else "discarded"
            out["wasted"].append({"level": "warn", "category": cat, "text":
                f"You {word} {cat.lower()} ({n} time{'s' if n != 1 else ''}, "
                f"{ratio * 100:.0f}% of the {cat.lower()} you handled). "
                f"Consider purchasing smaller quantities of {cat.lower()}."})

    # D. purchase insights (bought more than used) ----------------------------
    finished = defaultdict(lambda: {"n": 0, "unused": 0.0})
    for it in all_items:
        ended = it.is_completed or it.expiration_date < ref
        if not ended or not it.initial_quantity:
            continue
        # unused share = discarded (from history) + still sitting there expired
        discarded = sum(a.item_fraction for a in it.activities if a.activity_type == "discarded")
        leftover = (it.quantity / it.initial_quantity) if it.expiration_date < ref else 0.0
        finished[it.category]["n"] += 1
        finished[it.category]["unused"] += min(1.0, discarded + leftover)
    for cat in CATEGORIES:
        f = finished.get(cat)
        if f and f["n"] >= OVERBUY_MIN_ITEMS and f["unused"] / f["n"] >= OVERBUY_RATIO:
            out["overbuying"].append({"level": "warn", "text":
                f"You bought {f['n']} {cat.lower()} items that have run their course, but about "
                f"{f['unused'] / f['n'] * 100:.0f}% of that food went unused. "
                f"You purchase more {cat.lower()} than you consume."})

    # E. consumption suggestions ----------------------------------------------
    if s["has_data"]:
        if s["consumed_by_category"]:
            cat, n = s["consumed_by_category"][0]
            out["suggestions"].append({"level": "tip", "text":
                f"{cat} is the category you use up most ({n} consumption "
                f"record{'s' if n != 1 else ''}). Restocking it is a low-risk purchase."})
        if s["discard_reasons"]:
            reason, n = s["discard_reasons"][0]
            tip = REASON_TIPS.get(reason, "Review what you discard and adjust what you buy.")
            out["suggestions"].append({"level": "warn", "text":
                f"Your most common disposal reason is “{reason}” ({n} time{'s' if n != 1 else ''}). {tip}"})
        elif s["consumed_events"]:
            out["suggestions"].append({"level": "tip", "text":
                "You have not discarded any food. Keep prioritising the Consume First list!"})
        if s["consumed_events"] + s["discarded_events"] and s["waste_pct"] < 10 and s["consumed_events"]:
            out["suggestions"].append({"level": "tip", "text":
                f"Your food waste is only {s['waste_pct']:.1f}%. Great work!"})
        elif s["waste_pct"] >= 25:
            out["suggestions"].append({"level": "warn", "text":
                f"Your food waste is {s['waste_pct']:.1f}%. Aim to plan meals around items "
                "that expire first."})
    return out
