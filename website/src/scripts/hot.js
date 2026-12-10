// "Top machines" carousel: big name above the machine, one cut-out at a time.
// Browse with the arrows, keyboard, touchpad (two-finger sideways swipe), touch swipe or mouse drag.
export function initHot() {
  const root = document.querySelector('[data-hot]');
  if (!root) return;
  const items = [...root.querySelectorAll('[data-item]')];
  const words = [...root.querySelectorAll('[data-word]')];
  const panels = [...root.querySelectorAll('[data-panel]')];
  const num = root.querySelector('[data-hot-num]');
  const stage = root.querySelector('[data-hot-stage]');
  const wordBox = root.querySelector('[data-hot-words]');
  const n = items.length;
  let i = 0;

  const rel = (k) => { let d = (k - i) % n; if (d > n / 2) d -= n; if (d < -n / 2) d += n; return d; };
  const go = (to) => {
    i = (to + n) % n;
    items.forEach((el, k) => {
      const d = rel(k);
      el.dataset.pos = String(Math.max(-2, Math.min(2, d)));
      el.style.removeProperty('--drag');
      const a = el.querySelector('a');
      a.tabIndex = d === 0 ? 0 : -1;
      if (d === 0) a.removeAttribute('aria-hidden'); else a.setAttribute('aria-hidden', 'true');
      if (Math.abs(d) <= 1) { const im = el.querySelector('img'); if (im.loading === 'lazy') im.loading = 'eager'; }
    });
    words.forEach((w, k) => w.classList.toggle('on', k === i));
    panels.forEach((p, k) => { p.hidden = k !== i; p.classList.toggle('on', k === i); });
    num.textContent = String(i + 1).padStart(2, '0');
  };

  /* One font size for every name, so the longest one fits the width. */
  const fit = () => {
    const avail = wordBox.clientWidth - parseFloat(getComputedStyle(wordBox).paddingLeft) * 2;
    stage.style.setProperty('--wfs', '100px');
    const widest = Math.max(...words.map((w) => w.scrollWidth));
    const size = Math.min(15 * 16, Math.max(36, (100 * avail * 0.97) / widest));
    stage.style.setProperty('--wfs', size.toFixed(1) + 'px');
  };
  fit();
  document.fonts?.ready.then(fit);
  new ResizeObserver(fit).observe(wordBox);

  root.querySelector('[data-hot-prev]').addEventListener('click', () => go(i - 1));
  root.querySelector('[data-hot-next]').addEventListener('click', () => go(i + 1));
  root.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') { e.preventDefault(); go(i - 1); }
    if (e.key === 'ArrowRight') { e.preventDefault(); go(i + 1); }
  });

  /* Touchpad: a sideways two-finger swipe moves one machine. Vertical scrolling is left alone. */
  let acc = 0, locked = false, quiet = 0, lockedAt = 0;
  root.addEventListener('wheel', (e) => {
    const dx = e.deltaX || (e.shiftKey ? e.deltaY : 0);
    if (Math.abs(dx) <= Math.abs(e.deltaY) && !e.shiftKey) return;
    e.preventDefault(); // also stops the browser's back/forward swipe
    // One move per gesture: stay locked while the swipe (and its inertia) keeps sending events.
    clearTimeout(quiet);
    quiet = setTimeout(() => { locked = false; acc = 0; }, 160);
    if (locked || performance.now() - lockedAt < 300) return;
    acc += dx;
    if (Math.abs(acc) > 45) { go(i + (acc > 0 ? 1 : -1)); locked = true; lockedAt = performance.now(); acc = 0; }
  }, { passive: false });

  /* Touch swipe and mouse drag: the machine follows the finger, then snaps. */
  let x0 = null, y0 = 0, dx = 0, moved = false, horizontal = null;
  const active = () => items[i];
  stage.addEventListener('pointerdown', (e) => {
    if (e.button !== 0) return;
    x0 = e.clientX; y0 = e.clientY; dx = 0; moved = false; horizontal = null;
  });
  stage.addEventListener('pointermove', (e) => {
    if (x0 === null) return;
    dx = e.clientX - x0;
    const dy = e.clientY - y0;
    if (horizontal === null && (Math.abs(dx) > 6 || Math.abs(dy) > 6)) {
      horizontal = Math.abs(dx) > Math.abs(dy);
      if (horizontal) { stage.classList.add('dragging'); if (e.pointerType === 'mouse') stage.setPointerCapture(e.pointerId); }
    }
    if (horizontal) { moved = true; active().style.setProperty('--drag', dx * 0.6 + 'px'); }
  });
  const end = () => {
    if (x0 === null) return;
    stage.classList.remove('dragging');
    if (horizontal && Math.abs(dx) > 50) go(i + (dx < 0 ? 1 : -1));
    else active().style.removeProperty('--drag');
    x0 = null; horizontal = null;
  };
  stage.addEventListener('dragstart', (e) => e.preventDefault());
  stage.addEventListener('pointerup', end);
  stage.addEventListener('pointercancel', end);
  stage.addEventListener('click', (e) => { if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; } }, true);
}
