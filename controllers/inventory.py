import os
import uuid

from flask import (Blueprint, abort, current_app, flash, redirect, render_template, request,
                   send_from_directory, url_for)
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename

from forms import FoodForm
from models import FoodActivity, FoodItem, Notification, db
from services.constants import CATEGORIES, LOCATIONS
from services.expiration_monitor import now, status_date_bounds
from services.inventory_index import build_name_index, norm, sorted_by_name

from .helpers import get_owned_item_or_404

bp = Blueprint("inventory", __name__)

SORTS = {
    "expiration": FoodItem.expiration_date,
    "purchase": FoodItem.purchase_date,
    "name": FoodItem.food_name,
    "category": FoodItem.category,
}
STATUS_FILTERS = ["expired", "critical", "soon", "upcoming", "safe"]


def _save_image(file_storage):
    """Store an uploaded image under a random name; returns the filename or None."""
    if not file_storage or not file_storage.filename:
        return None
    ext = secure_filename(file_storage.filename).rsplit(".", 1)[-1].lower()
    if ext not in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]:
        return None
    name = f"{uuid.uuid4().hex}.{ext}"
    file_storage.save(os.path.join(current_app.config["UPLOAD_FOLDER"], name))
    return name


def _delete_image(filename):
    if filename:
        try:
            os.remove(os.path.join(current_app.config["UPLOAD_FOLDER"], os.path.basename(filename)))
        except OSError:
            pass


@bp.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename):
    """Serve an image only to the user who owns the item it belongs to."""
    owned = FoodItem.query.filter_by(user_id=current_user.id, image_filename=filename).first()
    if not owned:
        abort(404)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)


@bp.route("/inventory")
@login_required
def list_items():
    q = FoodItem.query.filter_by(user_id=current_user.id)
    show = request.args.get("show", "active")
    if show == "active":
        q = q.filter(FoodItem.is_completed.is_(False))
    elif show == "completed":
        q = q.filter(FoodItem.is_completed.is_(True))

    search = request.args.get("q", "").strip()
    if search:
        esc = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        q = q.filter(FoodItem.food_name.ilike(f"%{esc}%", escape="\\"))
    category = request.args.get("category", "")
    if category in CATEGORIES:
        q = q.filter(FoodItem.category == category)
    location = request.args.get("location", "")
    if location in LOCATIONS:
        q = q.filter(FoodItem.storage_location == location)
    status = request.args.get("status", "")
    if status in STATUS_FILTERS:
        lo, hi = status_date_bounds(status)
        if lo:
            q = q.filter(FoodItem.expiration_date >= lo)
        if hi:
            q = q.filter(FoodItem.expiration_date <= hi)

    sort = request.args.get("sort", "expiration")
    sort = sort if sort in SORTS else "expiration"
    direction = request.args.get("dir", "asc")
    col = SORTS[sort]
    order = col.desc() if direction == "desc" else col.asc()
    if sort == "name":
        # Name ordering comes from an in-order traversal of the AVL name index.
        items = sorted_by_name(q.all(), descending=(direction == "desc"))
    else:
        items = q.order_by(order, FoodItem.food_name.asc(), FoodItem.id.asc()).all()
    return render_template(
        "inventory.html", items=items, categories=CATEGORIES, locations=LOCATIONS,
        statuses=STATUS_FILTERS, f={"q": search, "category": category, "location": location,
                                   "status": status, "sort": sort, "dir": direction,
                                   "show": show},
        filtered=bool(search or category or location or status))


def _apply_form(item: FoodItem, form: FoodForm):
    item.food_name = form.food_name.data
    item.category = form.category.data
    item.unit = form.unit.data
    item.purchase_date = form.purchase_date.data
    item.expiration_date = form.expiration_date.data
    item.storage_location = form.storage_location.data
    item.estimated_price = round(form.estimated_price.data or 0.0, 2)
    item.notes = form.notes.data or None


