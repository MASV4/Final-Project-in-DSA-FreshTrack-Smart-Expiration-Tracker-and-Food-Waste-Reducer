import os
import sys
from datetime import timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["FRESHTRACK_TODAY"] = "2026-11-12"  # fixed "today" => deterministic tests

from app import create_app  # noqa: E402
from models import FoodItem, User, db  # noqa: E402
from services.expiration_monitor import today  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    app = create_app({
        "TESTING": True, "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"), "CHART_FOLDER": str(tmp_path / "charts"),
    })
    # The `user` fixture keeps one app context open, which would make every request share
    # flask.g (and therefore the logged-in user). Reset the cached login before each request
    # so separate test clients behave like separate browsers.
    from flask import g
    app.before_request_funcs.setdefault(None, []).insert(
        0, lambda: g.pop("_login_user", None) and None)
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def make_user(email="a@example.com", name="Alice Tester", password="Password123"):
    u = User(full_name=name, email=email)
    u.set_password(password)
    db.session.add(u)
    db.session.commit()
    return u


def login(client, email="a@example.com", password="Password123"):
    return client.post("/login", data={"email": email, "password": password},
                       follow_redirects=True)


def make_item(user, name="Milk", days=3, qty=2.0, price=10.0, category="Dairy", unit="Liters",
              completed=False, location="Refrigerator", sample=False):
    item = FoodItem(user_id=user.id, food_name=name, category=category, quantity=qty,
                    initial_quantity=qty, unit=unit,
                    purchase_date=today() - timedelta(days=2),
                    expiration_date=today() + timedelta(days=days),
                    storage_location=location, estimated_price=price,
                    is_completed=completed, is_sample=sample)
    db.session.add(item)
    db.session.commit()
    return item


@pytest.fixture()
def user(app):
    with app.app_context():
        u = make_user()
        yield u


@pytest.fixture()
def auth_client(app, client, user):
    login(client)
    return client
