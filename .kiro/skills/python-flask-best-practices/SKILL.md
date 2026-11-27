# Python Flask Best Practices

## When to Use
Activate this skill when working on any Flask route, blueprint, template, form, or middleware in this project.

## Project Stack
- Flask 3.x with Blueprints (see `controllers/`)
- Flask-Login for auth (`controllers/auth.py`)
- Flask-WTF + WTForms for forms (`forms.py`)
- Flask-SQLAlchemy + Flask-Migrate (`models/`)
- Jinja2 templates (`templates/`)
- No JavaScript — pure server-side rendering

## Flask Conventions for This Project

### Blueprints
- Each feature lives in its own controller file under `controllers/`
- Register blueprints via `controllers/__init__.py` → `register_blueprints(app)`
- Blueprint url_prefix follows the feature name (e.g. `/inventory`, `/dashboard`)

### Routes
- Use `@blueprint.route()` decorators; never add routes to the app directly
- Always use `@login_required` for any route that accesses user data
- Filter all queries by `current_user.id` — never expose another user's data
- Redirect after POST (PRG pattern) to prevent duplicate form submissions

### Forms (Flask-WTF)
- Define all forms in `forms.py` using WTForms classes
- Always include `{{ form.hidden_tag() }}` in templates for CSRF protection
- Validate with `form.validate_on_submit()` before processing POST data
- Display errors with `form.field.errors` in the template

### Templates
- Extend `base.html`; use `{% block content %}` for page content
- Use the custom filters already registered: `|qty`, `|money`, `|d` (date), `|dt` (datetime)
- Never inline JavaScript — the CSP blocks it anyway
- Keep template logic minimal; push logic to controllers or services

### Security (already enforced in `app.py`)
- CSP headers block all scripts — do not add `<script>` tags
- `X-Frame-Options: DENY` and `X-Content-Type-Options: nosniff` are set
- CSRF is enforced globally via Flask-WTF CSRFProtect
- Always use parameterized queries (SQLAlchemy ORM) — never raw SQL with f-strings

### Error Handling
- 404 and 403 both render `errors/404.html` (403 intentionally hidden)
- 500 rolls back the DB session and renders `errors/500.html`
- Use `abort(404)` / `abort(403)` to trigger these handlers

### Application Factory
- Never use the global `app` object; always use `create_app()` or `current_app`
- Config comes from `config.py` → `Config` class
- Extensions are initialized in `create_app()` — do not re-init them

## Code Style
- Type hints on all function signatures
- Docstrings on all public functions and classes
- Keep route handlers thin — delegate business logic to `services/`
- Follow existing naming: snake_case for Python, kebab-case for URL routes