@bp.route("/inventory/add", methods=["GET", "POST"])
@login_required
def add():
    form = FoodForm()
    if form.validate_on_submit():
        item = FoodItem(user_id=current_user.id, quantity=round(form.quantity.data, 3),
                        initial_quantity=round(form.quantity.data, 3))
        _apply_form(item, form)
        item.image_filename = _save_image(form.image.data)
        try:
            db.session.add(item)
            db.session.flush()
            db.session.add(FoodActivity(
                user_id=current_user.id, food_item_id=item.id,
                food_name_snapshot=item.food_name, category_snapshot=item.category,
                activity_type="added", quantity=item.quantity, unit=item.unit,
                activity_date=now(), reason="Added to inventory",
                estimated_value=item.estimated_price))
            db.session.commit()
        except Exception:
            db.session.rollback()
            _delete_image(item.image_filename)
            raise
        flash(f"“{item.food_name}” was added to your inventory.", "success")
        # AVL lookup (O(log n)): warn if the same food is already in stock.
        stock = FoodItem.query.filter_by(user_id=current_user.id, is_completed=False).all()
        others = [i for i in build_name_index(stock).search(norm(item.food_name)) if i.id != item.id]
        if others:
            flash(f"Heads up: you already had {sum(i.quantity for i in others):g} "
                  f"{others[0].unit.lower()} of {item.food_name} in stock.", "info")
        return redirect(url_for("inventory.list_items"))
    return render_template("add_food.html", form=form)


@bp.route("/inventory/<int:item_id>")
@login_required
def view(item_id):
    item = get_owned_item_or_404(item_id)
    history = (FoodActivity.query.filter_by(user_id=current_user.id, food_item_id=item.id)
               .order_by(FoodActivity.activity_date.desc(), FoodActivity.id.desc()).all())
    return render_template("item_detail.html", item=item, history=history)


@bp.route("/inventory/edit/<int:item_id>", methods=["GET", "POST"])
@login_required
def edit(item_id):
    item = get_owned_item_or_404(item_id)
    form = FoodForm(obj=item if request.method == "GET" else None)
    if request.method == "GET":
        form.allow_expired.data = item.expiration_date < item.purchase_date
    if form.validate_on_submit():
        changes = []
        for label, old, new in (
                ("name", item.food_name, form.food_name.data),
                ("category", item.category, form.category.data),
                ("quantity", item.quantity, round(form.quantity.data, 3)),
                ("unit", item.unit, form.unit.data),
                ("expiration date", item.expiration_date, form.expiration_date.data),
                ("storage", item.storage_location, form.storage_location.data),
                ("price", item.estimated_price, round(form.estimated_price.data or 0.0, 2))):
            if old != new:
                changes.append(f"{label}: {old} → {new}")
        old_image = item.image_filename
        new_image = _save_image(form.image.data)
        try:
            _apply_form(item, form)
            item.quantity = round(form.quantity.data, 3)
            item.initial_quantity = max(item.initial_quantity, item.quantity)
            item.is_completed = False
            if new_image:
                item.image_filename = new_image
            elif form.remove_image.data:
                item.image_filename = None
            db.session.add(FoodActivity(
                user_id=current_user.id, food_item_id=item.id,
                food_name_snapshot=item.food_name, category_snapshot=item.category,
                activity_type="edited", quantity=item.quantity, unit=item.unit,
                activity_date=now(), reason="; ".join(changes) or "No field changed",
                estimated_value=item.remaining_value, is_sample=item.is_sample))
            db.session.commit()
        except Exception:
            db.session.rollback()
            _delete_image(new_image)
            raise
        if old_image and old_image != item.image_filename:
            _delete_image(old_image)
        flash("Food item updated.", "success")
        return redirect(url_for("inventory.view", item_id=item.id))
    return render_template("edit_food.html", form=form, item=item)


@bp.route("/inventory/<int:item_id>/delete", methods=["GET", "POST"])
@login_required
def delete(item_id):
    item = get_owned_item_or_404(item_id)
    if request.method == "POST":
        name, image = item.food_name, item.image_filename
        try:
            # History is preserved: rows keep their snapshot but lose the live link.
            FoodActivity.query.filter_by(food_item_id=item.id).update(
                {"food_item_id": None}, synchronize_session=False)
            Notification.query.filter_by(food_item_id=item.id).update(
                {"food_item_id": None}, synchronize_session=False)
            db.session.delete(item)
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        _delete_image(image)
        flash(f"“{name}” was deleted. Its history was kept.", "success")
        return redirect(url_for("inventory.list_items"))
    return render_template(
        "confirm.html", title="Delete food item?",
        message=f"“{item.food_name}” will be removed from your inventory. Its activity history "
                "stays in Food History. If you ate or threw it away, use “Consumed” or "
                "“Discard” instead so your analytics stay accurate.",
        confirm_label="Yes, delete it", danger=True,
        action=url_for("inventory.delete", item_id=item.id),
        cancel=url_for("inventory.view", item_id=item.id))
