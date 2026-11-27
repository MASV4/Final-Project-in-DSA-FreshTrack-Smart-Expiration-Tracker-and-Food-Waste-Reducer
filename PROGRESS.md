# FreshTrack UI Fix – Progress

## Status: Phase A complete, waiting for go on Phase B

---

## Phase A findings

### Setup
- **uv**: not installed. MCP icon tool unavailable.
- **Fallback**: use `npx better-icons get lucide:<name>` (needs Node.js — also not confirmed).
  Since neither tool is available, the plan is: fetch SVG from lucide.dev static CDN directly
  via PowerShell `Invoke-WebRequest`, which is confirmed working. See Phase B plan.
- **Git**: no repository. Branch workflow will be: initialise git, then proceed.
- **Tests**: 86 tests collected across 7 files.

### Emoji / symbol inventory (templates)

| File | Line | Symbol(s) |
|---|---|---|
| alerts.html | 22–25 | ⚠️ 🔥 ⏳ 📅 in group() call titles |
| alerts.html | 27 | 🎉 in empty() call |
| alerts.html | 31 | 🔔 in h2 |
| alerts.html | 46 | 📭 in empty() call |
| algorithms.html | 7 | ▶ in button text |
| analytics.html | 6 | 📄 in link text |
| analytics.html | 21–40 | 🍽️ ⚖️ 🏆 🗑️ 📉 🏷️ ❓ 💰 💸 🧾 in stat-icon spans |
| analytics.html | 48 | 🎉 in inline text |
| consume_first.html | 10 | ⚠️ in h2 |
| consume_first.html | 44–45 | 🍽️ 👍 in empty() calls |
| consume_form.html | 12 | ⚠️ in callout |
| history.html | 6 | ⬇ in link text |
| history.html | 9 | ↩ in strong text |
| history.html | 36 | 🕘 in empty() call |
| inventory.html | 55–57 | 🔍 🧺 in empty() calls |
| item_detail.html | 27 | 💡 in callout |
| item_detail.html | 36 | ✓ in button text |
| landing.html | 6 | 🌱 in pill |
| landing.html | 19–21 | 🥛 🥬 🍚 in art-card spans |
| landing.html | 28–33 | ⏱️ 🔔 🧺 📊 🛒 📄 in feature spans |
| public_base.html | 4 | 🌿 brand-leaf span |
| public_base.html | 18 | 🌿 footer text |
| recommendations.html | 17–22 | 🛒 ⏱️ 🗑️ 📈 💡 in section() call icons |
| reports.html | 17 | ⬇ in button text |
| settings.html | 8,15,24,32,47 | 👤 🔒 🔔 🗂️ 🚪 in h2 |
| settings.html | 40–41 | 📄 ⬇ in link text |
| errors/404.html | 5 | 🥬 empty-icon div |
| errors/500.html | 5 | 🍂 empty-icon div |
| _macros.html | — | No emoji (already cleaned) |
| base.html | 7 | · middle dot in meta description (fine — keep) |

### Emoji in Python
| File | Symbol | Context |
|---|---|---|
| services/constants.py | 🍎🥬🍗🐟🥛🧃🧊🥫🍚🧂🍞🍽️ | CATEGORY_ICONS dict — drives `item.icon` property |
| models/food.py | 🍽️ | fallback in `item.icon` property |

The `item.icon` property is used in `_macros.html` `thumb()` macro — but our new `thumb()` already ignores `item.icon` and uses text initials. The property is still needed only if other templates call `item.icon` directly.

### CSS symbols
- `content: ''` — used only for pseudo-element boxes (stamp corners, notification bars). No emoji in CSS content values.
- Middle dots `·` in template strings (HTML entities `&middot;`): fine, plain punctuation, keep.

### Unicode arrows / lookalikes in templates
| File | Line | Symbol |
|---|---|---|
| history.html | 9 | ↩ ("Last action") |
| history.html | 6 | ⬇ ("Export CSV") |
| reports.html | 17 | ⬇ ("Download CSV") |
| settings.html | 41 | ⬇ ("Export full history") |
| analytics.html | 6 | ✓ no — but inventory.py uses → in flash message (plain ASCII arrow →, fine) |
| item_detail.html | 36 | ✓ ("Mark all as Consumed") |
| algorithms.html | 7 | ▶ ("Run full benchmark") |
| inventory.html | — | ✓ in filter, fine |

### Existing SVG icons (base.html nav)
All 9 nav icons in `base.html` are already **inline SVG**, hand-authored in the `icon()` Jinja macro:
home, inventory, list, bell, chart, clock, tag, settings, logout, plus.

**Icon set**: custom/ad-hoc paths, loosely Lucide-style (1.75px stroke, 20×20 viewBox).
No external library. Stroke width is mixed — the logout icon uses stroke, the inventory icon uses `<rect>` fills.
No CSS token for icon size or stroke width defined yet.

