from datetime import timedelta

from conftest import make_item
from services.fefo_algorithm import build_fefo, fefo_for_user
from services.expiration_monitor import today
from models import db


def names(entries):
    return [e.item.food_name for e in entries]


def test_nearest_expiration_first_and_priorities(app, user):
    make_item(user, "Frozen Beef", days=23)
    make_item(user, "Yogurt", days=6)
    make_item(user, "Lettuce", days=4)
    make_item(user, "Chicken", days=2)
    make_item(user, "Milk", days=1)
    r = fefo_for_user(user.id)
    assert names(r.active) == ["Milk", "Chicken", "Lettuce", "Yogurt", "Frozen Beef"]
    assert [e.status.priority for e in r.active] == ["Critical", "Critical", "High", "Medium", "Low"]
    assert [e.status.days_left for e in r.active] == [1, 2, 4, 6, 23]
    assert r.top(3) == r.active[:3]


def test_equal_dates_sorted_alphabetically(app, user):
    for n in ["pear", "Banana", "apple", "Cherry"]:
        make_item(user, n, days=3)
    assert names(fefo_for_user(user.id).active) == ["apple", "Banana", "Cherry", "pear"]


def test_zero_quantity_and_completed_excluded(app, user):
    make_item(user, "Gone", days=1, qty=1.0, completed=True)
    zero = make_item(user, "Empty", days=1)
    zero.quantity = 0
    db.session.commit()
    make_item(user, "Real", days=1)
    r = fefo_for_user(user.id)
    assert names(r.all) == ["Real"]


def test_expired_items_are_separate(app, user):
    make_item(user, "Old", days=-2)
    make_item(user, "Older", days=-5)
    make_item(user, "Fresh", days=1)
    r = fefo_for_user(user.id)
    assert names(r.expired) == ["Older", "Old"] and names(r.active) == ["Fresh"]


def test_list_reorders_when_inventory_changes(app, auth_client, user):
    a = make_item(user, "A", days=5)
    make_item(user, "B", days=3)
    html = auth_client.get("/consume-first").get_data(as_text=True)
    assert html.index("<strong>B</strong>") < html.index("<strong>A</strong>")
    # consume B -> A must now be first / B gone
    b = [i for i in user.foods if i.food_name == "B"][0]
    auth_client.post(f"/inventory/{b.id}/consume")
    r = fefo_for_user(user.id)
    assert names(r.active) == ["A"]
    make_item(user, "C", days=0)
    assert names(fefo_for_user(user.id).active) == ["C", "A"]


def test_consume_first_page_has_working_button(app, auth_client, user):
    item = make_item(user, "Milk", days=1)
    html = auth_client.get("/consume-first").get_data(as_text=True)
    assert "Mark consumed" in html and f"/inventory/{item.id}/consume" in html
    # "Recommended action" column was merged into the Food cell sub-line (phase 3.2)
    assert "Actions" in html


def test_pure_function_does_not_need_db():
    class It:  # duck-typed item
        def __init__(self, n, d, q=1, c=False):
            self.food_name, self.expiration_date, self.quantity, self.is_completed, self.id = \
                n, today() + timedelta(days=d), q, c, 1
    r = build_fefo([It("b", 2), It("a", 2), It("z", -1), It("q", 1, q=0)])
    assert names(r.active) == ["a", "b"] and names(r.expired) == ["z"]
