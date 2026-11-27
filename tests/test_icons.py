"""Phase 1: icon_service regression tests.

Verifies that render_icon():
  - injects class="icon icon-sm" into the <svg> tag
  - preserves stroke-width="2" intact (regex bug B regression)
  - does NOT produce a broken "stroke-" attribute (from eating stroke-width)
  - returns a non-empty Markup string for every icon used in the app
"""
import pytest
from markupsafe import Markup

from services.icon_service import render_icon, _cache


@pytest.fixture(autouse=True)
def clear_icon_cache():
    """Clear the in-process cache so each test starts fresh."""
    _cache.clear()
    yield
    _cache.clear()


FUNCTIONAL_ICONS = ["plus", "leaf", "rotate-ccw", "download", "file-text", "house"]


@pytest.mark.parametrize("name", FUNCTIONAL_ICONS)
def test_icon_has_class_injected(name):
    result = render_icon(name, size="sm")
    assert isinstance(result, Markup)
    assert 'class="icon icon-sm"' in result, (
        f"icon '{name}': class not injected — svg.replace bug still present"
    )


@pytest.mark.parametrize("name", FUNCTIONAL_ICONS)
def test_icon_stroke_width_intact(name):
    result = render_icon(name, size="sm")
    # stroke-width must be intact; a broken "stroke-" attribute must not appear
    assert "stroke-width" in result, f"icon '{name}': stroke-width was removed"
    # The regex bug B would leave "stroke-" (without "width") as a broken attr
    assert "stroke-\n" not in result, f"icon '{name}': broken stroke- attribute (bug B)"
    assert 'stroke-"' not in result, f"icon '{name}': broken stroke- attribute (bug B variant)"


@pytest.mark.parametrize("name", FUNCTIONAL_ICONS)
def test_icon_aria_hidden(name):
    result = render_icon(name, size="md")
    assert 'aria-hidden="true"' in result


def test_icon_aria_label_when_not_hidden():
    result = render_icon("plus", size="sm", aria_hidden=False, aria_label="Add item")
    assert 'aria-label="Add item"' in result
    assert 'aria-hidden' not in result


def test_icon_no_hardcoded_dimensions():
    """Width/height attrs with Lucide's default '24' must be stripped so CSS controls size."""
    result = render_icon("plus", size="sm")
    svg_str = str(result)
    # Lucide default is width="24" height="24" — these must be removed
    assert 'width="24"' not in svg_str, "icon still has hardcoded width=24"
    assert 'height="24"' not in svg_str, "icon still has hardcoded height=24"
    # stroke-width="2" must remain intact
    assert "stroke-width" in svg_str, "stroke-width was incorrectly removed"


def test_unknown_icon_returns_empty():
    result = render_icon("this-icon-does-not-exist-xyz", size="sm")
    assert result == Markup("")


def test_icon_size_classes():
    for size, expected in [("sm", "icon-sm"), ("md", "icon-md"), ("lg", "icon-lg")]:
        result = render_icon("plus", size=size)
        assert expected in result, f"size='{size}' did not produce class '{expected}'"
