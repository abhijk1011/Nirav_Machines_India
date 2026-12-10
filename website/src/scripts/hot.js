// Layered "top machines" carousel: big word behind, active product in front, neighbours faded.
export function initHot() {
  const root = document.querySelector('[data-hot]');
  if (!root) return;
  const items = [...root.querySelectorAll('[data-item]')];
  const words = [...root.querySelectorAll('[data-word]')];
  const panels = [...root.querySelectorAll('[data-panel]')];
  const num = root.querySelector('[data-hot-num]');
  const stage = root.querySelector('[data-hot-stage]');
  const n = items.length;
  let i = 0;

  const rel = (k) => { let d = (k - i) % n; if (d > n / 2) d -= n; if (d < -n / 2) d += n; return d; };
  const go = (to) => {
    i = (to + n) % n;
    items.forEach((el, k) => {
      const d = rel(k);
      el.dataset.pos = String(Math.max(-2, Math.min(2, d)));
      const a = el.querySelector('a');
      a.tabIndex = d === 0 ? 0 : -1;
      if (d === 0) a.removeAttribute('aria-hidden'); else a.setAttribute('aria-hidden', 'true');
      if (Math.abs(d) <= 2) { const im = el.querySelector('img'); if (im.loading === 'lazy') im.loading = 'eager'; }
    });
    words.forEach((w, k) => w.classList.toggle('on', k === i));
    panels.forEach((p, k) => { p.hidden = k !== i; p.classList.toggle('on', k === i); });
    num.textContent = String(i + 1).padStart(2, '0');
  };

  root.querySelector('[data-hot-prev]').addEventListener('click', () => go(i - 1));
  root.querySelector('[data-hot-next]').addEventListener('click', () => go(i + 1));
  items.forEach((el, k) => el.addEventListener('click', (e) => {
    const d = rel(k);
    if (d !== 0) { e.preventDefault(); go(k); }
  }));
  root.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') { e.preventDefault(); go(i - 1); }
    if (e.key === 'ArrowRight') { e.preventDefault(); go(i + 1); }
  });

  // Swipe / drag
  let x0 = null, y0 = 0, moved = false;
  stage.addEventListener('pointerdown', (e) => { x0 = e.clientX; y0 = e.clientY; moved = false; });
  stage.addEventListener('pointermove', (e) => { if (x0 !== null && Math.abs(e.clientX - x0) > 8) moved = true; });
  stage.addEventListener('pointerup', (e) => {
    if (x0 === null) return;
    const dx = e.clientX - x0, dy = e.clientY - y0;
    if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) go(i + (dx < 0 ? 1 : -1));
    x0 = null;
  });
  stage.addEventListener('pointercancel', () => { x0 = null; });
  stage.addEventListener('click', (e) => { if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; } }, true);
}
