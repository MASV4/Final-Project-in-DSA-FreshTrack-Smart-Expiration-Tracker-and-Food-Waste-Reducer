"""Shared option lists used by forms, services and templates."""

CATEGORY_ICONS = {
    "Fruits": "🍎", "Vegetables": "🥬", "Meat": "🍗", "Seafood": "🐟",
    "Dairy": "🥛", "Beverages": "🧃", "Frozen Foods": "🧊", "Canned Goods": "🥫",
    "Grains and Rice": "🍚", "Condiments": "🧂", "Bakery Products": "🍞", "Other": "🍽️",
}
CATEGORIES = list(CATEGORY_ICONS)

UNITS = ["Pieces", "Kilograms", "Grams", "Liters", "Milliliters", "Packs", "Bottles",
         "Boxes", "Cans", "Other"]
LOCATIONS = ["Refrigerator", "Freezer", "Pantry", "Kitchen Cabinet", "Other"]
DISPOSAL_REASONS = ["Expired", "Spoiled", "Excess Food", "Damaged", "Other"]

# Activity types stored in food_activity_history.activity_type
ACTIVITY_LABELS = {
    "added": "Added",
    "edited": "Edited",
    "consumed": "Consumed",
    "partially_consumed": "Partially consumed",
    "discarded": "Discarded",
    "expired": "Expired",
    "notification": "Notification",
}
CONSUMPTION_TYPES = ("consumed", "partially_consumed")
