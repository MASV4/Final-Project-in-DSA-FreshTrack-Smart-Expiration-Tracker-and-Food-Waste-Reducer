"""SQLAlchemy models for FreshTrack."""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .user import User  # noqa: E402,F401
from .food import FoodItem  # noqa: E402,F401
from .activity import FoodActivity  # noqa: E402,F401
from .notification import Notification  # noqa: E402,F401
