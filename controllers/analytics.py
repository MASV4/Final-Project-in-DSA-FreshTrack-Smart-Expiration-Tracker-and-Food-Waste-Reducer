from flask import Blueprint, abort, current_app, flash, render_template, request, send_file
from flask_login import current_user, login_required

from services import analytics_service, chart_service
from services.constants import CATEGORIES

bp = Blueprint("analytics", __name__)


def _period_from_request():
    period = request.args.get("period", "month")
    if period not in analytics_service.PERIODS:
        period = "month"
    start, end, label, err = analytics_service.resolve_period(
        period, request.args.get("start"), request.args.get("end"), current_user.id)
    category = request.args.get("category") or None
    if category not in CATEGORIES:
        category = None
    return period, start, end, label, err, category


@bp.route("/analytics")
@login_required
def index():
    period, start, end, label, err, category = _period_from_request()
    if err:
        flash(err, "error")
        period = "month"
    s = analytics_service.summary(current_user.id, start, end, category)
    query = {"period": period, "start": start.isoformat(), "end": end.isoformat()}
    if category:
        query["category"] = category
    return render_template("analytics.html", s=s, period=period, label=label, category=category,
                           categories=CATEGORIES, periods=analytics_service.PERIODS,
                           charts=chart_service.CHARTS, titles=chart_service.TITLES, query=query)


@bp.route("/charts/<name>.png")
@login_required
def chart(name):
    """Render a chart image from the user's own records with Matplotlib."""
    if name not in chart_service.CHARTS:
        abort(404)
    _, start, end, _, _, category = _period_from_request()
    s = analytics_service.summary(current_user.id, start, end, category)
    path = chart_service.render(name, s, current_user.id, current_app.config["CHART_FOLDER"],
                                current_app.config["CURRENCY_SYMBOL"])
    resp = send_file(path, mimetype="image/png", max_age=0)
    resp.headers["Cache-Control"] = "no-store"
    return resp
