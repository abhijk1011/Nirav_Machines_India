// Scroll-driven reveal: the feature slider is seen through the Nirav "N", which grows
// until it fills the screen. Then the slider becomes an ordinary autoplaying carousel.
export function initNReveal() {
  const sec = document.querySelector('[data-nreveal]');
  if (!sec) return;
  const root = document.documentElement;
  const reduced = root.classList.contains('reduced');
  const slides = [...sec.querySelectorAll('[data-rv-slide]')];
  const texts = [...sec.querySelectorAll('[data-rv-text]')];
  const thumbs = [...sec.querySelectorAll('[data-rv-thumb]')];
  const dots = [...sec.querySelectorAll('[data-rv-dot]')];
  const cs = getComputedStyle(sec);
  const FX = parseFloat(cs.getPropertyValue('--fx')), FY = parseFloat(cs.getPropertyValue('--fy')), AR = parseFloat(cs.getPropertyValue('--ar'));

  /* ---------- carousel ---------- */
  let i = 0, timer = 0, inView = false;
  const DUR = 6000;
  const show = (n) => {
    i = (n + slides.length) % slides.length;
    slides.forEach((s, k) => s.classList.toggle('on', k === i));
    texts.forEach((t, k) => { t.hidden = k !== i; t.classList.toggle('on', k === i); });
    dots.forEach((d, k) => { d.classList.toggle('on', k === i); d.setAttribute('aria-selected', String(k === i)); });
    thumbs.forEach((t, k) => {
      t.classList.toggle('on', k === i);
      const bar = t.querySelector('.rv-prog span'); bar.style.animation = 'none'; void bar.offsetWidth; bar.style.animation = '';
    });
    loop();
  };
  const playing = () => inView && (reduced || sec.classList.contains('done')) && !document.hidden;
  const loop = () => { clearTimeout(timer); sec.classList.toggle('playing', playing()); if (playing()) timer = setTimeout(() => show(i + 1), DUR); };
  [...thumbs, ...dots].forEach((b) => b.addEventListener('click', () => show(+(b.dataset.rvThumb ?? b.dataset.rvDot))));
  document.addEventListener('visibilitychange', loop);
  new IntersectionObserver(([e]) => { inView = e.isIntersecting; if (inView) slides.forEach((s) => (s.querySelector('img').loading = 'eager')); loop(); }, { rootMargin: '200px 0px' }).observe(sec);

  if (reduced) return;

  /* ---------- scroll-driven mask ---------- */
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const ease = (t) => 1 - Math.pow(1 - t, 3);
  let vw = innerWidth, vh = innerHeight, top = 0, span = 1, ticking = false, wasDone = false;
  const measure = () => {
    vw = innerWidth; vh = innerHeight;
    const r = sec.getBoundingClientRect();
    top = r.top + scrollY; span = Math.max(1, sec.offsetHeight - vh);
    update();
  };
  const update = () => {
    ticking = false;
    const p = clamp((scrollY - top) / span);
    // phase 1 (0 → .62): the N grows from ~38% of the viewport height to far beyond the screen
    const t = clamp(p / 0.62);
    const h0 = Math.min(vh * 0.38, vw * 0.55 / AR);
    const h1 = Math.max(vw, vh) * 26;
    const h = h0 * Math.pow(h1 / h0, ease(t) * 0.92 + t * 0.08);
    const w = h * AR;
    const x = vw / 2 - FX * w, y = vh / 2 - FY * h;
    sec.style.setProperty('--mw', w + 'px');
    sec.style.setProperty('--mh', h + 'px');
    sec.style.setProperty('--mx', x + 'px');
    sec.style.setProperty('--my', y + 'px');
    sec.style.setProperty('--ol', String(clamp(1 - t * 1.6)));
    sec.style.setProperty('--io', String(clamp(1 - t * 3)));
    sec.style.setProperty('--zoom', String(1.15 - 0.15 * ease(t)));
    // phase 2 (.62 → .8): fade in the slider UI and drop the mask
    const u = clamp((p - 0.6) / 0.2);
    sec.style.setProperty('--ui', String(u));
    const done = p >= 0.62;
    if (done !== wasDone) { sec.classList.toggle('done', done); wasDone = done; loop(); }
  };
  addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
  addEventListener('resize', measure, { passive: true });
  addEventListener('load', measure);
  measure();
}
