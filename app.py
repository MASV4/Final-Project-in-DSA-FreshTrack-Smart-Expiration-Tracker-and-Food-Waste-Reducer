"""FreshTrack - Smart Expiration Tracker and Food Waste Reducer (Flask application)."""
import os

import click
from flask import Flask, render_template, request
from flask_login import LoginManager, current_user
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import event
from sqlalchemy.engine import Engine

from config import Config
from models import Notification, User, db

csrf = CSRFProtect()
login_manager = LoginManager()
migrate = Migrate()


@event.listens_for(Engine, "connect")
def _sqlite_foreign_keys(dbapi_connection, _):
    """Enforce foreign keys on SQLite connections."""
    if dbapi_connection.__class__.__module__.startswith("sqlite3"):
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if config:
        app.config.update(config)

    for key in ("UPLOAD_FOLDER", "CHART_FOLDER"):
        os.makedirs(app.config[key], exist_ok=True)
    uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if uri.startswith("sqlite:///") and ":memory:" not in uri:
        os.makedirs(os.path.dirname(uri.replace("sqlite:///", "", 1)), exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access that page."
    login_manager.login_message_category = "info"

    from controllers import register_blueprints
    register_blueprints(app)
    _register_hooks(app)
    _register_filters(app)
    _register_errors(app)
    _register_cli(app)
    _register_jinja_globals(app)

    with app.app_context():
        db.create_all()  # no-op when the tables already exist; data persists in SQLite
    return app


def _register_hooks(app):
    from services.expiration_monitor import sync_user

    @app.before_request
    def refresh_notifications():
        """Auto-generate notifications/expired records whenever a user uses the app."""
        if (current_user.is_authenticated and request.method == "GET"
                and request.endpoint not in (None, "static", "analytics.chart",
                                             "inventory.uploaded_file")):
            sync_user(current_user)

    @app.context_processor
    def inject_globals():
        unread = 0
        if current_user.is_authenticated:
            unread = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        return {"unread_count": unread, "currency": app.config["CURRENCY_SYMBOL"]}

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        # The app uses no JavaScript at all, so scripts are blocked outright.
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'none'; style-src 'self'; img-src 'self' data:; "
            "form-action 'self'; frame-ancestors 'none'; base-uri 'self'")
        if current_user.is_authenticated:
            resp.headers.setdefault("Cache-Control", "no-store")
        return resp


def _register_filters(app):
    @app.template_filter("qty")
    def qty(v):
        return f"{(v or 0):.3f}".rstrip("0").rstrip(".") or "0"

    @app.template_filter("money")
    def money(v):
        return f"{app.config['CURRENCY_SYMBOL']}{(v or 0):,.2f}"

    @app.template_filter("d")
    def fmt_date(v):
        return v.strftime("%b %d, %Y") if v else "–"

    @app.template_filter("dt")
    def fmt_dt(v):
        return v.strftime("%b %d, %Y %I:%M %p") if v else "–"

    def _unit_label(unit: str, qty) -> str:
        """Return singular unit name when qty == 1, else lowercase plural."""
        try:
            q = float(qty)
        except (TypeError, ValueError):
            q = 0
        singular_map = {
            'liters': 'liter', 'litres': 'litre',
            'milliliters': 'milliliter', 'millilitres': 'millilitre',
            'kilograms': 'kilogram', 'grams': 'gram',
            'pieces': 'piece', 'packs': 'pack', 'bags': 'bag',
            'bottles': 'bottle', 'cans': 'can', 'jars': 'jar',
            'boxes': 'box', 'bunches': 'bunch', 'heads': 'head',
            'slices': 'slice', 'cups': 'cup', 'portions': 'portion',
            'servings': 'serving', 'units': 'unit',
        }
        lower = unit.lower()
        if abs(q) == 1.0:
            return singular_map.get(lower, lower)
        return lower

    app.jinja_env.filters['unit_label'] = _unit_label


def _register_errors(app):
    @app.errorhandler(404)
    def not_found(_):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("errors/404.html"), 404  # never reveal other users' records

    @app.errorhandler(413)
    def too_large(_):
        return render_template("errors/500.html", message="That file is too large (max 4 MB)."), 413

    @app.errorhandler(500)
    def server_error(_):
        db.session.rollback()
        return render_template("errors/500.html"), 500


def _register_jinja_globals(app):
    from services.icon_service import render_icon
    app.jinja_env.globals["icon"] = render_icon


def _register_cli(app):
    @app.cli.command("seed-demo")
    @click.option("--email", default="demo@example.com")
    @click.option("--password", default="FreshTrack123")
    def seed_demo(email, password):
        """Create a demo account pre-loaded with clearly-flagged sample data."""
        from services.sample_data import load_sample
        user = User.query.filter_by(email=email).first()
        if not user:
            user = User(full_name="Demo User", email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
        click.echo("Sample data loaded." if load_sample(user) else "Sample data already present.")
        click.echo(f"Log in with {email} / {password}")

    @app.cli.command("sync-notifications")
    def sync_notifications():
        """Generate expiration notifications for every user (run from cron if desired)."""
        from services.expiration_monitor import sync_all_users
        click.echo(f"{sync_all_users()} new notification(s) created.")


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)),
                     debug=os.environ.get("FLASK_DEBUG") == "1")
