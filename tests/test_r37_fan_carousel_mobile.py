"""Round 37 — homepage fan carousel on narrow phones: only the centre
card and its near neighbours may be in the DOM, so the cases carousel
stops killing the phone's WebKit process.

Defect (user's real iPhone, 2026-11-29 ~02:13): tapping the
success-cases carousel's next arrow killed the page in Chrome
("无法打开此网页") and Safari ("A problem repeatedly occurred").
The news (12 items) and reviews (18 items) carousels worked fine,
and a cloud-browser desktop click test survived 6 next clicks
(1/41 -> 7/41, no crash) — so the crash is phone-memory-specific,
not a deterministic JS crash.

Root cause (code evidence): FanCarousel rendered ALL items into the
DOM (`items.map` over the full array) and re-animated every card on
every switch. The cases instance has 41 heavy CaseCards; news 12,
reviews 18. The cases carousel is by far the heaviest switch on the
page — consistent with it being the only one that crashes a
memory-limited phone WebView.

Fix (FanCarousel.tsx only): below the `sm` breakpoint (640px) the
component windows the rendered cards to centre ± 2 (max 5 in the
DOM); the track offset uses the centre's position inside the window
(`index - lo`). Desktop renders everything exactly as before.
Two follow-on defects found by the VM Chromium checks and fixed in
the same round:
- cardW was read from the centre card's getBoundingClientRect() while
  its scale was still animating 0.82->1, and with windowing the
  container height changes per click so the ResizeObserver fires
  mid-transition: the measured width came back ~213px and pushed the
  centre card ~165px off-centre. Fixed by reading offsetWidth
  (layout width, unaffected by transforms).
- With windowing the row height is the tallest card IN THE WINDOW,
  which changes as the window slides (853px -> 339px at index 3->4),
  so the arrows and everything below jumped ~500px per click. Fixed
  by measuring the track height after layout and setting it
  explicitly on the container with a 500ms height transition, so the
  container glides between heights.

Blank-cards note (cloud-browser observation, checked, NOT a defect):
the cases cards looked blank in cloud screenshots 3s after a click
while the text was in the DOM. Verified in the VM's Chromium: the
centre card's text renders (195 chars, opacity 1, animation
finished); the "blank" frames are the viewport showing the empty
lower halves of the stretched cards — all cards stretch to the
tallest card's height (875px pre-fix) and the browser scrolls to
keep the next button visible, so the text (top ~400px) scrolls above
the viewport. The animation and the stretch are unchanged.

Run from the project root:
    .venv/bin/pytest tests/test_r37_fan_carousel_mobile.py -q -p no:cacheprovider
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FE = ROOT / "frontend"
SRC = FE / "src"

CAROUSEL = (SRC / "components" / "FanCarousel.tsx").read_text(encoding="utf-8")


def test_narrow_gate_is_sm_breakpoint():
    """Windowing applies below the `sm` breakpoint only: the media
    query is (max-width: 639px), matching Tailwind `sm` = 640px."""
    assert "matchMedia('(max-width: 639px)')" in CAROUSEL


def test_window_radius_two():
    """Radius 2 (max 5 cards in the DOM on narrow screens): the card
    that becomes the new side card is already mounted at opacity 0
    when it slides in, so the 500ms transition stays smooth; radius
    1 would pop it in at opacity 0.4 with no transition."""
    assert "const WINDOW_RADIUS = 2;" in CAROUSEL


def test_window_bounds_follow_index():
    """The window slides with the index: lo = index - radius (clamped
    at 0), hi = index + radius (clamped at count - 1). Distant cards
    are not rendered at all on narrow screens."""
    assert "const lo = isNarrow ? Math.max(0, index - WINDOW_RADIUS) : 0;" in CAROUSEL
    assert "const hi = isNarrow ? Math.min(count - 1, index + WINDOW_RADIUS) : count - 1;" in CAROUSEL
    assert "Array.from({ length: hi - lo + 1 }, (_, j) => lo + j).map((i) => {" in CAROUSEL


def test_desktop_renders_everything():
    """On sm+ the window is the whole array (lo = 0, hi = count - 1),
    so the desktop fan — the one the demo video shows — is
    byte-identical to before the fix."""
    assert "isNarrow ? Math.max(0, index - WINDOW_RADIUS) : 0" in CAROUSEL
    assert "isNarrow ? Math.min(count - 1, index + WINDOW_RADIUS) : count - 1" in CAROUSEL


def test_track_offset_uses_window_position():
    """The track centres the card at flex position (index - lo), not
    `index` — with windowing the centre card is no longer at flex
    position `index`."""
    assert "const offset = (containerW - cardW) / 2 - (index - lo) * (cardW + GAP);" in CAROUSEL


def test_centre_card_is_measured():
    """The width ref sits on the centre card (i === index), which is
    always mounted. Before, card 0 was measured — on narrow screens
    it leaves the window once index > 2 and cardW would freeze at a
    stale value."""
    assert "ref={i === index ? cardRef : undefined}" in CAROUSEL


def test_card_width_measured_without_transform():
    """cardW must come from offsetWidth, NOT getBoundingClientRect().
    The centre card's scale animates 0.82->1 over 550ms on every
    switch, and with windowing the container height changes per click
    so the ResizeObserver fires mid-transition: a rect read then
    returns the SCALED width (~213px at scale 0.7), which corrupts
    the track offset and pushes the centre card ~165px off-centre.
    offsetWidth is the layout width and is unaffected by transforms."""
    assert "setCardW(cardRef.current.offsetWidth)" in CAROUSEL
    # No code path may read the width from a rect (the string still
    # appears in the explanatory comment above the measure call).
    assert re.search(r"setCardW\([^)]*getBoundingClientRect", CAROUSEL) is None


def test_height_glides_instead_of_jumping():
    """The container height is set explicitly from the measured track
    height with a 500ms height transition: the row height is the
    tallest card IN THE WINDOW (853px -> 339px at index 3->4), and
    without the glide the arrows and everything below would jump
    ~500px on a click. Re-measured after layout on index / narrow /
    count / locale change."""
    assert "const [trackH, setTrackH] = useState<number | null>(null);" in CAROUSEL
    assert "setTrackH(trackRef.current.offsetHeight)" in CAROUSEL
    assert "transition: 'height .5s var(--ease-enter)'" in CAROUSEL
    m = re.search(
        r"useLayoutEffect\(\(\) => \{\s*if \(trackRef\.current\) setTrackH\(trackRef\.current\.offsetHeight\);\s*\}, \[index, isNarrow, count, locale\]\);",
        CAROUSEL,
    )
    assert m, "useLayoutEffect height re-measure not found"


def test_no_wrap_around_and_pagination_unchanged():
    """No wrap-around (arrows stop at the ends — wrapping would
    teleport the track), pagination still shows `index + 1 / count`,
    and the arrows still disable at the ends."""
    assert "setIndex(Math.max(0, Math.min(count - 1, next)));" in CAROUSEL
    assert "{index + 1} / {count}" in CAROUSEL
    assert "disabled={index === 0}" in CAROUSEL
    assert "disabled={index === count - 1}" in CAROUSEL


def test_no_wording_change():
    """No user-visible string changed: same aria labels, same
    pagination format, same card classes — so no locale-mirror
    regeneration is needed for this round, and the cases data is
    untouched (this file never touches it)."""
    assert 'aria-label={`${i + 1} / ${count}`}' in CAROUSEL
    assert "className={`fan-card w-[min(78vw,340px)] shrink-0" in CAROUSEL
    assert "anim-fan-flip" in CAROUSEL
