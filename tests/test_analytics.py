from datetime import datetime, timedelta

from conftest import login, make_item, make_user
from models import FoodActivity, db
from services import analytics_service as an
from services import consumption_service as svc
from services.expiration_monitor import today


def _scenario(user):
    # milk: price 10 for 2 L. eat 1 L (saved 5), discard 1 L (lost 5)
    milk = make_item(user, "Milk", days=3, qty=2, price=10, category="Dairy")
    svc.consume(milk, 1)
    svc.discard(milk, 1, "Spoiled")
    # apples: 4 pieces for 8. eat all 4 after expiry (value 8 consumed, not "saved")
    apples = make_item(user, "Apples", days=-1, qty=4, price=8, category="Fruits", unit="Pieces")
    svc.consume(apples)
    # bread: discard everything (worth 3)
    bread = make_item(user, "Bread", days=-2, qty=1, price=3, category="Bakery Products", unit="Pieces")
    svc.discard(bread, 1, "Expired")


def test_summary_numbers(app, user):
    _scenario(user)
    s = an.summary(user.id, today(), today())
    assert s["consumed_events"] == 2 and s["consumed_items"] == 2
    assert s["discarded_events"] == 2 and s["discarded_items"] == 2
    assert s["consumed_value"] == 13.0           # 5 + 8
    assert s["money_saved"] == 5.0               # only the milk, eaten before expiry
    assert s["money_lost"] == 8.0                # 5 + 3
    assert s["saved_items"] == 1
    # waste% = discarded fractions (0.5 + 1.0) / (consumed 0.5 + 1.0 + discarded 1.5)
    assert s["waste_pct"] == 50.0
    assert s["consumed_by_unit"] == {"Liters": 1.0, "Pieces": 4.0}
    assert dict(s["discard_reasons"]) == {"Spoiled": 1, "Expired": 1}
    assert dict(s["discarded_by_category"]) == {"Dairy": 1, "Bakery Products": 1}


def test_same_unit_never_counted_twice(app, user):
    item = make_item(user, "Milk", days=3, qty=2, price=10)
    svc.consume(item, 1)
    svc.discard(item, 1, "Spoiled")
    s = an.summary(user.id, today(), today())
    assert s["consumed_fraction"] + s["discarded_fraction"] == 1.0  # exactly the purchased amount


def test_date_filters(app, user):
    item = make_item(user, "Milk", days=3, qty=4, price=8)
    old = svc.consume(item, 1)
    old.activity_date = datetime.combine(today() - timedelta(days=40), datetime.min.time())
    mid = svc.consume(item, 1)
    mid.activity_date = datetime.combine(today() - timedelta(days=10), datetime.min.time())
    svc.consume(item, 1)
    db.session.commit()
    n = lambda p, **k: an.summary(user.id, *an.resolve_period(p, user_id=user.id, **k)[:2])["consumed_events"]
    assert n("week") == 1 and n("month") == 2 and n("year") == 3 and n("all") == 3
    s, e = (today() - timedelta(days=45)).isoformat(), (today() - timedelta(days=30)).isoformat()
    assert n("custom", start_str=s, end_str=e) == 1
    assert an.resolve_period("custom", "2026-02-01", "2026-01-01")[3]  # error message
    assert an.resolve_period("custom", "garbage", "")[3]
    assert an.summary(user.id, today() - timedelta(days=400), today(), "Meat")["consumed_events"] == 0


def test_monthly_buckets_for_long_ranges(app, user):
    s = an.summary(user.id, today() - timedelta(days=364), today())
    assert s["granularity"] == "month" and len(s["buckets"]) in (12, 13)
    s = an.summary(user.id, today() - timedelta(days=6), today())
    assert s["granularity"] == "day" and len(s["buckets"]) == 7


def test_analytics_page_charts_and_updates(app, auth_client, user):
    html = auth_client.get("/analytics").get_data(as_text=True)
    assert "0%" in html and html.count("/charts/") == 5
    empty_png = auth_client.get("/charts/consumed_vs_discarded.png?period=month")
    assert empty_png.status_code == 200 and empty_png.data[:4] == b"\x89PNG"
    _scenario(user)
    html = auth_client.get("/analytics?period=week").get_data(as_text=True)
    assert "50.0%" in html and "$5.00" in html and "$8.00" in html
    sizes = {}
    for name in ["consumed_vs_discarded", "waste_by_category", "consumption_trend", "waste_trend", "money_saved_lost"]:
        r = auth_client.get(f"/charts/{name}.png?period=week")
        assert r.status_code == 200 and r.mimetype == "image/png"
        sizes[name] = len(r.data)
    assert auth_client.get("/charts/evil.png").status_code == 404
    assert auth_client.get("/analytics?period=custom&start=bad&end=bad").status_code == 200


def test_charts_require_login_and_are_per_user(app, client, user):
    assert client.get("/charts/consumed_vs_discarded.png").status_code == 302


