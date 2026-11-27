"""Icon service – reads Lucide SVG files from static/icons/ and returns them
as Jinja2 Markup so they render inline and inherit currentColor.

Design decisions:
- Allowlist: only names that exist as files in ICONS_DIR are accepted.
  User input is never passed here, but the allowlist makes it explicit.
- Cache: each file is read once per process lifetime.
- The raw SVG is modified in two ways before serving:
    1. All fill="..." attributes are removed and fill is set via CSS class.
    2. width/height attributes are removed; sizing comes from CSS.
- aria-hidden="true" is NOT added here; the caller must add it on decorative
  use or pair it with an aria-label on icon-only controls.
"""
import os
import re

from markupsafe import Markup

ICONS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "icons")

_cache: dict[str, str] = {}


def _load(name: str) -> str:
    """Load, clean and cache one SVG file. Returns the raw SVG string."""
    if name in _cache:
        return _cache[name]
    path = os.path.join(ICONS_DIR, f"{name}.svg")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Icon not found: {name}.svg")
    with open(path, encoding="utf-8") as fh:
        svg = fh.read().strip()
    # Remove width/height attrs so CSS controls size.
    # Use \s+ (required leading whitespace) so we don't accidentally eat
    # the end of "stroke-width" and leave a broken "stroke-" attribute.
    svg = re.sub(r'\s+(?:width|height)="[^"]*"', "", svg)
    # Ensure stroke and fill use currentColor / none
    svg = re.sub(r'\s*stroke="(?!currentColor)[^"]*"', ' stroke="currentColor"', svg)
    svg = re.sub(r'\s*fill="(?!none|currentColor)[^"]*"', ' fill="none"', svg)
    _cache[name] = svg
    return svg


# Allowlist: populated at first call from the directory listing
_allowlist: set[str] | None = None


def _get_allowlist() -> set[str]:
    global _allowlist
    if _allowlist is None:
        _allowlist = {
            f[:-4] for f in os.listdir(ICONS_DIR) if f.endswith(".svg")
        }
    return _allowlist


def render_icon(name: str, size: str = "md", extra_class: str = "",
                aria_hidden: bool = True, aria_label: str = "") -> Markup:
    """Return inline SVG Markup for icon `name`.

    Args:
        name:        Icon file name without .svg extension.
        size:        "sm" | "md" | "lg" – maps to CSS class.
        extra_class: Additional CSS classes for the <svg> element.
        aria_hidden: True for decorative icons (default). Set False and
                     supply aria_label for standalone icon controls.
        aria_label:  Used when aria_hidden=False.
    """
    if name not in _get_allowlist():
        # Fail visibly during development, silently in prod (return empty)
        import os as _os
        if _os.environ.get("FLASK_DEBUG") == "1":
            raise ValueError(f"Icon '{name}' is not in the allowlist (static/icons/).")
        return Markup("")

    svg = _load(name)
    classes = f"icon icon-{size}"
    if extra_class:
        classes += f" {extra_class}"

    aria_attrs = 'aria-hidden="true"' if aria_hidden else f'aria-label="{aria_label}"'

    # Inject class and aria attrs into the opening <svg> tag.
    # Lucide SVGs start with "<svg\n" (newline after tag name), so we can't
    # use a plain str.replace("<svg ", ...). Use re.sub with \b to match the
    # tag name boundary regardless of what follows.
    svg = re.sub(r'<svg\b', f'<svg class="{classes}" {aria_attrs}', svg, count=1)
    return Markup(svg)
