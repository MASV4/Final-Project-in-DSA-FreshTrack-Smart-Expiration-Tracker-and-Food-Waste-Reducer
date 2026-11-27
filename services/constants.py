"""Shared option lists used by forms, services and templates."""

# CATEGORY_ICONS previously held emoji; replaced with text initials in the
# thumb() macro. Kept as a dict mapping category → 2-char abbreviation for
# any future use (e.g. aria labels).
CATEGORY_ICONS = {
    "Fruits": "FR", "Vegetables": "VG", "Meat": "MT", "Seafood": "SF",
    "Dairy": "DY", "Beverages": "BV", "Frozen Foods": "FZ", "Canned Goods": "CN",
    "Grains and Rice": "GR", "Condiments": "CD", "Bakery Products": "BK", "Other": "OT",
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
