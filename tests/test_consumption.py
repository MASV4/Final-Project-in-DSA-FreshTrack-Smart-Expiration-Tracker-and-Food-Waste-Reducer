import pytest

from conftest import make_item, make_user
from models import FoodActivity, FoodItem, db
from services import consumption_service as svc


def test_full_consumption(app, user):
    item = make_item(user, "Milk", days=2, qty=2, price=10)
    a = svc.consume(item)
    assert a.activity_type == "consumed" and a.quantity == 2
    assert a.estimated_value == 10 and a.before_expiry is True and a.item_fraction == 1
    assert item.quantity == 0 and item.is_completed
    assert FoodItem.query.count() == 1  # record kept, not deleted


def test_partial_then_rest(app, user):
    item = make_item(user, "Rice", days=20, qty=5, price=10, unit="Kilograms")
    a = svc.consume(item, 1.5)
    assert a.activity_type == "partially_consumed" and item.quantity == 3.5
    assert a.estimated_value == 3.0 and not item.is_completed
    svc.consume(item, 3.5)
    assert item.quantity == 0 and item.is_completed
    kinds = [x.activity_type for x in FoodActivity.query.order_by(FoodActivity.id)]
    assert kinds == ["partially_consumed", "consumed"]


def test_cannot_over_consume_or_discard(app, user):
    item = make_item(user, "Eggs", days=2, qty=3)
    for bad in (4, 0, -1, "abc"):
        with pytest.raises(svc.ConsumptionError):
            svc.consume(item, bad)
        with pytest.raises(svc.ConsumptionError):
            svc.discard(item, bad, "Expired")
    with pytest.raises(svc.ConsumptionError):
        svc.discard(item, 1, "Because")
    assert item.quantity == 3 and FoodActivity.query.count() == 0


def test_discard_records_loss_and_reason(app, user):
    item = make_item(user, "Fish", days=-1, qty=4, price=20, category="Seafood")
    a = svc.discard(item, 1, "Spoiled")
    assert (a.activity_type, a.reason, a.estimated_value, a.quantity) == ("discarded", "Spoiled", 5.0, 1)
    assert item.quantity == 3
    svc.discard(item, 3, "Expired")
    assert item.is_completed
    with pytest.raises(svc.ConsumptionError):
        svc.discard(item, 1, "Expired")  # already completed


def test_consuming_after_expiry_is_not_money_saved(app, user):
    item = make_item(user, "Old", days=-1, qty=1, price=5)
    a = svc.consume(item)
    assert a.before_expiry is False


def test_transaction_rolls_back_on_failure(app, user, monkeypatch):
    item = make_item(user, "Milk", days=2, qty=2)
    real_commit = db.session.commit
    monkeypatch.setattr(db.session, "commit", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(RuntimeError):
        svc.consume(item, 1)
    monkeypatch.setattr(db.session, "commit", real_commit)
    db.session.expire_all()
    assert FoodItem.query.one().quantity == 2 and FoodActivity.query.count() == 0


def test_routes_end_to_end(app, auth_client, user):
    item = make_item(user, "Yogurt", days=1, qty=4, price=8, unit="Packs")
    r = auth_client.post(f"/inventory/{item.id}/partial", data={"quantity": "10"})
    assert b"cannot consume more" in r.data
    r = auth_client.post(f"/inventory/{item.id}/partial", data={"quantity": "1"})
    assert r.status_code == 302 and FoodItem.query.one().quantity == 3
    r = auth_client.post(f"/inventory/{item.id}/discard", data={"quantity": "1", "reason": "Damaged"})
    assert r.status_code == 302 and FoodItem.query.one().quantity == 2
    r = auth_client.post(f"/inventory/{item.id}/discard", data={"quantity": "5", "reason": "Damaged"})
    assert b"cannot discard more" in r.data
    r = auth_client.post(f"/inventory/{item.id}/consume", data={"next": "/consume-first"})
    assert r.headers["Location"].endswith("/consume-first")
    assert FoodItem.query.one().is_completed
    h = auth_client.get("/history").get_data(as_text=True)
    assert "Partially consumed" in h and "Discarded" in h and "Consumed" in h
    # completed items no longer in the priority list but visible under "completed"
    assert b"Yogurt" not in auth_client.get("/consume-first").data
    assert b"Yogurt" in auth_client.get("/inventory?show=completed").data
    # second click on a completed item is rejected gracefully
    r = auth_client.post(f"/inventory/{item.id}/consume", follow_redirects=True)
    assert b"already completed" in r.data
