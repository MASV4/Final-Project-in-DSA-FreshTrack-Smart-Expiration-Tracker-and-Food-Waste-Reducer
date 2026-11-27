"""Flask blueprints (routes / controllers)."""


def register_blueprints(app):
    from . import (algorithms, analytics, auth, consumption, dashboard, expiration, history, inventory,
                   main, notifications, recommendations, reports, settings)
    for module in (algorithms, main, auth, dashboard, inventory, consumption, expiration, notifications,
                   analytics, history, recommendations, reports, settings):
        app.register_blueprint(module.bp)
