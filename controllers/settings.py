from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, logout_user

from forms import PasswordForm, PreferencesForm, ProfileForm
from models import FoodItem, db
from services import sample_data

from .helpers import is_safe_redirect

bp = Blueprint("settings", __name__)


def _forms():
    return (ProfileForm(prefix="profile", obj=current_user),
            PasswordForm(prefix="pw"),
            PreferencesForm(prefix="pref", obj=current_user))


def _render(profile=None, password=None, prefs=None):
    p, pw, pr = _forms()
    sample_count = FoodItem.query.filter_by(user_id=current_user.id, is_sample=True).count()
    return render_template("settings.html", profile_form=profile or p, password_form=password or pw,
                           pref_form=prefs or pr, sample_count=sample_count)


@bp.route("/settings")
@login_required
def index():
    return _render()


@bp.route("/settings/profile", methods=["POST"])
@login_required
def update_profile():
    form = ProfileForm(prefix="profile")
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("settings.index"))
    return _render(profile=form)


@bp.route("/settings/password", methods=["POST"])
@login_required
def change_password():
    form = PasswordForm(prefix="pw")
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            form.current_password.errors.append("Current password is incorrect.")
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash("Password changed.", "success")
            return redirect(url_for("settings.index"))
    return _render(password=form)


@bp.route("/settings/preferences", methods=["POST"])
@login_required
def update_preferences():
    form = PreferencesForm(prefix="pref")
    if form.validate_on_submit():
        current_user.notifications_enabled = form.notifications_enabled.data
        current_user.alert_days = form.alert_days.data
        db.session.commit()
        flash("Notification preferences saved.", "success")
        return redirect(url_for("settings.index"))
    return _render(prefs=form)


@bp.route("/settings/sample/load", methods=["POST"])
@login_required
def load_sample():
    if sample_data.load_sample(current_user):
        flash("Sample data loaded. Sample records are marked with a “Sample” tag.", "success")
    else:
        flash("Sample data is already loaded.", "info")
    nxt = request.form.get("next")
    return redirect(nxt if is_safe_redirect(nxt) else url_for("dashboard.index"))


@bp.route("/settings/sample/remove", methods=["GET", "POST"])
@login_required
def remove_sample():
    if request.method == "POST":
        n = sample_data.remove_sample(current_user)
        flash(f"Removed {n} sample record(s). Your own data was not touched.", "success")
        return redirect(url_for("settings.index"))
    return render_template("confirm.html", title="Remove sample data?",
                           message="Only records tagged “Sample” (and their history) will be "
                                   "deleted. Your own food records stay untouched.",
                           confirm_label="Remove sample data", danger=True,
                           action=url_for("settings.remove_sample"),
                           cancel=url_for("settings.index"))


@bp.route("/settings/reset", methods=["GET", "POST"])
@login_required
def reset_data():
    if request.method == "POST":
        sample_data.reset_all(current_user)
        flash("All of your inventory, history and notifications were deleted.", "success")
        return redirect(url_for("settings.index"))
    return render_template("confirm.html", title="Delete ALL your food data?",
                           message="This permanently deletes every inventory item, all history, "
                                   "analytics data and notifications for your account. Your "
                                   "account itself is kept. This cannot be undone.",
                           confirm_label="Yes, delete everything", danger=True,
                           action=url_for("settings.reset_data"), cancel=url_for("settings.index"))
