// Home hero: intro sequence, crossfading slides and a light spark effect.
export function initHero() {
  const hero = document.querySelector('[data-hero]');
  if (!hero) return;
  const root = document.documentElement;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- intro ---------- */
  const startIntro = () => new Promise((resolve) => {
    if (!root.classList.contains('intro')) return resolve();
    const first = hero.querySelector('[data-slide] img');
    const go = () => {
      setTimeout(() => root.classList.add('pl-open'), 250);
      setTimeout(() => root.classList.add('pl-done'), 1150);
      setTimeout(() => { document.querySelector('[data-preloader]')?.remove(); root.classList.remove('intro', 'pl-open', 'pl-done'); resolve(); }, 2600);
    };
    let started = false;
    const once = () => { if (!started) { started = true; go(); } };
    if (first.complete) setTimeout(once, 450); else { first.addEventListener('load', () => setTimeout(once, 250), { once: true }); setTimeout(once, 1800); }
  });

  /* ---------- slides ---------- */
  const slides = [...hero.querySelectorAll('[data-slide]')];
  const tabs = [...hero.querySelectorAll('[data-tab]')];
  const num = hero.querySelector('[data-hero-num]');
  const DUR = 6500;
  let i = 0; let timer; let visible = true;
  const show = (n) => {
    i = (n + slides.length) % slides.length;
    slides.forEach((s, k) => {
      s.classList.toggle('active', k === i);
      const im = s.querySelector('img');
      if (k === i && im.loading === 'lazy') im.loading = 'eager';
    });
    tabs.forEach((t, k) => {
      t.classList.toggle('active', k === i);
      t.setAttribute('aria-selected', String(k === i));
      const bar = t.querySelector('.hero-bar span');
      bar.style.animation = 'none'; void bar.offsetWidth; bar.style.animation = '';
    });
    if (num) num.textContent = String(i + 1).padStart(2, '0');
    schedule();
  };
  const schedule = () => { clearTimeout(timer); if (!reduced && visible) timer = setTimeout(() => show(i + 1), DUR); };
  hero.style.setProperty('--dur', DUR + 'ms');
  tabs.forEach((t, k) => t.addEventListener('click', () => show(k)));
  // Preload the other slides after the first has loaded.
  addEventListener('load', () => slides.slice(1).forEach((s) => { const im = s.querySelector('img'); im.loading = 'eager'; }));
  if (reduced) hero.classList.add('paused');

  /* ---------- sparks ---------- */
  const canvas = hero.querySelector('[data-sparks]');
  const ctx = canvas.getContext('2d');
  let W = 0, H = 0, dpr = 1, parts = [], raf = 0, last = 0;
  const resize = () => {
    dpr = Math.min(devicePixelRatio || 1, 1.5);
    W = hero.clientWidth; H = hero.clientHeight;
    canvas.width = W * dpr; canvas.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  const spawn = () => {
    const ox = W * (0.55 + Math.random() * 0.4), oy = H * (0.55 + Math.random() * 0.4);
    const a = -Math.PI / 2 + (Math.random() - 0.5) * 1.6;
    const v = 0.4 + Math.random() * 1.4;
    return { x: ox, y: oy, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life: 0, max: 120 + Math.random() * 180, r: 0.6 + Math.random() * 1.4 };
  };
  const tick = (t) => {
    raf = requestAnimationFrame(tick);
    if (t - last < 30) return; // ~30fps is plenty
    last = t;
    ctx.clearRect(0, 0, W, H);
    while (parts.length < Math.min(60, W / 22)) parts.push(spawn());
    ctx.globalCompositeOperation = 'lighter';
    for (const p of parts) {
      p.life++; p.x += p.vx; p.y += p.vy; p.vy -= 0.004; p.vx *= 0.998;
      const k = p.life / p.max; const alpha = k < 0.15 ? k / 0.15 : 1 - (k - 0.15) / 0.85;
      ctx.fillStyle = `rgba(255, ${150 + Math.round(60 * (1 - k))}, 90, ${0.55 * alpha})`;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 6.283); ctx.fill();
    }
    parts = parts.filter((p) => p.life < p.max);
  };
  const run = (on) => { cancelAnimationFrame(raf); if (on && !reduced) raf = requestAnimationFrame(tick); };
  resize(); addEventListener('resize', resize, { passive: true });

  new IntersectionObserver(([e]) => {
    visible = e.isIntersecting;
    run(visible && !document.hidden);
    hero.classList.toggle('paused', !visible || reduced);
    if (visible) schedule(); else clearTimeout(timer);
  }).observe(hero);
  document.addEventListener('visibilitychange', () => { run(!document.hidden && visible); if (document.hidden) clearTimeout(timer); else schedule(); });

  startIntro().then(schedule);
}
