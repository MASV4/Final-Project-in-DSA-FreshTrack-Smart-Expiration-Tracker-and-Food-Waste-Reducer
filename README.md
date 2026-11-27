# FreshTrack – Smart Expiration Tracker and Food Waste Reducer

FreshTrack is a household food inventory web application built with Flask, SQLAlchemy, and SQLite. It tracks expiration dates, tells you which food to use first, records what you consume or discard, and shows you analytics on how much food and money you save over time.

The entire application is server-rendered with no JavaScript. All interaction happens through Python, Jinja2 templates, HTML forms, and CSS. The mobile navigation menu is a pure CSS checkbox toggle. A `Content-Security-Policy: script-src 'none'` header enforces the no-JS rule at the browser level.

---

## Getting started

**Install dependencies:**
```bash
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt       # Windows
# .venv/bin/pip install -r requirements.txt         # macOS / Linux
```

**Load demo data (optional):**
```bash
.venv\Scripts\flask --app app seed-demo
```
Demo login: `demo@example.com` / `FreshTrack123`

You can also register your own account and click **Load sample data** from the Settings page or the empty dashboard. Sample records carry a purple **sample** tag and can be removed without affecting real data.

**Run the development server:**
```bash
.venv\Scripts\flask --app app run --debug
```
Open `http://127.0.0.1:5000` in your browser.

**Run the tests:**
```bash
.venv\Scripts\python -m pytest -q
```

---

## Configuration

All settings are controlled through environment variables.

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | auto-generated | Flask session secret |
| `DATABASE_URL` | `sqlite:///database/freshtrack.db` | Database connection string |
| `FRESHTRACK_CURRENCY` | `₱` | Currency symbol shown in analytics |
| `FRESHTRACK_HTTPS` | `0` | Set to `1` to enable secure cookies |
| `FRESHTRACK_SHOW_RESET_LINK` | `1` | Show password reset link on screen (demo mode) |
| `FRESHTRACK_TODAY` | system date | Override today's date for testing or demos |

---

## Project structure

```
app.py              Application factory and CLI commands
config.py           Configuration class
forms.py            Flask-WTF form definitions
models/             SQLAlchemy models (User, FoodItem, FoodActivity, Notification)
controllers/        Flask blueprints (one per feature area)
services/           Business logic and algorithms
templates/          Jinja2 HTML templates
static/             CSS, fonts, icons, and images
tests/              Pytest test suite
database/           SQLite database file
uploads/            User-uploaded food images
generated_charts/   Matplotlib chart PNGs (rendered server-side, outside static/)
docs/               Technical report and presentation notes
benchmarks/         Benchmark scripts and results
```

---

## Data structures and algorithms

All data structures are implemented from scratch in `services/dsa/` without using Python's built-in `heapq`, `bisect`, or `sorted` on the data structures themselves.

| Structure | Where it is used |
|---|---|
| Min-heap priority queue | FEFO ordering, Consume First list, dashboard top-5 (`fefo_algorithm.py`) |
| AVL tree | Name index for sorting, duplicate detection on add, grouping in recommendations (`inventory_index.py`) |
| Linked-list stack | Undo last action on the History page (`undo_service.py`) |
| Insertion sort, merge sort, heap sort, linear search, binary search | Compared in the Algorithm Lab page at `/algorithms` |

To run the benchmarks from the command line:
```bash
.venv\Scripts\python benchmarks/run_benchmarks.py
```
Results (tables and graphs) are saved to `benchmarks/results/`.

---

## FEFO priority rules

Expiration statuses are computed on every request from the current date. Nothing is stored in the database.

| Status | Days remaining | FEFO priority |
|---|---|---|
| Expired | Less than 0 | Listed separately for inspection or disposal |
| Critical | 0 to 2 days | Critical |
| Expiring Soon | 3 to 5 days | High |
| Upcoming | 6 to 7 days | Medium |
| Safe | More than 7 days | Low |

FEFO sorts by expiration date, then alphabetically by name. Completed items and items with zero quantity are excluded.

---

## Analytics

Each consume or discard action is recorded once and reduces the inventory quantity once, so the same unit of food is never counted twice.

- **Item fraction**: quantity handled divided by quantity originally purchased. This makes kilograms, liters, and pieces comparable.
- **Waste percentage**: discarded item fractions divided by the sum of consumed and discarded item fractions, multiplied by 100.
- **Estimated value**: (price divided by purchased quantity) multiplied by the quantity of this action.
- **Money saved**: value of food consumed on or before its expiration date.
- **Money lost**: value of food discarded.

Food that has expired but has not been recorded as discarded is not counted as waste until you record it.

---

## Security

- Passwords hashed with Werkzeug's `pbkdf2:sha256`
- Flask-Login session management with HttpOnly and SameSite cookie flags
- CSRF token on every POST form via Flask-WTF
- All database queries scoped per user (other users' records return 404)
- Uploaded images are renamed, extension-checked, and served only to their owner
- Safe `next` redirect validation
- CSV export includes formula-injection protection
- Foreign keys enforced on SQLite connections
- Security response headers on every request

---

## Known limitations

- Password reset does not send email. In demo mode, the one-time link is shown on screen. Set `FRESHTRACK_SHOW_RESET_LINK=0` once a mail server is configured. While enabled, the reset page can confirm whether an email address is registered.
- No login rate limiting.
- The inventory table has no server-side pagination. The history view caps at 300 rows; the CSV export includes all rows.
- Flask-Migrate is wired in but no migration scripts are included. Run `flask db init` and `flask db migrate` if you change the schema.
- Dates are based on the server's local date, not the user's browser time zone.
- Trend charts use daily buckets for ranges up to roughly two months and monthly buckets beyond that.
- Expiration dates are estimates entered by the user. FreshTrack helps with planning but never guarantees food safety.
