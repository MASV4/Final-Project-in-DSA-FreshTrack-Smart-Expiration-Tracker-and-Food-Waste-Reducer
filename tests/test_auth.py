from conftest import login, make_user
from models import User, db


def test_register_hashes_password_and_redirects(app, client):
    r = client.post("/register", data={"full_name": "Bob Builder", "email": "Bob@Example.com",
                                       "password": "Secret123", "confirm_password": "Secret123"})
    assert r.status_code == 302 and "/login" in r.headers["Location"]
    with app.app_context():
        u = User.query.filter_by(email="bob@example.com").one()
        assert u.password_hash != "Secret123" and u.check_password("Secret123")


def test_register_rejects_duplicate_email_and_mismatch(app, client):
    with app.app_context():
        make_user()
    r = client.post("/register", data={"full_name": "X Y", "email": "a@example.com",
                                       "password": "Secret123", "confirm_password": "Secret123"})
    assert b"already registered" in r.data
    r = client.post("/register", data={"full_name": "X Y", "email": "z@example.com",
                                       "password": "Secret123", "confirm_password": "Nope1234"})
    assert b"do not match" in r.data
    r = client.post("/register", data={"full_name": "", "email": "bad", "password": "short",
                                       "confirm_password": ""})
    assert r.status_code == 200 and b"required" in r.data.lower()


def test_login_logout(app, client, user):
    r = login(client)
    assert b"Dashboard" in r.data
    assert client.get("/dashboard").status_code == 200
    client.post("/logout")
    assert client.get("/dashboard").status_code == 302


def test_invalid_credentials(app, client, user):
    r = login(client, password="wrongpass1")
    assert b"Invalid email or password" in r.data
    r = login(client, email="nobody@example.com")
    assert b"Invalid email or password" in r.data


def test_protected_routes_redirect_to_login(client):
    for path in ["/dashboard", "/inventory", "/inventory/add", "/consume-first", "/alerts",
                 "/analytics", "/history", "/recommendations", "/reports", "/settings"]:
        r = client.get(path)
        assert r.status_code == 302 and "/login" in r.headers["Location"], path


def test_open_redirect_blocked(app, client, user):
    r = client.post("/login?next=https://evil.example", data={
        "email": "a@example.com", "password": "Password123"})
    assert r.headers["Location"].endswith("/dashboard")
    r = client.post("/logout")
    r = client.post("/login?next=/inventory", data={"email": "a@example.com",
                                                   "password": "Password123"})
    assert r.headers["Location"].endswith("/inventory")


def test_password_reset_flow(app, client, user):
    r = client.post("/forgot-password", data={"email": "a@example.com"})
    html = r.get_data(as_text=True)
    assert "/reset-password/" in html
    token = html.split("/reset-password/")[1].split('"')[0]
    r = client.post(f"/reset-password/{token}", data={"password": "Newpass123",
                                                      "confirm_password": "Newpass123"})
    assert r.status_code == 302
    assert b"Dashboard" in login(client, password="Newpass123").data
    client.post("/logout")
    # single use: the same token no longer works
    r = client.get(f"/reset-password/{token}")
    assert r.status_code == 302
    assert client.get("/reset-password/garbage").status_code == 302


def test_csrf_enabled_by_default(tmp_path):
    from app import create_app
    a = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'c.db'}",
                    "UPLOAD_FOLDER": str(tmp_path), "CHART_FOLDER": str(tmp_path)})
    r = a.test_client().post("/login", data={"email": "a@b.co", "password": "x"})
    assert r.status_code == 400
