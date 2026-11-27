from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required

from forms import DiscardForm, PartialConsumeForm
from services import consumption_service as svc
from services.consumption_service import ConsumptionError
from services.expiration_monitor import classify

from .helpers import get_owned_item_or_404, is_safe_redirect

bp = Blueprint("consumption", __name__)


def _back(default_endpoint="inventory.list_items", **kw):
    nxt = request.form.get("next") or request.args.get("next")
    return redirect(nxt if is_safe_redirect(nxt) else url_for(default_endpoint, **kw))


@bp.route("/inventory/<int:item_id>/consume", methods=["POST"])
@login_required
def consume(item_id):
    """One-click 'Mark as Consumed': consumes everything that is left."""
    item = get_owned_item_or_404(item_id)
    try:
        a = svc.consume(item)
        flash(f"Marked “{a.food_name_snapshot}” as consumed ({a.quantity:g} {a.unit.lower()}). "
              + ("Nice, that is food saved!" if a.before_expiry else
                 "It was past its date, so it is not counted as money saved."), "success")
    except ConsumptionError as e:
        flash(str(e), "error")
    return _back("expiration.consume_first")


@bp.route("/inventory/<int:item_id>/partial", methods=["GET", "POST"])
@login_required
def partial(item_id):
    item = get_owned_item_or_404(item_id)
    form = PartialConsumeForm()
    if form.validate_on_submit():
        try:
            a = svc.consume(item, form.quantity.data)
            left = item.quantity
            flash(f"Recorded {a.quantity:g} {a.unit.lower()} of “{item.food_name}” consumed. "
                  + (f"{left:g} {item.unit.lower()} left." if left else "Nothing left, so the "
                     "item was completed."), "success")
            return _back("inventory.view", item_id=item.id)
        except ConsumptionError as e:
            form.quantity.errors.append(str(e))
    return render_template("consume_form.html", item=item, form=form, mode="partial",
                           status=classify(item.expiration_date))


@bp.route("/inventory/<int:item_id>/discard", methods=["GET", "POST"])
@login_required
def discard(item_id):
    item = get_owned_item_or_404(item_id)
    form = DiscardForm()
    if request.method == "GET":
        form.quantity.data = item.quantity
        form.reason.data = "Expired" if item.status.is_expired else "Spoiled"
    if form.validate_on_submit():
        try:
            a = svc.discard(item, form.quantity.data, form.reason.data)
            flash(f"Recorded {a.quantity:g} {a.unit.lower()} of “{item.food_name}” as discarded "
                  f"({a.reason}). Estimated loss: {a.estimated_value:,.2f}.", "success")
            return _back("inventory.list_items")
        except ConsumptionError as e:
            form.quantity.errors.append(str(e))
    return render_template("consume_form.html", item=item, form=form, mode="discard",
                           status=classify(item.expiration_date))
