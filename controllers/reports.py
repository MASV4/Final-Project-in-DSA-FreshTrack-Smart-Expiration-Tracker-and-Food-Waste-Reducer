from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from services.constants import CATEGORIES
from services.report_service import REPORTS, build_report

from .helpers import parse_date

bp = Blueprint("reports", __name__)


@bp.route("/reports")
@login_required
def index():
    return render_template("reports.html", reports=REPORTS, categories=CATEGORIES)


@bp.route("/reports/download/<kind>")
@login_required
def download(kind):
    if kind not in REPORTS:
        abort(404)
    start, end = parse_date(request.args.get("start")), parse_date(request.args.get("end"))
    if (request.args.get("start") and not start) or (request.args.get("end") and not end) \
            or (start and end and start > end):
        flash("Please enter a valid date range (start must not be after end).", "error")
        return redirect(url_for("reports.index"))
    category = request.args.get("category") or None
    if category not in CATEGORIES:
        category = None
    stem, text = build_report(kind, current_user.id, category, start, end)
    return Response(text, mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={stem}.csv"})
