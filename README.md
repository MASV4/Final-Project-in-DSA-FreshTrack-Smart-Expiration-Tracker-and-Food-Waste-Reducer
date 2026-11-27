# 🌿 FreshTrack – Smart Expiration Tracker and Food Waste Reducer
*Track Freshness. Reduce Waste. Save More.*

Flask + SQLAlchemy + SQLite household food inventory with automatic expiration
monitoring, a FEFO ("First Expired, First Out") priority list, consumption/discard
tracking, Matplotlib analytics, grocery recommendations and CSV reports.
**No JavaScript anywhere**: all interaction is server-rendered Python/Jinja2 + HTML forms + CSS
(the mobile menu is a CSS checkbox toggle; a `Content-Security-Policy: script-src 'none'` header enforces it).

## Run it
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/flask --app app seed-demo      # optional: demo account with sample data
.venv/bin/python app.py                  # http://127.0.0.1:5000
```
Demo login (after `seed-demo`): `demo@example.com` / `FreshTrack123`. Or register your own
account and click **Load sample data** (Settings or empty dashboard). Sample records carry a
purple **Sample** tag and can be removed without touching real data.

Tests: `.venv/bin/python -m pytest -q` (86 tests).
Optional background notifier: `python -m services.background_scheduler --interval 3600`
(or cron `flask --app app sync-notifications`). Notifications are also generated on every page visit.
Config via env vars: `SECRET_KEY`, `DATABASE_URL`, `FRESHTRACK_CURRENCY` (default `$`),
`FRESHTRACK_HTTPS=1`, `FRESHTRACK_SHOW_RESET_LINK`, `FRESHTRACK_TODAY=YYYY-MM-DD` (fake "today" for demos/tests).

## Structure
`app.py` factory/CLI · `config.py` · `forms.py` (Flask-WTF) · `models/` (User, FoodItem, FoodActivity, Notification) ·
`controllers/` (blueprints) · `services/` (fefo_algorithm, expiration_monitor, consumption_service,
analytics_service, chart_service, recommendation_engine, report_service, sample_data) ·
`templates/` · `static/css/` · `tests/` · `database/freshtrack.db` · `uploads/` · `generated_charts/`
(charts are rendered outside `static/` so one user's charts can't be fetched by URL).

## Data structures & algorithms (CpE 411 requirement)
Hand-written in `services/dsa/` (no heapq/bisect/sorted inside them):
| Concept | Used for |
|---|---|
| Min-heap priority queue | FEFO ordering, Consume First, dashboard top-5 (`fefo_algorithm.py`) |
| AVL tree | Name index: sort by name, duplicate warning on add, grouping in recommendations (`inventory_index.py`) |
| Linked-list stack | "Undo last action" on the History page (`undo_service.py`) |
| Insertion / merge / heap sort; linear / binary search | Compared in the **Algorithm Lab** page (`/algorithms`) |

Benchmark from the command line: `python benchmarks/run_benchmarks.py` (100 / 1,000 / 10,000 items; tables + graphs in `benchmarks/results/`).
Report and presentation notes: `docs/`.

## Key rules
| Status | Days left | FEFO priority |
|---|---|---|
| Expired | < 0 | Expired (listed separately: inspect/discard) |
| Critical | 0–2 | Critical |
| Expiring Soon | 3–5 | High |
| Upcoming | 6–7 | Medium |
| Safe | > 7 | Low |

Statuses are never stored; they are recomputed from the date on every request.
FEFO sorts by expiration date, then name (case-insensitive); completed / zero-quantity items are excluded.
Dashboard "Expiring Soon" = 0–7 days; "Safe" = >7 days.

**Analytics definitions** (also shown in-app): each consume/discard is one activity row that reduces
stock once (no double counting). `item_fraction` = qty ÷ purchased qty (unit-independent).
Waste % = discarded fractions ÷ (consumed + discarded fractions). Value = (price ÷ purchased qty) × qty.
Money saved = consumed on/before expiry; money lost = discarded. "Estimated price" = total paid for the purchased quantity.
Expired-but-unrecorded food is not counted as waste until you record it.

## Security
Werkzeug password hashing, Flask-Login sessions (HttpOnly, SameSite), CSRF on every POST, per-user query
scoping (other users' records return 404), image uploads re-named + extension-checked + served only to
the owner, safe `next` redirects, CSV formula-injection guard, security headers, FKs enforced on SQLite.

## Known limitations (honest list)
* **Password reset sends no e-mail** (no mail server). In demo mode the one-hour, single-use link is shown on screen; disable with `FRESHTRACK_SHOW_RESET_LINK=0` once mail is wired up (this also means the page can reveal whether an e-mail is registered while enabled).
* No login rate-limiting; no pagination on the inventory table (history view caps at 300 rows, CSV has all).
* Schema is created with `db.create_all()`; Flask-Migrate is wired in but no migration scripts are generated (run `flask db init/migrate` if you evolve the schema).
* "Local calendar date" is the server's date, not each browser's time zone.
* Trend charts use daily buckets for ranges ≤ ~2 months and monthly buckets beyond that (rather than always monthly).
* Expiration dates are user estimates; FreshTrack never claims food is safe.
* Java modules: none were needed.
