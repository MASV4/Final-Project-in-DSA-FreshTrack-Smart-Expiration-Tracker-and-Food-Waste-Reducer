from datetime import timedelta

import pytest

from conftest import make_item, make_user
from models import FoodActivity, Notification
from services.expiration_monitor import classify, sync_user, today


@pytest.mark.parametrize("offset,key,label,priority", [
    (-1, "expired", "Expired", "Expired"),      # yesterday
    (0, "critical", "Critical", "Critical"),    # today
    (1, "critical", "Critical", "Critical"),    # tomorrow
    (2, "critical", "Critical", "Critical"),
    (3, "soon", "Expiring Soon", "High"),       # in 3 days
    (5, "soon", "Expiring Soon", "High"),       # in 5 days
    (6, "upcoming", "Upcoming", "Medium"),
    (7, "upcoming", "Upcoming", "Medium"),      # in 7 days
    (8, "safe", "Safe", "Low"),
    (30, "safe", "Safe", "Low"),                # in 30 days
])
def test_classification(offset, key, label, priority):
    s = classify(today() + timedelta(days=offset))
    assert (s.key, s.label, s.priority, s.days_left) == (key, label, priority, offset)


def test_status_follows_the_clock(monkeypatch):
    exp = today() + timedelta(days=3)
    assert classify(exp).key == "soon"
    monkeypatch.setenv("FRESHTRACK_TODAY", (today() + timedelta(days=2)).isoformat())
    assert classify(exp).key == "critical"          # no manual update needed
    monkeypatch.setenv("FRESHTRACK_TODAY", (today() + timedelta(days=4)).isoformat())
    assert classify(exp).key == "expired"


def test_days_text():
    assert classify(today()).days_text == "Expires today"
    assert classify(today() + timedelta(days=1)).days_text == "1 day left"
    assert classify(today() - timedelta(days=2)).days_text == "Expired 2 days ago"


def test_notifications_generated_once(app, user):
    make_item(user, "Today", days=0)
    make_item(user, "Soon", days=2)
    make_item(user, "Old", days=-3)
    make_item(user, "Later", days=5)
    assert sync_user(user) == 3
    assert sync_user(user) == 0  # no duplicates
    types = {n.food_name: n.notification_type for n in Notification.query.all()}
    assert types == {"Today": "expires_today", "Soon": "expiring_soon", "Old": "expired"}
    assert FoodActivity.query.filter_by(activity_type="expired").count() == 1  # logged once
    sync_user(user)
    assert FoodActivity.query.filter_by(activity_type="expired").count() == 1


def test_notification_preferences_respected(app, user):
    from models import db
    make_item(user, "Soon", days=4)
    assert sync_user(user) == 0
    user.alert_days = 5
    db.session.commit()
    assert sync_user(user) == 1
    user.notifications_enabled = False
    make_item(user, "Quiet", days=1)
    db.session.commit()
    assert sync_user(user) == 0


def test_alerts_page_and_mark_read(app, auth_client, user):
    make_item(user, "Yogurt", days=1)
    r = auth_client.get("/alerts")
    assert b"Food expiring soon: Yogurt" in r.data and b"Unread" in r.data
    n = Notification.query.one()
    auth_client.post(f"/alerts/read/{n.id}")
    assert Notification.query.one().is_read is True
    assert b"Unread" not in auth_client.get("/alerts").data.replace(b"Unread only", b"")


def test_cannot_read_other_users_notification(app, auth_client, user):
    other = make_user("b@example.com", "Bob Other")
    item = make_item(other, "Secret", days=0)
    sync_user(other)
    n = Notification.query.filter_by(user_id=other.id).one()
    assert auth_client.post(f"/alerts/read/{n.id}").status_code == 404
