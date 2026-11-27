from datetime import datetime, time

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from models import FoodActivity, Notification
from services.constants import ACTIVITY_LABELS, CATEGORIES
from services.report_service import to_csv
from services.undo_service import UndoError, last_action, undo_last

from .helpers import parse_date

bp = Blueprint("history", __name__)


def _entries():
    """Merge activities + notifications into one chronological feed, applying filters."""
    kind = request.args.get("type", "")
    category = request.args.get("category", "")
    start, end = parse_date(request.args.get("start")), parse_date(request.args.get("end"))
    uid = current_user.id
    entries = []

    def in_range(dt):
        return (not start or dt >= datetime.combine(start, time.min)) and \
               (not end or dt <= datetime.combine(end, time.max))

    if kind in ("", *[k for k in ACTIVITY_LABELS if k != "notification"]):
        q = FoodActivity.query.filter_by(user_id=uid)
        if kind:
            q = q.filter(FoodActivity.activity_type == kind)
        if category in CATEGORIES:
            q = q.filter(FoodActivity.category_snapshot == category)
        for a in q.all():
            if in_range(a.activity_date):
                entries.append({
                    "when": a.activity_date, "name": a.food_name_snapshot,
                    "category": a.category_snapshot or "", "type": a.activity_type,
                    "qty": f"{a.quantity:g} {(a.unit or '').lower()}".strip(),
                    "value": a.estimated_value, "details": a.reason or "",
                    "sample": a.is_sample})
    if kind in ("", "notification") and category not in CATEGORIES:
        for n in Notification.query.filter_by(user_id=uid).all():
            if in_range(n.created_at):
                entries.append({"when": n.created_at, "name": n.food_name, "category": "",
                                "type": "notification", "qty": "", "value": None,
                                "details": n.message, "sample": False})
    entries.sort(key=lambda e: e["when"], reverse=True)
    return entries, {"type": kind, "category": category,
                     "start": request.args.get("start", ""), "end": request.args.get("end", "")}


@bp.route("/history")
@login_required
def index():
    entries, f = _entries()
    return render_template("history.html", last=last_action(current_user.id), entries=entries[:300], total=len(entries), f=f,
                           export_query={k: v for k, v in f.items() if v},
                           labels=ACTIVITY_LABELS, categories=CATEGORIES)


@bp.route("/history/export.csv")
@login_required
def export():
    entries, _ = _entries()
    csv_text = to_csv(
        ["Date", "Food", "Category", "Activity", "Quantity", "Estimated Value", "Details"],
        [[e["when"].strftime("%Y-%m-%d %H:%M"), e["name"], e["category"],
          ACTIVITY_LABELS[e["type"]], e["qty"],
          "" if e["value"] is None else f"{e['value']:.2f}", e["details"]] for e in entries])
    return Response(csv_text, mimetype="text/csv", headers={
        "Content-Disposition": "attachment; filename=freshtrack_history.csv"})


@bp.route("/history/undo", methods=["POST"])
@login_required
def undo():
    try:
        a = undo_last(current_user.id)
        flash(f"Undid {a.activity_type.replace('_', ' ')} of {a.quantity:g} {(a.unit or '').lower()} "
              f"“{a.food_name_snapshot}”. It is back in your inventory.", "success")
    except UndoError as e:
        flash(str(e), "error")
    return redirect(url_for("history.index"))
