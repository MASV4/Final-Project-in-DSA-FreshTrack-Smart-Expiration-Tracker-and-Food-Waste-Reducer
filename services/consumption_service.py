"""Inventory/activity updates that must succeed or fail together (one transaction)."""
from models import FoodActivity, FoodItem, db

from .constants import DISPOSAL_REASONS
from .expiration_monitor import now, today

EPS = 1e-6


class ConsumptionError(ValueError):
    """Raised for invalid quantities / states; message is safe to show to the user."""


def _validate_qty(item: FoodItem, qty, verb: str) -> float:
    if item.is_completed or item.quantity <= EPS:
        raise ConsumptionError("This item is already completed.")
    try:
        qty = round(float(qty), 3)
    except (TypeError, ValueError):
        raise ConsumptionError("Quantity must be a number.")
    if qty <= 0:
        raise ConsumptionError("Quantity must be greater than zero.")
    if qty > item.quantity + EPS:
        raise ConsumptionError(
            f"You cannot {verb} more than the {item.quantity:g} {item.unit.lower()} available.")
    return min(qty, item.quantity)


def _apply(item: FoodItem, qty: float):
    item.quantity = round(item.quantity - qty, 3)
    if item.quantity <= EPS:
        item.quantity = 0.0
        item.is_completed = True  # keep the record + history, just retire it


def consume(item: FoodItem, qty=None) -> FoodActivity:
    """Consume `qty` (default: everything left). Returns the activity row."""
    qty = _validate_qty(item, item.quantity if qty is None else qty, "consume")
    full = abs(qty - item.quantity) <= EPS
    try:
        activity = FoodActivity(
            user_id=item.user_id, food_item_id=item.id,
            food_name_snapshot=item.food_name, category_snapshot=item.category,
            activity_type="consumed" if full else "partially_consumed",
            quantity=qty, unit=item.unit, activity_date=now(),
            reason="Eaten before expiration" if today() <= item.expiration_date
            else "Consumed after the printed expiration date",
            estimated_value=round(item.unit_price * qty, 2),
            item_fraction=qty / item.initial_quantity if item.initial_quantity else 0.0,
            before_expiry=today() <= item.expiration_date, is_sample=item.is_sample)
        db.session.add(activity)
        _apply(item, qty)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return activity


def discard(item: FoodItem, qty=None, reason: str = "Expired") -> FoodActivity:
    if reason not in DISPOSAL_REASONS:
        raise ConsumptionError("Please choose a valid disposal reason.")
    qty = _validate_qty(item, item.quantity if qty is None else qty, "discard")
    try:
        activity = FoodActivity(
            user_id=item.user_id, food_item_id=item.id,
            food_name_snapshot=item.food_name, category_snapshot=item.category,
            activity_type="discarded", quantity=qty, unit=item.unit, activity_date=now(),
            reason=reason, estimated_value=round(item.unit_price * qty, 2),
            item_fraction=qty / item.initial_quantity if item.initial_quantity else 0.0,
            before_expiry=None, is_sample=item.is_sample)
        db.session.add(activity)
        _apply(item, qty)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return activity
