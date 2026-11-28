'use client';
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { RTL_LOCALES, useApp } from '../lib/store';

/**
 * FanCarousel — reusable 3D fan carousel (2026-11-25, from the user's
 * Xiaohongshu "AI设计实验室" Animated Testimonials reference).
 *
 * Layout and motion only — NOT the video's purple-pink palette. This
 * is the PathPilot compass theme: deep navy block (#0B1F3A), amber
 * gradient title, dark-grey cards with a 1px translucent border.
 *
 * - One card is centre and biggest; the neighbours sit at 0.82×, 40%
 *   opacity, tilted away in 3D perspective (rotateY), fanning out.
 * - Switching slides the track (translateX) while scale / opacity /
 *   tilt transition together (~0.55s, the one easing family).
 * - Cards flip-fade in on mount (staggered).
 * - Round prev/next arrows sit below the cards; side cards brighten
 *   to 100% opacity on hover and are clickable to centre them.
 * - Mobile: arrows + swipe; the track is clipped by overflow-hidden
 *   so cards never spill off the page.
 * - Round 37 (2026-11-29): on narrow phones (<640px) only the centre
 *   card and its near neighbours (index ±2) are in the DOM. Before,
 *   ALL cards rendered (41 for cases) and every next/prev re-animated
 *   all of them with 3D transforms — the heaviest switch on the page,
 *   and the only one that killed the user's iPhone WebKit process
 *   ("cannot open this webpage" / "a problem repeatedly occurred").
 *   News (12) and reviews (18) never crashed. Radius 2 keeps the
 *   slide smooth: the card that becomes the new side card was already
 *   in the DOM at opacity 0 and transitions to 0.4; the card leaving
 *   the window was already at opacity 0, so nothing pops. Desktop
 *   (sm+) renders everything exactly as before.
 * - No stars anywhere: this carousel never invents a rating.
 */

