"""Undo the most recent consume/discard using a LIFO stack (linked-list based)."""
from models import FoodActivity, FoodItem, db

from .constants import CONSUMPTION_TYPES
from .dsa import LinkedStack


class UndoError(ValueError):
    pass


def build_stack(user_id: int) -> LinkedStack:
    """Push the user's consume/discard activities oldest -> newest, so the top is the latest."""
    stack = LinkedStack()
    rows = (FoodActivity.query.filter(
        FoodActivity.user_id == user_id,
        FoodActivity.activity_type.in_(CONSUMPTION_TYPES + ("discarded",)))
        .order_by(FoodActivity.activity_date.asc(), FoodActivity.id.asc()).all())
    for r in rows:
        stack.push(r)
    return stack


def last_action(user_id: int):
    stack = build_stack(user_id)
    return None if stack.is_empty() else stack.peek()


def undo_last(user_id: int) -> FoodActivity:
    stack = build_stack(user_id)
    if stack.is_empty():
        raise UndoError("There is nothing to undo.")
    act = stack.pop()
    item = db.session.get(FoodItem, act.food_item_id) if act.food_item_id else None
    if item is None or item.user_id != user_id:
        raise UndoError(f"Cannot undo: \u201c{act.food_name_snapshot}\u201d was deleted from your inventory.")
    try:
        item.quantity = round(item.quantity + act.quantity, 3)
        item.is_completed = False
        db.session.delete(act)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return act
