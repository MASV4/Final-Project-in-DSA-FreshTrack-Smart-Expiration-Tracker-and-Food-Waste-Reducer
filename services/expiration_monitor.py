"""Expiration classification + automatic notification generation.

All calculations use Python's ``datetime`` and the *local calendar date*.
Statuses are never stored: they are recomputed from the expiration date every time,
so they are always current without any manual update.
"""
import os
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from sqlalchemy.exc import IntegrityError

# ---------------------------------------------------------------- clock helpers


def today() -> date:
    """Local calendar date. FRESHTRACK_TODAY=YYYY-MM-DD overrides it (demos/tests)."""
    override = os.environ.get("FRESHTRACK_TODAY")
    if override:
        return date.fromisoformat(override)
    return date.today()


def now() -> datetime:
    """Local date-time, honouring the FRESHTRACK_TODAY override for the date part."""
    real = datetime.now()
    if os.environ.get("FRESHTRACK_TODAY"):
        return datetime.combine(today(), real.time())
    return real


# ---------------------------------------------------------------- classification


@dataclass(frozen=True)
class Status:
    key: str          # expired | critical | soon | upcoming | safe
    label: str        # Expired | Critical | Expiring Soon | Upcoming | Safe
    css: str          # css modifier (same as key)
    priority: str     # FEFO priority: Expired | Critical | High | Medium | Low
    days_left: int    # negative when expired
    action: str       # recommended action text

    @property
    def days_text(self) -> str:
        d = self.days_left
        if d < 0:
            n = -d
            return f"Expired {n} day{'s' if n != 1 else ''} ago"
        if d == 0:
            return "Expires today"
        return f"{d} day{'s' if d != 1 else ''} left"

    @property
    def is_expired(self) -> bool:
        return self.key == "expired"


def days_remaining(expiration_date: date, ref: date | None = None) -> int:
    return (expiration_date - (ref or today())).days


def classify(expiration_date: date, ref: date | None = None) -> Status:
    """Expired (<0) | Critical (0-2) | Expiring Soon (3-5) | Upcoming (6-7) | Safe (>7)."""
    d = days_remaining(expiration_date, ref)
    if d < 0:
        return Status("expired", "Expired", "expired", "Expired", d,
                      "Inspect carefully. Discard it if it looks, smells or tastes off.")
    if d <= 2:
        return Status("critical", "Critical", "critical", "Critical", d,
                      "Use it today or tomorrow. Plan your next meal around it.")
    if d <= 5:
        return Status("soon", "Expiring Soon", "soon", "High", d,
                      "Plan to use it in the next few days.")
    if d <= 7:
        return Status("upcoming", "Upcoming", "upcoming", "Medium", d,
                      "Keep it in mind when planning meals this week.")
    return Status("safe", "Safe", "safe", "Low", d, "No action needed yet.")


STATUS_ORDER = ["expired", "critical", "soon", "upcoming", "safe"]


def status_date_bounds(key: str, ref: date | None = None):
    """(min_date, max_date) inclusive expiration-date bounds for a status key (None=open)."""
    t = ref or today()
    return {
        "expired": (None, t - timedelta(days=1)),
        "critical": (t, t + timedelta(days=2)),
        "soon": (t + timedelta(days=3), t + timedelta(days=5)),
        "upcoming": (t + timedelta(days=6), t + timedelta(days=7)),
        "safe": (t + timedelta(days=8), None),
    }[key]


# ---------------------------------------------------------------- notifications


def _message(item, ntype: str, d: int) -> str:
    name = item.food_name
    if ntype == "expired":
        n = -d
        return (f"{name} expired {n} day{'s' if n != 1 else ''} ago. "
                "Inspect it and discard it if it is unsafe.")
    if ntype == "expires_today":
        return f"{name} expires today. Use it now!"
    return f"{name} expires in {d} day{'s' if d != 1 else ''}. Consider using it soon."


def sync_user(user, ref: date | None = None) -> int:
    """Create missing 'expired' history rows and notifications for one user.

    Idempotent: running it twice creates nothing new. Returns number of new
    notifications. Called whenever the user visits the app and by the optional
    background scheduler (see services/background_scheduler.py).
    """
    from models import FoodActivity, FoodItem, Notification, db

    ref = ref or today()
    items = FoodItem.query.filter(
        FoodItem.user_id == user.id,
        FoodItem.is_completed.is_(False),
        FoodItem.quantity > 0,
        FoodItem.expiration_date <= ref + timedelta(days=max(user.alert_days, 0)),
    ).all()
    if not items:
        return 0

    existing_notifs = {
        (n.food_item_id, n.notification_type, n.expiration_date)
        for n in Notification.query.filter(
            Notification.user_id == user.id,
            Notification.food_item_id.in_([i.id for i in items])).all()
    }
    expired_logged = {
        (a.food_item_id, a.reason)
        for a in FoodActivity.query.filter(
            FoodActivity.user_id == user.id, FoodActivity.activity_type == "expired",
            FoodActivity.food_item_id.in_([i.id for i in items])).all()
    }

    created = 0
    for item in items:
        d = (item.expiration_date - ref).days
        if d < 0:
            ntype = "expired"
            reason = f"Expired on {item.expiration_date.isoformat()}"
            if (item.id, reason) not in expired_logged:
                db.session.add(FoodActivity(
                    user_id=user.id, food_item_id=item.id,
                    food_name_snapshot=item.food_name, category_snapshot=item.category,
                    activity_type="expired", quantity=item.quantity, unit=item.unit,
                    activity_date=datetime.combine(item.expiration_date + timedelta(days=1),
                                                   time(0, 0)),
                    reason=reason, estimated_value=item.remaining_value,
                    item_fraction=0.0, is_sample=item.is_sample))
        elif d == 0:
            ntype = "expires_today"
        else:
            ntype = "expiring_soon"

        if not user.notifications_enabled:
            continue
        if (item.id, ntype, item.expiration_date) in existing_notifs:
            continue
        db.session.add(Notification(
            user_id=user.id, food_item_id=item.id, food_name=item.food_name,
            notification_type=ntype, expiration_date=item.expiration_date,
            message=_message(item, ntype, d), created_at=now()))
        created += 1

    try:
        db.session.commit()
    except IntegrityError:  # a concurrent request created the same rows first
        db.session.rollback()
        return 0
    return created


def sync_all_users(ref: date | None = None) -> int:
    from models import User
    return sum(sync_user(u, ref) for u in User.query.all())