export function FanCarousel<T>({
  titleId, title, subtitle, note, items, renderCard, prevLabel, nextLabel,
}: {
  titleId: string;
  title: string;
  subtitle?: string;
  note?: string;
  items: T[];
  renderCard: (item: T) => React.ReactNode;
  prevLabel: string;
  nextLabel: string;
}) {
  const { locale } = useApp();
  const isRtl = RTL_LOCALES.includes(locale);
  const [index, setIndex] = useState(0);
  const [cardW, setCardW] = useState(340);
  const [containerW, setContainerW] = useState(800);
  // Round 37: window the DOM on narrow phones (<640px, Tailwind `sm`).
  // matchMedia, not a CSS class: the distant cards must not be IN the
  // DOM, not merely hidden. Server renders the full row (isNarrow
  // starts false); the effect corrects it on mount, same pattern as
  // the card/container measurement below.
  const [isNarrow, setIsNarrow] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const cardRef = useRef<HTMLDivElement>(null);
  const touchXRef = useRef<number | null>(null);

  const GAP = 16;
  // Round 37: cards rendered on narrow screens — centre ± RADIUS.
  // Radius 2 (5 cards max): the entering side card is already mounted
  // at opacity 0 when it slides in, so the 500ms transition stays
  // smooth; radius 1 would pop it in at opacity 0.4 with no transition.
  const WINDOW_RADIUS = 2;

  // Round 37b: glide the carousel height instead of jumping it.
  // With windowing the row height is the tallest card IN THE WINDOW,
  // which changes as the window slides (853px with a long multi-offer
  // card in it, 339px without) — without this, the arrows and
  // everything below would jump ~500px on a click. We measure the
  // track height after layout and set it explicitly on the container
  // with a height transition, so the container glides between heights.
  // The track itself is content-height (tallest rendered card), so
  // the measured value is always exact; the centre card's text sits
  // at the top of its card, so nothing readable is ever clipped
  // while the container grows. Desktop: all cards render, the height
  // never changes, this is a no-op.
  const trackRef = useRef<HTMLDivElement>(null);
  const [trackH, setTrackH] = useState<number | null>(null);

  useEffect(() => {
    const mq = window.matchMedia('(max-width: 639px)');
    const update = () => setIsNarrow(mq.matches);
    update();
    mq.addEventListener('change', update);
    return () => mq.removeEventListener('change', update);
  }, []);

  useEffect(() => {
    const measure = () => {
      if (containerRef.current) setContainerW(containerRef.current.clientWidth);
      // Round 37: offsetWidth, NOT getBoundingClientRect().width.
      // The ref sits on the centre card, whose scale animates 0.82→1
      // over 550ms on every switch — and with windowing the container
      // height changes as the window slides, so the ResizeObserver
      // fires mid-transition. A rect read then returns the SCALED
      // width (~213px at scale 0.7), which corrupts the track offset
      // and pushes the centre card off-centre. offsetWidth is the
      // layout width and is unaffected by transforms.
      if (cardRef.current) setCardW(cardRef.current.offsetWidth);
      // Round 37b: keep the explicit container height in sync on
      // resizes too (the ResizeObserver fires when the container
      // resizes; identical values bail out, so no loop).
      if (trackRef.current) setTrackH(trackRef.current.offsetHeight);
    };
    measure();
    const ro = new ResizeObserver(measure);
    if (containerRef.current) ro.observe(containerRef.current);
    window.addEventListener('resize', measure);
    return () => { ro.disconnect(); window.removeEventListener('resize', measure); };
  }, []);

  const count = items.length;

  // Round 37b: re-measure the track height after layout whenever the
  // window or the locale changes (locale switches re-render the cards
  // with different text, so heights change). useLayoutEffect, not
  // useEffect: the height must be set before paint, otherwise the
  // container jumps for one frame before the transition starts.
  useLayoutEffect(() => {
    if (trackRef.current) setTrackH(trackRef.current.offsetHeight);
  }, [index, isNarrow, count, locale]);
  // No wrap-around: wrapping would teleport the track (the card at the
  // far end is positioned far away, not next to the centre), so the
  // slide would jump instead of gliding. The arrows simply stop at the
  // ends — the motion stays smooth everywhere.
  const go = (next: number) => {
    if (count === 0) return;
    setIndex(Math.max(0, Math.min(count - 1, next)));
  };
  const prev = () => go(index - 1);
  const next = () => go(index + 1);

  // Track offset that centres the current card. In RTL the flex row
  // runs right-to-left, so the sign flips.
  // Round 37: on narrow screens only [lo, hi] is rendered, so the
  // centre card sits at flex position (index - lo), not `index`.
  // Desktop (isNarrow false) keeps lo = 0 — byte-identical math.
  const lo = isNarrow ? Math.max(0, index - WINDOW_RADIUS) : 0;
  const hi = isNarrow ? Math.min(count - 1, index + WINDOW_RADIUS) : count - 1;
  const offset = (containerW - cardW) / 2 - (index - lo) * (cardW + GAP);
  const trackX = isRtl ? -offset : offset;

  const onTouchStart = (e: React.TouchEvent) => { touchXRef.current = e.touches[0].clientX; };
  const onTouchEnd = (e: React.TouchEvent) => {
    if (touchXRef.current === null) return;
    const dx = e.changedTouches[0].clientX - touchXRef.current;
    touchXRef.current = null;
    if (dx < -40) next();
    else if (dx > 40) prev();
  };

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowLeft') { e.preventDefault(); isRtl ? next() : prev(); }
    if (e.key === 'ArrowRight') { e.preventDefault(); isRtl ? prev() : next(); }
  };

  if (count === 0) return null;

  return (
    <section aria-labelledby={titleId} className="mt-10 overflow-hidden rounded-3xl bg-navy px-4 py-10 text-white sm:px-8">
      <p className="microcopy text-amber">{subtitle ?? ''}</p>
      <h2 id={titleId} className="hero-display line-mask mt-2 text-3xl sm:text-4xl">
        <span className="grad-amber-text">{title}</span>
      </h2>
      {note && <p className="mt-2 max-w-xl text-sm text-white/70">{note}</p>}

      <div ref={containerRef}
        className="perspective-1200 mt-8 overflow-hidden"
        // Round 37b: explicit height (measured from the track) so the
        // container glides between window heights instead of jumping.
        // Null on first paint = natural height, no visual change.
        style={trackH === null ? undefined : { height: `${trackH}px`, transition: 'height .5s var(--ease-enter)' }}
        onTouchStart={onTouchStart}
        onTouchEnd={onTouchEnd}
        onKeyDown={onKeyDown}
        tabIndex={0}
        role="region"
        aria-roledescription="carousel"
        aria-label={title}
      >
        <div
          ref={trackRef}
          className="flex gap-4 transition-transform duration-500"
          style={{ transform: `translateX(${trackX}px)`, transitionTimingFunction: 'cubic-bezier(.22,1,.36,1)' }}
        >
          {Array.from({ length: hi - lo + 1 }, (_, j) => lo + j).map((i) => {
            const item = items[i];
            const dist = i - index;
            const abs = Math.abs(dist);
            const isCenter = dist === 0;
            const isSide = abs === 1;
            const scale = isCenter ? 1 : isSide ? 0.82 : 0.7;
            const opacity = isCenter ? 1 : isSide ? 0.4 : 0;
            // Tilt away from the centre; mirrored in RTL.
            const tilt = isCenter ? 0 : (dist < 0 ? 1 : -1) * (isRtl ? -22 : 22);
            return (
              <div
                key={i}
                // Round 37: measure the centre card, which is always
                // mounted. Before, card 0 was measured — on narrow
                // screens it leaves the window once index > 2 and
                // cardW would freeze at a stale (possibly scaled) value.
                ref={i === index ? cardRef : undefined}
                role="group"
                aria-roledescription="slide"
                aria-label={`${i + 1} / ${count}`}
                className={`fan-card w-[min(78vw,340px)] shrink-0 ${isSide ? 'fan-side cursor-pointer' : ''}`}
                style={{
                  transform: `scale(${scale}) rotateY(${tilt}deg)`,
                  opacity,
                  zIndex: isCenter ? 20 : 10,
                  pointerEvents: abs > 1 ? 'none' : 'auto',
                }}
                onClick={() => { if (isSide) go(i); }}
              >
                <div className="anim-fan-flip h-full" style={{ animationDelay: `${0.08 * Math.min(i, 3)}s` }}>
                  {renderCard(item)}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="mt-8 flex items-center justify-center gap-4">
        <button type="button" onClick={prev} aria-label={prevLabel} disabled={index === 0}
          className="btn-press flex h-11 w-11 items-center justify-center rounded-full border border-white/40 text-xl font-bold text-white hover:bg-white/10 disabled:opacity-30">
          {isRtl ? '→' : '←'}
        </button>
        <span className="text-sm font-semibold text-white/70" aria-live="polite">
          {index + 1} / {count}
        </span>
        <button type="button" onClick={next} aria-label={nextLabel} disabled={index === count - 1}
          className="btn-press flex h-11 w-11 items-center justify-center rounded-full border border-white/40 text-xl font-bold text-white hover:bg-white/10 disabled:opacity-30">
          {isRtl ? '←' : '→'}
        </button>
      </div>
    </section>
  );
}
