"""CSV report generation with Python's csv module."""
import csv
import io
from collections import defaultdict
from datetime import timedelta

from models import FoodItem

from . import analytics_service
from .constants import ACTIVITY_LABELS, CONSUMPTION_TYPES
from .expiration_monitor import classify, today

REPORTS = {
    "inventory": ("Current Food Inventory", "All active items. Filters: category, purchase-date range."),
    "expiring": ("Expiring Food Items", "Expired items and items expiring within 7 days. Filters: category, expiration-date range."),
    "consumption": ("Food Consumption", "Every consumption record. Filters: category, date range."),
    "waste": ("Food Waste", "Every discarded item with reason and loss. Filters: category, date range."),
    "financial": ("Financial Savings and Loss", "Money saved/lost per category. Filters: category, date range."),
}


def _safe(v):
    """Neutralise spreadsheet formula injection (=,+,-,@ at the start of text)."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + v
    return v


def to_csv(header, rows) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    for r in rows:
        w.writerow([_safe(c) for c in r])
    return buf.getvalue()


def _items(user_id, category, start, end, date_col):
    q = FoodItem.query.filter_by(user_id=user_id, is_completed=False).filter(FoodItem.quantity > 0)
    if category:
        q = q.filter(FoodItem.category == category)
    if start:
        q = q.filter(date_col >= start)
    if end:
        q = q.filter(date_col <= end)
    return q


def build_report(kind, user_id, category=None, start=None, end=None):
    """Return (filename_stem, csv_text)."""
    t = today()
    if kind == "inventory":
        items = _items(user_id, category, start, end, FoodItem.purchase_date) \
            .order_by(FoodItem.expiration_date, FoodItem.food_name).all()
        header = ["Food", "Category", "Quantity", "Unit", "Purchase Date", "Expiration Date",
                  "Days Remaining", "Status", "Storage", "Estimated Value", "Notes"]
        rows = [[i.food_name, i.category, i.quantity, i.unit, i.purchase_date, i.expiration_date,
                 i.days_left, i.status.label, i.storage_location, f"{i.remaining_value:.2f}",
                 i.notes or ""] for i in items]
    elif kind == "expiring":
        q = _items(user_id, category, start, end, FoodItem.expiration_date)
        items = q.filter(FoodItem.expiration_date <= t + timedelta(days=7)) \
            .order_by(FoodItem.expiration_date, FoodItem.food_name).all()
        header = ["Food", "Category", "Quantity", "Unit", "Expiration Date", "Days Remaining",
                  "Status", "Priority", "Storage", "Recommended Action"]
        rows = []
        for i in items:
            s = classify(i.expiration_date, t)
            rows.append([i.food_name, i.category, i.quantity, i.unit, i.expiration_date,
                         s.days_left, s.label, s.priority, i.storage_location, s.action])
    elif kind in ("consumption", "waste"):
        types = CONSUMPTION_TYPES if kind == "consumption" else ("discarded",)
        s0 = start or (today() - timedelta(days=3650))
        acts = analytics_service.activities_between(user_id, s0, end or t, types, category)
        if kind == "consumption":
            header = ["Date", "Food", "Category", "Type", "Quantity", "Unit",
                      "Eaten Before Expiry", "Estimated Value"]
            rows = [[a.activity_date.strftime("%Y-%m-%d %H:%M"), a.food_name_snapshot,
                     a.category_snapshot, ACTIVITY_LABELS[a.activity_type], a.quantity, a.unit,
                     "Yes" if a.before_expiry else "No", f"{a.estimated_value:.2f}"] for a in acts]
        else:
            header = ["Date", "Food", "Category", "Quantity", "Unit", "Reason", "Estimated Loss"]
            rows = [[a.activity_date.strftime("%Y-%m-%d %H:%M"), a.food_name_snapshot,
                     a.category_snapshot, a.quantity, a.unit, a.reason or "",
                     f"{a.estimated_value:.2f}"] for a in acts]
    elif kind == "financial":
        s0 = start or (today() - timedelta(days=3650))
        acts = analytics_service.activities_between(
            user_id, s0, end or t, CONSUMPTION_TYPES + ("discarded",), category)
        agg = defaultdict(lambda: [0.0, 0.0, 0.0])  # consumed, saved, lost
        for a in acts:
            c = a.category_snapshot or "Other"
            if a.activity_type == "discarded":
                agg[c][2] += a.estimated_value
            else:
                agg[c][0] += a.estimated_value
                if a.before_expiry:
                    agg[c][1] += a.estimated_value
        header = ["Category", "Value Consumed", "Money Saved (eaten before expiry)",
                  "Money Lost (discarded)"]
        rows = [[c, f"{v[0]:.2f}", f"{v[1]:.2f}", f"{v[2]:.2f}"] for c, v in sorted(agg.items())]
        rows.append(["TOTAL", f"{sum(v[0] for v in agg.values()):.2f}",
                     f"{sum(v[1] for v in agg.values()):.2f}",
                     f"{sum(v[2] for v in agg.values()):.2f}"])
    else:
        raise KeyError(kind)
    return f"freshtrack_{kind}_{t.isoformat()}", to_csv(header, rows)
