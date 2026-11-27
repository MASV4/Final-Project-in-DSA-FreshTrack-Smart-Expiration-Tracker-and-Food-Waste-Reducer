"""Optional Python background process that generates expiration notifications.

Run alongside the web server:   python -m services.background_scheduler --interval 3600
(Notifications are ALSO generated whenever a user visits the app, so this is optional.)
"""
import argparse
import time


def run_forever(interval: int = 3600):
    from app import create_app
    from services.expiration_monitor import sync_all_users

    app = create_app()
    while True:
        with app.app_context():
            n = sync_all_users()
            print(f"[freshtrack-scheduler] {n} new notification(s)", flush=True)
        time.sleep(interval)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--interval", type=int, default=3600, help="seconds between checks")
    run_forever(ap.parse_args().interval)
