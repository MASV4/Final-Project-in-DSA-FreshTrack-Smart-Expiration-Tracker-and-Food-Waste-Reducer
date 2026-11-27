"""Food-waste analytics computed from the activity history table.

Definitions (also shown to the user on the Analytics page)
---------------------------------------------------------
* Every consume/discard action is ONE row in ``food_activity_history`` and reduces the
  inventory quantity once, so a unit of food can never be counted twice.
* ``item_fraction`` = quantity handled / quantity originally purchased (1.0 = one whole
  purchased item). It lets kilograms, litres and pieces be compared fairly.
* Food waste % = discarded item-fraction / (consumed + discarded item-fraction) x 100.
* Money value of an activity = (estimated price / purchased quantity) x quantity.
* Money saved = value of food consumed ON OR BEFORE its expiration date.
* Money lost = value of food discarded.
Expired-but-never-discarded stock is NOT counted as waste until the user records it.
"""
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta

from models import FoodActivity

from .constants import CONSUMPTION_TYPES
from .expiration_monitor import today

PERIODS = {"week": "Last 7 days", "month": "Last 30 days", "year": "Last 12 months",
           "custom": "Custom range", "all": "All time"}


def resolve_period(period: str, start_str=None, end_str=None, user_id=None, ref=None):
    """Return (start, end, label, error) for a period keyword."""
    ref = ref or today()
    error = None
    if period == "week":
        return ref - timedelta(days=6), ref, PERIODS["week"], None
    if period == "year":
        return ref - timedelta(days=364), ref, PERIODS["year"], None
    if period == "all":
        first = None
        if user_id:
            first = (FoodActivity.query.filter(FoodActivity.user_id == user_id)
                     .order_by(FoodActivity.activity_date.asc()).first())
        start = first.activity_date.date() if first else ref - timedelta(days=29)
        return min(start, ref), ref, PERIODS["all"], None
    if period == "custom":
        try:
            start = date.fromisoformat(start_str or "")
            end = date.fromisoformat(end_str or "")
            if start > end:
                raise ValueError
            return start, end, f"{start:%b %d, %Y} – {end:%b %d, %Y}", None
        except ValueError:
            error = "Please enter a valid custom date range (start must not be after end)."
    return ref - timedelta(days=29), ref, PERIODS["month"], error


def _bucket_keys(start: date, end: date):
    """Daily buckets for ranges up to ~2 months, otherwise monthly buckets."""
    if (end - start).days <= 62:
        keys, d = [], start
        while d <= end:
            keys.append((d.isoformat(), f"{d:%b %d}"))
            d += timedelta(days=1)
        return "day", keys
    keys, y, m = [], start.year, start.month
    while (y, m) <= (end.year, end.month):
        keys.append((f"{y}-{m:02d}", f"{date(y, m, 1):%b %Y}"))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return "month", keys


def activities_between(user_id, start: date, end: date, types=None, category=None):
    q = FoodActivity.query.filter(
        FoodActivity.user_id == user_id,
        FoodActivity.activity_date >= datetime.combine(start, time.min),
        FoodActivity.activity_date <= datetime.combine(end, time.max))
    if types:
        q = q.filter(FoodActivity.activity_type.in_(types))
    if category:
        q = q.filter(FoodActivity.category_snapshot == category)
    return q.order_by(FoodActivity.activity_date.asc()).all()


def _distinct_items(rows):
    return len({r.food_item_id if r.food_item_id else f"deleted:{r.food_name_snapshot}"
                for r in rows})


def _by_unit(rows):
    out = defaultdict(float)
    for r in rows:
        out[r.unit or "Other"] += r.quantity
    return {k: round(v, 3) for k, v in out.items()}


def summary(user_id, start: date, end: date, category=None) -> dict:
    rows = activities_between(user_id, start, end,
                              CONSUMPTION_TYPES + ("discarded",), category)
    consumed = [r for r in rows if r.activity_type in CONSUMPTION_TYPES]
    discarded = [r for r in rows if r.activity_type == "discarded"]
    saved = [r for r in consumed if r.before_expiry]

    cons_frac = sum(r.item_fraction for r in consumed)
    disc_frac = sum(r.item_fraction for r in discarded)
    total_frac = cons_frac + disc_frac

    cons_by_cat, disc_by_cat = Counter(), Counter()
    cons_frac_cat, disc_frac_cat = defaultdict(float), defaultdict(float)
    for r in consumed:
        cons_by_cat[r.category_snapshot or "Other"] += 1
        cons_frac_cat[r.category_snapshot or "Other"] += r.item_fraction
    for r in discarded:
        disc_by_cat[r.category_snapshot or "Other"] += 1
        disc_frac_cat[r.category_snapshot or "Other"] += r.item_fraction
    reasons = Counter(r.reason or "Other" for r in discarded)

    granularity, keys = _bucket_keys(start, end)
    fmt = "%Y-%m-%d" if granularity == "day" else "%Y-%m"
    cons_series, disc_series = defaultdict(float), defaultdict(float)
    for r in consumed:
        cons_series[r.activity_date.strftime(fmt)] += r.item_fraction
    for r in discarded:
        disc_series[r.activity_date.strftime(fmt)] += r.item_fraction
    buckets = [(k, label, round(cons_series[k], 3), round(disc_series[k], 3))
               for k, label in keys]

    return {
        "start": start, "end": end,
        "consumed_events": len(consumed),
        "consumed_items": _distinct_items(consumed),
        "consumed_by_unit": _by_unit(consumed),
        "consumed_fraction": round(cons_frac, 3),
        "consumed_value": round(sum(r.estimated_value for r in consumed), 2),
        "saved_items": _distinct_items(saved),
        "money_saved": round(sum(r.estimated_value for r in saved), 2),
        "discarded_events": len(discarded),
        "discarded_items": _distinct_items(discarded),
        "discarded_by_unit": _by_unit(discarded),
        "discarded_fraction": round(disc_frac, 3),
        "discarded_value": round(sum(r.estimated_value for r in discarded), 2),
        "money_lost": round(sum(r.estimated_value for r in discarded), 2),
        "waste_pct": round(disc_frac / total_frac * 100, 1) if total_frac else 0.0,
        "consumed_by_category": cons_by_cat.most_common(),
        "discarded_by_category": disc_by_cat.most_common(),
        "consumed_fraction_by_category": dict(cons_frac_cat),
        "discarded_fraction_by_category": dict(disc_frac_cat),
        "discard_reasons": reasons.most_common(),
        "granularity": granularity,
        "buckets": buckets,
        "has_data": bool(rows),
    }
