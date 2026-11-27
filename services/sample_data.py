"""Demo / sample data. Every row is flagged ``is_sample=True`` so it is always clearly
distinguishable from real records and can be removed without touching real data."""
from datetime import datetime, time, timedelta

from models import FoodActivity, FoodItem, Notification, db

from .expiration_monitor import today

# name, category, qty, unit, bought N days ago, expires in N days, location, total price
ACTIVE = [
    ("Fresh Milk", "Dairy", 1, "Liters", 5, 1, "Refrigerator", 2.50),
    ("Chicken Breast", "Meat", 1.5, "Kilograms", 2, 2, "Refrigerator", 8.90),
    ("Lettuce", "Vegetables", 2, "Pieces", 3, 4, "Refrigerator", 3.00),
    ("Eggs", "Dairy", 12, "Pieces", 4, 5, "Refrigerator", 3.60),
    ("Yogurt", "Dairy", 4, "Packs", 6, 6, "Refrigerator", 5.20),
    ("Apples", "Fruits", 8, "Pieces", 5, 7, "Refrigerator", 4.80),
    ("Frozen Beef", "Frozen Foods", 2, "Kilograms", 10, 23, "Freezer", 18.00),
    ("Rice", "Grains and Rice", 5, "Kilograms", 12, 300, "Pantry", 9.50),
    ("Canned Tuna", "Canned Goods", 6, "Cans", 20, 420, "Kitchen Cabinet", 8.40),
    ("Tomatoes", "Vegetables", 6, "Pieces", 9, -1, "Refrigerator", 2.40),  # expired
]

# Finished items with history: name, cat, qty, unit, price, bought N days ago,
# expired N days ago (negative = in future), [(days_ago, kind, qty, reason)]
HISTORY = [
    ("Bananas", "Fruits", 6, "Pieces", 2.40, 42, 33, [(35, "consumed", 6, None)]),
    ("Bread Loaf", "Bakery Products", 1, "Pieces", 2.20, 28, 20, [(22, "consumed", 1, None)]),
    ("Orange Juice", "Beverages", 1, "Liters", 3.20, 26, 14,
     [(21, "partial", 0.5, None), (17, "consumed", 0.5, None)]),
    ("Spinach", "Vegetables", 1, "Packs", 2.00, 20, 11, [(10, "discarded", 1, "Spoiled")]),
    ("Salmon Fillet", "Seafood", 0.5, "Kilograms", 7.50, 14, 7, [(6, "discarded", 0.5, "Expired")]),
    ("Cheddar Cheese", "Dairy", 0.4, "Kilograms", 5.60, 12, -10, [(3, "consumed", 0.4, None)]),
    ("Strawberries", "Fruits", 1, "Packs", 4.00, 9, 3, [(5, "consumed", 0.75, None),
                                                          (2, "discarded", 0.25, "Spoiled")]),
]


def has_sample(user_id: int) -> bool:
    return db.session.query(FoodItem.id).filter_by(user_id=user_id, is_sample=True).first() is not None


def _ts(d, hour=18):
    return datetime.combine(d, time(hour, 0))


def load_sample(user) -> bool:
    """Insert the demo records. Returns False if sample data is already present."""
    if has_sample(user.id):
        return False
    t = today()

    def activity(item, kind, qty, when, reason=None, before=None):
        frac = qty / item.initial_quantity if item.initial_quantity else 0
        db.session.add(FoodActivity(
            user_id=user.id, food_item=item, food_name_snapshot=item.food_name,
            category_snapshot=item.category, activity_type=kind, quantity=qty,
            unit=item.unit, activity_date=when, reason=reason,
            estimated_value=round(item.unit_price * qty, 2),
            item_fraction=frac if kind != "added" else 0.0,
            before_expiry=before, is_sample=True))

    try:
        for name, cat, qty, unit, bought, exp, loc, price in ACTIVE:
            item = FoodItem(user_id=user.id, food_name=name, category=cat, quantity=qty,
                            initial_quantity=qty, unit=unit,
                            purchase_date=t - timedelta(days=bought),
                            expiration_date=t + timedelta(days=exp), storage_location=loc,
                            estimated_price=price, notes="Sample data", is_sample=True)
            db.session.add(item)
            activity(item, "added", qty, _ts(item.purchase_date, 10), "Sample data")

        for name, cat, qty, unit, price, bought, expired_ago, events in HISTORY:
            item = FoodItem(user_id=user.id, food_name=name, category=cat, quantity=0,
                            initial_quantity=qty, unit=unit,
                            purchase_date=t - timedelta(days=bought),
                            expiration_date=t - timedelta(days=expired_ago),
                            storage_location="Refrigerator", estimated_price=price,
                            notes="Sample data", is_sample=True, is_completed=True)
            db.session.add(item)
            activity(item, "added", qty, _ts(item.purchase_date, 10), "Sample data")
            for days_ago, kind, q, reason in events:
                when = t - timedelta(days=days_ago)
                if kind == "discarded":
                    activity(item, "discarded", q, _ts(when), reason)
                else:
                    activity(item, "consumed" if kind == "consumed" else "partially_consumed",
                             q, _ts(when), "Eaten before expiration",
                             before=when <= item.expiration_date)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return True


def remove_sample(user) -> int:
    """Delete only sample rows. Returns number of inventory records removed."""
    ids = [i for (i,) in db.session.query(FoodItem.id).filter_by(user_id=user.id, is_sample=True)]
    try:
        if ids:
            Notification.query.filter(Notification.food_item_id.in_(ids)).delete(
                synchronize_session=False)
        FoodActivity.query.filter_by(user_id=user.id, is_sample=True).delete(
            synchronize_session=False)
        n = FoodItem.query.filter_by(user_id=user.id, is_sample=True).delete(
            synchronize_session=False)
        db.session.commit()
        return n
    except Exception:
        db.session.rollback()
        raise


def reset_all(user) -> None:
    """Delete ALL of the user's inventory, history and notifications (not the account)."""
    try:
        Notification.query.filter_by(user_id=user.id).delete(synchronize_session=False)
        FoodActivity.query.filter_by(user_id=user.id).delete(synchronize_session=False)
        FoodItem.query.filter_by(user_id=user.id).delete(synchronize_session=False)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