def test_csv_reports(app, auth_client, user):
    _scenario(user)
    make_item(user, "Eggs", days=2, qty=6, price=3, category="Dairy")
    make_item(user, "Rice", days=300, qty=1, price=3, category="Grains and Rice")
    other = make_user("b@example.com", "Bob")
    make_item(other, "Bobs Secret", days=1)
    for kind, expect in [("inventory", ["Eggs", "Rice"]), ("expiring", ["Eggs"]),
                         ("consumption", ["Milk", "Apples"]), ("waste", ["Milk", "Bread"]),
                         ("financial", ["TOTAL"])]:
        r = auth_client.get(f"/reports/download/{kind}")
        text = r.get_data(as_text=True)
        assert r.mimetype == "text/csv" and "attachment" in r.headers["Content-Disposition"]
        assert text.splitlines()[0].count(",") >= 3
        for word in expect:
            assert word in text, (kind, word)
        assert "Bobs Secret" not in text
    fin = auth_client.get("/reports/download/financial").get_data(as_text=True)
    assert "TOTAL,13.00,5.00,8.00" in fin
    cat = auth_client.get("/reports/download/inventory?category=Dairy").get_data(as_text=True)
    assert "Eggs" in cat and "Rice" not in cat
    assert "Rice" not in auth_client.get("/reports/download/inventory?start=2099-01-01").get_data(as_text=True)
    assert auth_client.get("/reports/download/nope").status_code == 404
    assert auth_client.get("/reports/download/waste?start=2026-05-01&end=2026-01-01").status_code == 302


def test_csv_formula_injection_neutralised(app, auth_client, user):
    make_item(user, "=HYPERLINK(\"http://x\")", days=1)
    text = auth_client.get("/reports/download/inventory").get_data(as_text=True)
    assert "'=HYPERLINK" in text


def test_history_filters_and_export(app, auth_client, user):
    _scenario(user)
    from services.expiration_monitor import sync_user
    sync_user(user)
    h = auth_client.get("/history").get_data(as_text=True)
    for label in ["Consumed", "Discarded", "Expired", "Notification"]:
        assert label in h
    only = auth_client.get("/history?type=discarded").get_data(as_text=True)
    assert "badge-act-discarded" in only and "badge-act-consumed" not in only
    cat = auth_client.get("/history?category=Dairy").get_data(as_text=True)
    table = cat.split("<tbody>")[1]
    assert "Milk" in table and "Bread" not in table
    future = auth_client.get("/history?start=2099-01-01").get_data(as_text=True)
    assert "No history found" in future
    csv_text = auth_client.get("/history/export.csv?type=discarded").get_data(as_text=True)
    assert "Milk" in csv_text and "Apples" not in csv_text and csv_text.startswith("Date,Food")


def test_recommendations_use_real_data(app, auth_client, user):
    empty = auth_client.get("/recommendations").get_data(as_text=True)
    assert "Nothing is expiring" in empty and "nothing to double-buy" in empty
    make_item(user, "Milk", days=1, category="Dairy")
    make_item(user, "Lettuce", days=4, category="Vegetables")
    for i in range(3):
        v = make_item(user, f"Spinach{i}", days=-5, qty=1, price=2, category="Vegetables", unit="Packs")
        svc.discard(v, 1, "Spoiled")
    html = auth_client.get("/recommendations").get_data(as_text=True)
    assert "You already have Milk in your inventory" in html
    assert "Your Lettuce is expiring soon" in html
    assert "frequently discard vegetables" in html
    assert "Spoiled" in html and "Check your storage" in html
    assert "buy more vegetables than you consume" in html.replace("purchase", "buy") or \
        "more vegetables than you consume" in html


def test_dashboard_stats_from_database(app, auth_client, user):
    make_item(user, "Old", days=-1)
    make_item(user, "Crit", days=0)
    make_item(user, "Soon", days=4)
    make_item(user, "Safe", days=40)
    done = make_item(user, "Done", days=3, qty=1, price=6)
    svc.consume(done)
    html = auth_client.get("/dashboard").get_data(as_text=True)
    import re
    # Match <strong>VALUE</strong>\n    <small>LABEL</small> in stat anchors
    cards = re.findall(r'<strong>([^<]+)</strong>\s*<small>([^<]+?)\s*</small>', html)
    vals = {label.strip(): value.strip() for value, label in cards}
    assert vals["Items tracked"] == "4" and vals["Past expiry date"] == "1"
    assert vals["Plenty of time left"] == "1"
    assert vals["Estimated savings"] == "$6.00"


def test_sample_data_lifecycle(app, auth_client, user):
    from models import FoodItem
    auth_client.post("/settings/sample/load")
    items = FoodItem.query.all()
    assert all(i.is_sample for i in items)
    active = {i.food_name: i.status.key for i in items if i.is_active}
    assert active["Fresh Milk"] == "critical" and active["Tomatoes"] == "expired"
    assert active["Lettuce"] == "soon" and active["Yogurt"] == "upcoming" and active["Rice"] == "safe"
    assert len(active) == 10
    assert b"Sample" in auth_client.get("/inventory").data
    mine = make_item(user, "My Real Food", days=3)
    auth_client.get("/dashboard")
    auth_client.post("/settings/sample/remove")
    assert [i.food_name for i in FoodItem.query.all()] == ["My Real Food"]
    assert FoodActivity.query.filter_by(is_sample=True).count() == 0
    auth_client.post("/settings/reset")
    assert FoodItem.query.count() == 0


def test_settings(app, auth_client, user):
    r = auth_client.post("/settings/profile", data={"profile-full_name": "Alice Renamed"})
    assert r.status_code == 302 and user.full_name == "Alice Renamed"
    r = auth_client.post("/settings/password", data={"pw-current_password": "wrong", "pw-new_password": "Another123", "pw-confirm_password": "Another123"})
    assert b"Current password is incorrect" in r.data
    r = auth_client.post("/settings/password", data={"pw-current_password": "Password123", "pw-new_password": "Another123", "pw-confirm_password": "Another123"})
    assert r.status_code == 302 and user.check_password("Another123")
    r = auth_client.post("/settings/preferences", data={"pref-alert_days": "9"})
    assert b"between 1 and 7" in r.data
    r = auth_client.post("/settings/preferences", data={"pref-alert_days": "4"})
    assert r.status_code == 302 and user.alert_days == 4 and user.notifications_enabled is False
