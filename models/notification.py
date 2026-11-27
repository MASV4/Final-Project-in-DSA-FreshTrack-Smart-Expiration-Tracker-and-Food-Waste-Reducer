from datetime import datetime

from . import db

TITLES = {
    "expired": "Food has expired",
    "expires_today": "Food expires today",
    "expiring_soon": "Food expiring soon",
}


class Notification(db.Model):
    __tablename__ = "notifications"
    __table_args__ = (
        db.Index("ix_notif_user_read", "user_id", "is_read"),
        # One notification per user/item/type/expiration date => no duplicates.
        db.UniqueConstraint("user_id", "food_item_id", "notification_type",
                            "expiration_date", name="uq_notification_period"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    food_item_id = db.Column(db.Integer, db.ForeignKey("food_inventory.id"), nullable=True,
                             index=True)
    food_name = db.Column(db.String(100), nullable=False)
    notification_type = db.Column(db.String(30), nullable=False)
    expiration_date = db.Column(db.Date, nullable=False)
    message = db.Column(db.String(300), nullable=False)
    is_read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.now)

    user = db.relationship("User", back_populates="notifications")
    food_item = db.relationship("FoodItem")

    @property
    def title(self) -> str:
        return TITLES.get(self.notification_type, "Notification")

    @property
    def css(self) -> str:
        return {"expired": "expired", "expires_today": "critical",
                "expiring_soon": "soon"}.get(self.notification_type, "safe")
