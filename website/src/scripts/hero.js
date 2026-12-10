// Home hero: intro sequence and a looping background video whose chapter tabs follow playback.
export function initHero() {
  const hero = document.querySelector('[data-hero]');
  if (!hero) return;
  const root = document.documentElement;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const saveData = navigator.connection?.saveData === true;
  const video = hero.querySelector('[data-hero-video]');
  const poster = hero.querySelector('[data-hero-poster]');
  const tabs = [...hero.querySelectorAll('[data-tab]')];
  const bars = tabs.map((t) => t.querySelector('.hero-bar span'));
  const starts = tabs.map((t) => Number(t.dataset.start) || 0);
  const num = hero.querySelector('[data-hero-num]');

  /* ---------- intro ---------- */
  const startIntro = () => new Promise((resolve) => {
    if (!root.classList.contains('intro')) return resolve();
    const go = () => {
      setTimeout(() => root.classList.add('pl-open'), 250);
      setTimeout(() => root.classList.add('pl-done'), 1150);
      setTimeout(() => { document.querySelector('[data-preloader]')?.remove(); root.classList.remove('intro', 'pl-open', 'pl-done'); resolve(); }, 2600);
    };
    let started = false;
    const once = () => { if (!started) { started = true; go(); } };
    if (poster.complete) setTimeout(once, 450); else { poster.addEventListener('load', () => setTimeout(once, 250), { once: true }); setTimeout(once, 1800); }
  });

  /* ---------- video ---------- */
  // Reduced motion and data-saver keep the still poster; phones get the lighter 720p file.
  const useVideo = !saveData;
  let current = -1;
  const setChapter = (k) => {
    if (k === current) return;
    current = k;
    tabs.forEach((t, j) => { t.classList.toggle('active', j === k); t.setAttribute('aria-pressed', String(j === k)); });
    if (num) num.textContent = String(k + 1).padStart(2, '0');
  };
  const chapterAt = (t) => { let k = 0; starts.forEach((s, j) => { if (t >= s) k = j; }); return k; };
  const progress = () => {
    const t = video.currentTime;
    const end = video.duration || starts[starts.length - 1] + 3;
    const k = chapterAt(t);
    setChapter(k);
    bars.forEach((b, j) => {
      const from = starts[j], to = j + 1 < starts.length ? starts[j + 1] : end;
      b.style.setProperty('--p', j === k ? Math.min(1, Math.max(0, (t - from) / (to - from))).toFixed(3) : '0');
    });
  };
  let raf = 0;
  const loop = () => { progress(); raf = requestAnimationFrame(loop); };

  if (useVideo) {
    video.src = innerWidth < 1000 ? video.dataset.srcSm : video.dataset.srcLg;
    video.preload = reduced ? 'metadata' : 'auto';
    video.addEventListener('playing', () => { video.classList.add('on'); cancelAnimationFrame(raf); raf = requestAnimationFrame(loop); });
    video.addEventListener('pause', () => cancelAnimationFrame(raf));
    video.addEventListener('seeked', () => { video.classList.add('on'); progress(); });
  }
  let visible = true;
  const play = () => { if (useVideo && !reduced && visible && !document.hidden) video.play().catch(() => {}); };
  const pause = () => { if (useVideo) video.pause(); };

  tabs.forEach((t, k) => t.addEventListener('click', () => {
    if (!useVideo) return;
    video.currentTime = starts[k];
    setChapter(k);
    play();
  }));

  new IntersectionObserver(([e]) => { visible = e.isIntersecting; if (visible) play(); else pause(); }).observe(hero);
  document.addEventListener('visibilitychange', () => (document.hidden ? pause() : play()));

  setChapter(0);
  play();
  startIntro();
}
