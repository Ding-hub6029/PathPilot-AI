"""Round 36 — welcome banner on narrow phones: the buttons must be on
their own row below the text, never sharing its line.

Defect (user's iPhone Chrome screenshot, 2026-11-29, ~390px): the
banner text was squeezed into a ~110px column, one word per line, and
the amber "Start eligibility check" button covered part of it.

Root cause (confirmed by measurement, VM Chromium): the banner row is
`flex flex-wrap`; the text div is `min-w-0 flex-1` (flex-basis 0%)
and the buttons div was `flex shrink-0` (basis auto, ~282px in the
VM's Chromium). Whether the buttons wrapped was decided by flex
line-breaking on flex-basis: smiley 48 + text 0 + buttons ~282 + gaps
32. At 390px in the VM's Chromium that sum (362) exceeds the 311px
content width, so the buttons wrapped and the banner looked fine.
Forcing the single-line branch (500px viewport in the VM) reproduced
the user's exact symptom: the text item collapsed to the leftover
free space (59px wide), its words wrapped one-per-line and overflowed
rightward out of the box, while the shrink-0 buttons — vertically
centred by items-center — painted over the overflowing text. On the
user's iPhone the buttons measure narrower (San Francisco metrics)
and there is no scrollbar gutter, so the same branch flips at phone
widths. The layout was knife-edge: ~30px of font-metric slack decided
correct vs broken.

Fix (one class list, WelcomeBanner.tsx): the buttons div is now
`flex w-full flex-wrap items-center gap-2 sm:w-auto sm:flex-nowrap`.
`w-full` makes its flex-basis 100%, so below sm it can never share
the text's line — line 1 is always smiley + full-width text, line 2
the buttons. `flex-wrap` lets CTA + Close wrap at 320px (283px of
buttons in a 256px row). At sm+ `sm:w-auto sm:flex-nowrap` restores
the exact current row layout. No wording, colour, desktop or dismiss
change.

Run from the project root:
    .venv/bin/pytest tests/test_r36_welcome_banner_mobile.py -q -p no:cacheprovider
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FE = ROOT / "frontend"
SRC = FE / "src"

BANNER = (SRC / "components" / "WelcomeBanner.tsx").read_text(encoding="utf-8")


def _buttons_div_classes() -> str:
    """The class list of the div wrapping the CTA link + Close button:
    the last <div className="..."> before the closing </div> of the
    banner, i.e. the one containing the wizard/results Link."""
    m = re.search(
        r'<div className="([^"]*)">\s*\{checked \? \(',
        BANNER,
    )
    assert m, "buttons div not found in WelcomeBanner.tsx"
    return m.group(1)


def test_buttons_div_is_full_width_below_sm():
    """Below sm the buttons div must be w-full: its flex-basis is 100%,
    so it can never share the text's flex line — the wrap no longer
    depends on font metrics deciding whether ~282px of buttons fit.
    Without this, the text item (flex-basis 0%) collapses to the
    leftover free space and its words overflow under the buttons."""
    classes = _buttons_div_classes()
    assert "w-full" in classes.split(), classes


def test_buttons_div_restores_row_layout_at_sm():
    """At sm+ the buttons go back to their content width in the same
    row as the text — the desktop layout is byte-identical to before
    the fix (same single line, same order, same gaps)."""
    classes = _buttons_div_classes()
    assert "sm:w-auto" in classes.split(), classes
    assert "sm:flex-nowrap" in classes.split(), classes


def test_buttons_can_wrap_at_320px():
    """At 320px the row is 256px but CTA (~204px) + Close (~71px) +
    gap is ~283px, so the two buttons must be allowed to wrap inside
    their own row instead of overflowing the card's right edge."""
    classes = _buttons_div_classes()
    assert "flex-wrap" in classes.split(), classes


def test_text_div_and_outer_row_unchanged():
    """The fix touches only the buttons div: the outer row keeps
    `flex-wrap ... sm:flex-nowrap` and the text div keeps
    `min-w-0 flex-1` (full width next to the 48px smiley on line 1)."""
    assert 'className="anim-fade-in mb-6 flex flex-wrap items-center gap-4 rounded-2xl bg-navy p-4 text-white shadow-lg sm:flex-nowrap sm:p-5"' in BANNER
    assert '<div className="min-w-0 flex-1">' in BANNER


def test_dismiss_and_visibility_logic_unchanged():
    """Close still only hides the banner for the rest of the session
    (setState('closed')); first-visit gating still reads
    sessionStorage 'pp-welcome-shown' and localStorage
    'pp-check-done'. The fix is layout-only."""
    assert "onClick={() => setState('closed')}" in BANNER
    assert "sessionStorage.getItem('pp-welcome-shown')" in BANNER
    assert "localStorage.getItem('pp-check-done')" in BANNER
    assert "bannerClearNonce" in BANNER


def test_no_wording_change():
    """No user-visible string changed: same title/body/empty keys and
    the same CTA link targets. (So no locale-mirror regeneration is
    needed for this round.)"""
    for key in ("home.welcomeBackTitle", "home.welcomeTitle",
                "home.welcomeBackBody", "home.welcomeBody",
                "results.empty", "home.welcomeBackCta", "home.ctaWizard",
                "common.close"):
        assert f"t('{key}')" in BANNER, key
    assert 'href="/results"' in BANNER
    assert 'href="/wizard"' in BANNER
