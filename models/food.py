from datetime import datetime

from . import db


class FoodItem(db.Model):
    __tablename__ = "food_inventory"
    __table_args__ = (
        db.Index("ix_food_user_expiry", "user_id", "expiration_date"),
        db.Index("ix_food_user_category", "user_id", "category"),
        db.Index("ix_food_user_completed", "user_id", "is_completed"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    food_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(40), nullable=False)
    quantity = db.Column(db.Float, nullable=False)           # quantity still available
    initial_quantity = db.Column(db.Float, nullable=False)   # quantity bought / recorded
    unit = db.Column(db.String(20), nullable=False)
    purchase_date = db.Column(db.Date, nullable=False)
    expiration_date = db.Column(db.Date, nullable=False)
    storage_location = db.Column(db.String(40), nullable=False)
    # Total estimated price paid for `initial_quantity`.
    estimated_price = db.Column(db.Float, nullable=False, default=0.0)
    image_filename = db.Column(db.String(120))
    notes = db.Column(db.String(500))
    is_completed = db.Column(db.Boolean, nullable=False, default=False)
    is_sample = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.now,
                           onupdate=datetime.now)

    owner = db.relationship("User", back_populates="foods")
    activities = db.relationship("FoodActivity", back_populates="food_item",
                                 passive_deletes=False)

    # ---- derived values -------------------------------------------------
    @property
    def status(self):
        from services.expiration_monitor import classify
        return classify(self.expiration_date)

    @property
    def days_left(self) -> int:
        return self.status.days_left

    @property
    def unit_price(self) -> float:
        """Estimated price of ONE unit (total price / purchased quantity)."""
        if not self.initial_quantity:
            return 0.0
        return (self.estimated_price or 0.0) / self.initial_quantity

    @property
    def remaining_value(self) -> float:
        return round(self.unit_price * (self.quantity or 0), 2)

    @property
    def is_active(self) -> bool:
        return (not self.is_completed) and (self.quantity or 0) > 0

    @property
    def icon(self) -> str:
        """Two-letter abbreviation for this category (used as text thumbnail fallback)."""
        from services.constants import CATEGORY_ICONS
        return CATEGORY_ICONS.get(self.category, "OT")

    def __repr__(self):
        return f"<FoodItem {self.food_name} x{self.quantity}>"
