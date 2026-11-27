from flask import Blueprint, render_template
from flask_login import current_user, login_required

from models import FoodItem, Notification
from services import analytics_service
from services.expiration_monitor import today
from services.fefo_algorithm import build_fefo, top_k

bp = Blueprint("dashboard", __name__)


@bp.route("/dashboard")
@login_required
def index():
    uid = current_user.id
    items = FoodItem.query.filter_by(user_id=uid, is_completed=False).all()
    fefo = build_fefo(items)
    everything = fefo.all
    expiring = [e for e in fefo.active if e.status.days_left <= 7]
    stats = {
        "total": len(everything),
        "expiring": len(expiring),
        "expired": len(fefo.expired),
        "safe": len(everything) - len(expiring) - len(fefo.expired),
    }
    start, end, label, _ = analytics_service.resolve_period("all", user_id=uid)
    waste = analytics_service.summary(uid, start, end)
    recent = (FoodItem.query.filter_by(user_id=uid, is_completed=False)
              .order_by(FoodItem.created_at.desc(), FoodItem.id.desc()).limit(5).all())
    urgent = (Notification.query.filter_by(user_id=uid, is_read=False)
              .order_by(Notification.created_at.desc(), Notification.id.desc()).limit(5).all())
    return render_template(
        "dashboard.html", stats=stats, waste=waste, recent=recent, urgent=urgent,
        expiring=(fefo.expired + expiring)[:6], consume_first=top_k(items, 5), today=today())
