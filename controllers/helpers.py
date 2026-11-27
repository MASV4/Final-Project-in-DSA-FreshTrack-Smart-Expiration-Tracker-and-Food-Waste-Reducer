from datetime import date
from urllib.parse import urlparse

from flask import abort
from flask_login import current_user

from models import FoodItem, db


def is_safe_redirect(target: str) -> bool:
    if not target:
        return False
    p = urlparse(target)
    return not p.scheme and not p.netloc and target.startswith("/") and not target.startswith("//")


def get_owned_item_or_404(item_id: int) -> FoodItem:
    """Fetch an inventory record that belongs to the logged-in user, else 404."""
    item = db.session.get(FoodItem, item_id)
    if item is None or item.user_id != current_user.id:
        abort(404)
    return item


def parse_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None
