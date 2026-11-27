from flask import Blueprint, abort, flash, redirect, request, url_for
from flask_login import current_user, login_required

from models import Notification, db

from .helpers import is_safe_redirect

bp = Blueprint("notifications", __name__)


def _back():
    nxt = request.form.get("next")
    return redirect(nxt if is_safe_redirect(nxt) else url_for("expiration.alerts"))


@bp.route("/alerts/read/<int:notif_id>", methods=["POST"])
@login_required
def mark_read(notif_id):
    n = db.session.get(Notification, notif_id)
    if n is None or n.user_id != current_user.id:
        abort(404)
    n.is_read = True
    db.session.commit()
    return _back()


@bp.route("/alerts/read-all", methods=["POST"])
@login_required
def mark_all_read():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update(
        {"is_read": True}, synchronize_session=False)
    db.session.commit()
    flash("All notifications marked as read.", "success")
    return _back()
