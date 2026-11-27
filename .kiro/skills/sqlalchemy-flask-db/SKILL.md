# SQLAlchemy with Flask

## When to Use
Activate this skill when working with database models, queries, or migrations in this project.

## Project Models (in `models/`)
- `User` — accounts, hashed passwords (Flask-Login `UserMixin`)
- `FoodItem` — inventory items with expiry dates, quantity, category
- `Notification` — per-user expiration alerts (`is_read` flag)
- `Activity` — audit log / history of actions

## Key Conventions

### Always Filter by User
Every query on user-owned data must include `user_id=current_user.id`:
```python
# Correct
items = FoodItem.query.filter_by(user_id=current_user.id, is_active=True).all()

# Wrong — exposes all users' data
items = FoodItem.query.all()
```

### Session Management
- Use `db.session.add()` + `db.session.commit()` for inserts/updates
- Use `db.session.delete()` + `db.session.commit()` for deletes
- The 500 error handler in `app.py` calls `db.session.rollback()` automatically
- Never commit inside a loop — batch your changes then commit once

### Querying Patterns
```python
# Get one or 404
item = FoodItem.query.get_or_404(item_id)

# Filter + order
items = (FoodItem.query
         .filter_by(user_id=current_user.id)
         .order_by(FoodItem.expiry_date.asc())
         .all())

# SQLAlchemy 2.x style (also valid)
from sqlalchemy import select
stmt = select(FoodItem).where(FoodItem.user_id == current_user.id)
items = db.session.scalars(stmt).all()
```

### Migrations (Flask-Migrate / Alembic)
When you change a model:
```powershell
# Generate migration
.venv\Scripts\flask --app app db migrate -m "describe the change"

# Apply migration
.venv\Scripts\flask --app app db upgrade
```
Never edit the database schema manually — always go through migrations.

### Adding a New Model
1. Create the class in `models/` inheriting from `db.Model`
2. Add `__tablename__` explicitly
3. Import it in `models/__init__.py`
4. Run `flask db migrate` + `flask db upgrade`

### Relationships
```python
# One-to-many (User → FoodItem)
class User(db.Model):
    items = db.relationship("FoodItem", backref="owner", lazy="dynamic", cascade="all, delete-orphan")
```

### SQLite in Development
- Database file lives in `instance/` (created automatically)
- Foreign keys are enforced via the `PRAGMA foreign_keys=ON` hook in `app.py`
- Use `:memory:` URI in tests — never touch the dev database from tests

## Performance Tips
- Use `.lazy="dynamic"` on large relationships so they don't load eagerly
- Add `db.Index()` for columns you filter on frequently (e.g. `user_id`, `expiry_date`)
- Avoid N+1 queries — use `.join()` or `joinedload()` when fetching related data