### Layout issues found (Phase D preview)
1. **Landing pill overlaps heading**: `.pill` has no `display:block` or `margin-bottom`; it renders inline before the `<h1>`.
2. **Art-cards unstyled**: `.art-card`, `.art-critical`, `.art-soon`, `.art-safe`, `.art-row` etc. were rewritten in `style.css` for the Kitchen Ledger redesign but `landing.html` still uses the **old markup** (`<span>🥛</span><div>...<em>Critical</em>`). The new CSS expects `.hero-art-header` and `.art-row` elements.
3. **`.stat-icon` spans**: these are `display:none` in the new `dashboard.css` — `analytics.html` still puts emoji inside them and relies on the old `stat` layout.
4. **`.card-head` removed from many templates**: the new `section-rule` class was added to dashboard but other pages still use `card-head`.

---

## Phase B plan

### Icon tool
No uv, no npm confirmed. Use PowerShell `Invoke-WebRequest` to download Lucide SVGs directly
from `https://raw.githubusercontent.com/lucide-icons/lucide/main/icons/<name>.svg`.
Icons are MIT-licensed. Save to `static/icons/`.

### Icon set decision
Standardise on **Lucide** (same family already used in nav). 20×20 viewBox, 1.5px stroke,
round linecap/join. Define CSS tokens: `--icon-sm: 1rem`, `--icon-md: 1.25rem`, `--icon-lg: 1.5rem`.

### Icons needed (Phase C replacement plan)
| Use | Lucide name | Replaces |
|---|---|---|
| Nav: home | house | existing home SVG (keep, standardise) |
| Nav: inventory | layers | existing rect SVG |
| Nav: list | list | existing |
| Nav: bell | bell | existing |
| Nav: chart | bar-chart-2 | existing |
| Nav: clock | clock | existing |
| Nav: tag | tag | existing |
| Nav: settings | settings | existing |
| Nav: logout | log-out | existing |
| Nav: plus | plus | existing |
| Alerts: expired | alert-triangle | ⚠️ |
| Alerts: critical | flame | 🔥 |
| Alerts: soon | clock | ⏳ |
| Alerts: upcoming | calendar | 📅 |
| Alerts: notifications | bell | 🔔 |
| History: export | download | ⬇ |
| History: undo | rotate-ccw | ↩ |
| Analytics: download | download | 📄/⬇ |
| Benchmark: run | play | ▶ |
| Item detail: tip | info | 💡 |
| Consume form: warning | alert-triangle | ⚠️ |
| Button: consumed | check | ✓ |
| Consume first: expired | alert-triangle | ⚠️ |
| Empty states | (delete, no replacement) | 🎉📭🕘🔍🧺🍽️👍🥬🍂 |
| Feature cards | (delete, no replacement) | ⏱️🔔🧺📊🛒📄 |
| Recommendations | (delete, no replacement) | 🛒⏱️🗑️📈💡 |
| Settings h2 | (delete, no replacement) | 👤🔒🔔🗂️🚪 |
| Landing pill | (delete, no replacement) | 🌱 |
| Landing art-cards | (delete food emoji) | 🥛🥬🍚 |
| Brand leaf | leaf | 🌿 |

---

## Status: Phase E complete — ready for review and final report

## Checklist

- [x] Phase A: Audit
- [x] Phase B: Icon system setup
- [x] Phase C: Replace all emoji/symbols — 86/86 tests pass
- [x] Phase D: Root-cause broken layout — 86/86 tests pass
- [x] Phase E: Repair pages — 86/86 tests pass
- [x] Phase 2: Replace HTML entities with UTF-8 chars in Jinja contexts
- [x] Phase 3: Layout fixes — consume_first, stat-grid, chart CSS, alert, Needs attention
- [x] Phase 4: Select chevron, file-input button style
- [x] Phase 5: font-mono, ink-mid readability, rec palette + collapse
- [x] Phase 6: unit_label filter, unit singularization, copy fixes
- [x] Phase 7: Chart figsize, tick size, xlim clip, palette tokens
- [x] Final report

## Phase D findings summary

### Missing CSS rules added
| Class | Where used | Root cause |
|---|---|---|
| `.item-list.compact` | dashboard.html recent-items list | Dropped in restyle |
| `.stat strong.smaller` | analytics.html text-heavy stats | Old rule dropped in restyle |
| `.notif.unread` | alerts.html notification items | Old box-shadow rule dropped |

### Dead CSS removed
| Selector | File | Reason |
|---|---|---|
| `.thumb-icon` | style.css | Emoji thumbnail spans gone |
| `.empty-icon` | style.css | Emoji empty-state divs gone |
| `.brand-mark` | style.css | Subtitle span removed from sidebar |
| `.status-label` + 5 variants | style.css | Designed but never used in templates |
| `.dash-full` | dashboard.css | No template ever used it |
| `.stat-icon` | dashboard.css | Emoji stat spans gone |

## Phase F: Complete (Phases 2-7)

All UI bugfix phases complete. Final test run: `108 passed in 28.18s`.