# Python Testing with pytest

## When to Use
Activate this skill when writing, running, or fixing tests for this Flask project.

## Setup
- Test runner: `pytest` (already in `requirements.txt`)
- Run tests: `.venv\Scripts\pytest` (from the `FreshTrack` folder)
- Run single file: `.venv\Scripts\pytest tests/test_auth.py`
- Run with output: `.venv\Scripts\pytest -v`

## Flask Testing Conventions

### Test Configuration
Always create an isolated in-memory SQLite database for tests — never test against the real `instance/` database:

```python
import pytest
from app import create_app

@pytest.fixture
def app():
    app = create_app({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False,  # disable CSRF in tests
        "SECRET_KEY": "test-secret",
    })
    with app.app_context():
        from models import db
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()
```

### Authentication in Tests
Use Flask's test client session to simulate a logged-in user:

```python
from flask_login import login_user

def login(client, email, password):
    return client.post("/auth/login", data={
        "email": email,
        "password": password,
    }, follow_redirects=True)
```

### What to Test
- **Routes**: status codes, redirects, template rendering
- **Auth**: login required redirects, correct user isolation
- **Forms**: valid submission succeeds, invalid data shows errors
- **Services**: pure Python functions in `services/` are easiest to unit test
- **DSA modules**: `services/dsa/` functions are pure — test with direct inputs

### Assertions
```python
assert response.status_code == 200
assert b"Expected text" in response.data
assert response.headers["Location"] == "/dashboard"
```

### File Structure
```
tests/
  conftest.py        # shared fixtures (app, client, logged-in user)
  test_auth.py
  test_inventory.py
  test_services.py
  test_dsa.py
```

## Tips
- Use `follow_redirects=True` when testing POST routes that redirect
- Reset DB state between tests with the `app` fixture scope
- Test edge cases: expired items, zero quantity, missing fields
- The DSA modules (`avl_tree.py`, `min_heap.py`, `sorting.py`, etc.) are pure Python — test them without Flask context
