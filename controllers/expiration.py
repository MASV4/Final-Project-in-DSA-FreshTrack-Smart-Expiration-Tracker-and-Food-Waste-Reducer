from flask import Blueprint, render_template, request
from flask_login import current_user, login_required

from models import Notification
from services.fefo_algorithm import fefo_for_user

bp = Blueprint("expiration", __name__)


@bp.route("/consume-first")
@login_required
def consume_first():
    fefo = fefo_for_user(current_user.id)
    return render_template("consume_first.html", fefo=fefo)


@bp.route("/alerts")
@login_required
def alerts():
    fefo = fefo_for_user(current_user.id)
    groups = {"critical": [], "soon": [], "upcoming": []}
    for e in fefo.active:
        if e.status.key in groups:
            groups[e.status.key].append(e)
    only_unread = request.args.get("filter") == "unread"
    q = Notification.query.filter_by(user_id=current_user.id)
    if only_unread:
        q = q.filter_by(is_read=False)
    notifs = q.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(100).all()
    return render_template("alerts.html", fefo=fefo, groups=groups, notifs=notifs,
                           only_unread=only_unread)
