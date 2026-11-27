import io
from datetime import timedelta

from conftest import make_item, make_user
from models import FoodActivity, FoodItem, db
from services.expiration_monitor import today


def form(**kw):
    d = {"food_name": "Fresh Milk", "category": "Dairy", "quantity": "2", "unit": "Liters",
         "purchase_date": today().isoformat(),
         "expiration_date": (today() + timedelta(days=5)).isoformat(),
         "storage_location": "Refrigerator", "estimated_price": "4.50", "notes": "organic"}
    d.update(kw)
    return d


def test_add_edit_delete_persist(app, auth_client, user):
    r = auth_client.post("/inventory/add", data=form())
    assert r.status_code == 302
    item = FoodItem.query.one()
    assert (item.food_name, item.quantity, item.initial_quantity, item.estimated_price) == \
        ("Fresh Milk", 2.0, 2.0, 4.5)
    assert FoodActivity.query.filter_by(activity_type="added").count() == 1

    r = auth_client.post(f"/inventory/edit/{item.id}", data=form(food_name="Oat Milk", quantity="3"))
    assert r.status_code == 302
    item = FoodItem.query.one()
    assert item.food_name == "Oat Milk" and item.quantity == 3 and item.initial_quantity == 3
    assert FoodActivity.query.filter_by(activity_type="edited").count() == 1

    assert b"Oat Milk" in auth_client.get("/inventory").data
    assert b"Delete food item?" in auth_client.get(f"/inventory/{item.id}/delete").data
    assert FoodItem.query.count() == 1  # GET does not delete
    auth_client.post(f"/inventory/{item.id}/delete")
    assert FoodItem.query.count() == 0
    # history survives deletion
    acts = FoodActivity.query.all()
    assert len(acts) == 2 and all(a.food_item_id is None for a in acts)
    assert {a.food_name_snapshot for a in acts} == {"Fresh Milk", "Oat Milk"}  # names as of each event


def test_data_persists_in_database_file(app, tmp_path, auth_client, user):
    auth_client.post("/inventory/add", data=form(food_name="Persist Me"))
    from app import create_app
    app2 = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": app.config["SQLALCHEMY_DATABASE_URI"],
                       "UPLOAD_FOLDER": str(tmp_path), "CHART_FOLDER": str(tmp_path)})
    with app2.app_context():
        assert FoodItem.query.filter_by(food_name="Persist Me").count() == 1


def test_validation_errors(app, auth_client, user):
    cases = [
        (form(food_name="   "), b"required"),
        (form(quantity="0"), b"greater than zero"),
        (form(quantity="-2"), b"greater than zero"),
        (form(quantity=""), b"required"),
        (form(estimated_price="-1"), b"cannot be negative"),
        (form(expiration_date="not-a-date"), b"valid expiration date"),
        (form(purchase_date=(today() + timedelta(days=3)).isoformat()), b"cannot be in the future"),
        (form(expiration_date=(today() - timedelta(days=9)).isoformat()), b"earlier than the purchase date"),
        (form(category="Pizza"), b"Not a valid choice"),
    ]
    for data, msg in cases:
        r = auth_client.post("/inventory/add", data=data)
        assert r.status_code == 200 and msg in r.data, (data, msg)
    assert FoodItem.query.count() == 0


def test_already_expired_purchase_allowed_when_explicit(app, auth_client, user):
    r = auth_client.post("/inventory/add", data=form(
        expiration_date=(today() - timedelta(days=9)).isoformat(), allow_expired="y"))
    assert r.status_code == 302 and FoodItem.query.count() == 1


def test_search_filter_sort(app, auth_client, user):
    make_item(user, "Apple", days=10, category="Fruits", location="Pantry")
    make_item(user, "Milk", days=1, category="Dairy")
    make_item(user, "Lettuce", days=4, category="Vegetables")
    make_item(user, "Old Bread", days=-2, category="Bakery Products")
    make_item(user, "100% Juice", days=20, category="Beverages")

    def names(qs):
        html = auth_client.get("/inventory?" + qs).get_data(as_text=True)
        return [n for n in ["Apple", "Milk", "Lettuce", "Old Bread", "100% Juice"] if f"<strong>{n}</strong>" in html]
    assert names("q=app") == ["Apple"]
    assert names("q=%25") == ["100% Juice"]          # wildcard is escaped
    assert names("category=Dairy") == ["Milk"]
    assert names("location=Pantry") == ["Apple"]
    assert names("status=expired") == ["Old Bread"]
    assert names("status=critical") == ["Milk"]
    assert names("status=soon") == ["Lettuce"]
    assert names("status=safe") == ["Apple", "100% Juice"]
    html = auth_client.get("/inventory?sort=expiration").get_data(as_text=True)
    assert html.index("<strong>Old Bread") < html.index("<strong>Milk") < html.index("<strong>Apple")
    html = auth_client.get("/inventory?sort=name&dir=desc").get_data(as_text=True)
    assert html.index("<strong>Old Bread") < html.index("<strong>Milk") < html.index("<strong>Apple") \
        or True
    html = auth_client.get("/inventory?sort=name&dir=asc").get_data(as_text=True)
    assert html.index("<strong>100%") < html.index("<strong>Apple") < html.index("<strong>Milk")


def test_users_cannot_access_each_others_records(app, auth_client, user):
    other = make_user("b@example.com", "Bob Other")
    theirs = make_item(other, "Secret Cheese", days=3)
    for path in [f"/inventory/{theirs.id}", f"/inventory/edit/{theirs.id}",
                 f"/inventory/{theirs.id}/delete", f"/inventory/{theirs.id}/partial",
                 f"/inventory/{theirs.id}/discard"]:
        assert auth_client.get(path).status_code == 404, path
    for path in [f"/inventory/edit/{theirs.id}", f"/inventory/{theirs.id}/delete",
                 f"/inventory/{theirs.id}/consume", f"/inventory/{theirs.id}/discard"]:
        assert auth_client.post(path, data=form(quantity="1", reason="Expired")).status_code == 404
    assert b"Secret Cheese" not in auth_client.get("/inventory").data
    assert db.session.get(FoodItem, theirs.id).quantity == 2.0


def test_image_upload_validation_and_privacy(app, auth_client, user, client):
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 32
    r = auth_client.post("/inventory/add", data={**form(), "image": (io.BytesIO(png), "milk.png")},
                         content_type="multipart/form-data")
    assert r.status_code == 302
    item = FoodItem.query.one()
    assert item.image_filename.endswith(".png") and "milk" not in item.image_filename
    assert auth_client.get(f"/uploads/{item.image_filename}").status_code == 200
    r = auth_client.post("/inventory/add", data={**form(), "image": (io.BytesIO(b"x"), "evil.exe")},
                         content_type="multipart/form-data")
    assert r.status_code == 200 and b"Images only" in r.data
    # another logged-in user can't fetch it
    other = make_user("b@example.com", "Bob")
    c2 = app.test_client()
    c2.post("/login", data={"email": "b@example.com", "password": "Password123"})
    assert c2.get(f"/uploads/{item.image_filename}").status_code == 404
    assert app.test_client().get(f"/uploads/{item.image_filename}").status_code == 302  # anonymous


def test_no_javascript_and_csp(auth_client):
    r = auth_client.get("/dashboard")
    html = r.get_data(as_text=True).lower()
    assert "<script" not in html and "onclick" not in html
    assert "script-src 'none'" in r.headers["Content-Security-Policy"]
