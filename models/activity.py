from datetime import datetime

from . import db


class FoodActivity(db.Model):
    """Immutable-ish log of everything that happens to food.

    Rows survive deletion of the inventory item (`food_item_id` becomes NULL and the
    `*_snapshot` columns keep the human-readable facts).
    """
    __tablename__ = "food_activity_history"
    __table_args__ = (
        db.Index("ix_activity_user_date", "user_id", "activity_date"),
        db.Index("ix_activity_user_type", "user_id", "activity_type"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    food_item_id = db.Column(db.Integer, db.ForeignKey("food_inventory.id"), nullable=True,
                             index=True)
    food_name_snapshot = db.Column(db.String(100), nullable=False)
    category_snapshot = db.Column(db.String(40))
    activity_type = db.Column(db.String(30), nullable=False)
    quantity = db.Column(db.Float, nullable=False, default=0.0)
    unit = db.Column(db.String(20))
    activity_date = db.Column(db.DateTime, nullable=False, default=datetime.now)
    reason = db.Column(db.String(255))
    estimated_value = db.Column(db.Float, nullable=False, default=0.0)
    # quantity / purchased quantity: a unit-independent "share of one item".
    item_fraction = db.Column(db.Float, nullable=False, default=0.0)
    # Consumption only: was the food eaten on/before its expiration date?
    before_expiry = db.Column(db.Boolean)
    is_sample = db.Column(db.Boolean, nullable=False, default=False)

    user = db.relationship("User", back_populates="activities")
    food_item = db.relationship("FoodItem", back_populates="activities")
