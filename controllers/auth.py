from flask import (Blueprint, current_app, flash, redirect, render_template, request, url_for)
from flask_login import current_user, login_required, login_user, logout_user
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash

from forms import ForgotPasswordForm, LoginForm, RegisterForm, ResetPasswordForm
from models import User, db

from .helpers import is_safe_redirect

bp = Blueprint("auth", __name__)
_DUMMY_HASH = "scrypt:32768:8:1$dummy$" + "0" * 128  # equalises timing for unknown e-mails


def _serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="freshtrack-reset")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            form.email.errors.append("That email address is already registered.")
        else:
            user = User(full_name=form.full_name.data, email=form.email.data)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash("Account created! Please log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("register.html", form=form)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user is None:
            check_password_hash(_DUMMY_HASH, form.password.data)
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember.data)
            nxt = request.args.get("next")
            flash(f"Welcome back, {user.first_name}!", "success")
            return redirect(nxt if is_safe_redirect(nxt) else url_for("dashboard.index"))
        flash("Invalid email or password.", "error")
    return render_template("login.html", form=form)


@bp.route("/logout", methods=["GET", "POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    form = ForgotPasswordForm()
    link = None
    sent = False
    if form.validate_on_submit():
        sent = True
        user = User.query.filter_by(email=form.email.data).first()
        if user and current_app.config["SHOW_RESET_LINK"]:
            # `user.password_hash[-12:]` makes the token single-use: it stops working
            # as soon as the password changes.
            token = _serializer().dumps({"id": user.id, "p": user.password_hash[-12:]})
            link = url_for("auth.reset_password", token=token, _external=True)
        flash("If that email is registered, a password reset link has been generated.", "info")
    return render_template("forgot_password.html", form=form, sent=sent, link=link)


@bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    try:
        data = _serializer().loads(token, max_age=current_app.config["RESET_TOKEN_MAX_AGE"])
        user = db.session.get(User, data["id"])
        if user is None or user.password_hash[-12:] != data["p"]:
            raise BadSignature("stale")
    except (BadSignature, SignatureExpired, KeyError, TypeError):
        flash("That reset link is invalid or has expired. Please request a new one.", "error")
        return redirect(url_for("auth.forgot_password"))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash("Password updated. You can now log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("reset_password.html", form=form)
