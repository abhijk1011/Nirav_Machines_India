// Client-side search + category filter for product grids ([data-catalog]).
export function initFilter() {
  document.querySelectorAll('[data-catalog]').forEach((root) => {
    const q = root.querySelector('[data-cat-q]');
    const btns = [...root.querySelectorAll('[data-cat-f]')];
    const cards = [...root.querySelectorAll('[data-cat-grid] .p-card')];
    const status = root.querySelector('[data-cat-status]');
    const empty = root.querySelector('[data-cat-empty]');
    const total = cards.length;
    let f = '';
    const norm = (s) => s.toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
    const apply = () => {
      const terms = q ? norm(q.value).split(' ').filter(Boolean) : [];
      let n = 0;
      cards.forEach((c) => {
        const okCat = !f || c.dataset.cats.split(' ').includes(f);
        const hay = norm(c.dataset.name);
        const okQ = terms.every((t) => hay.includes(t));
        c.hidden = !(okCat && okQ);
        if (!c.hidden) n++;
      });
      if (status) status.textContent = n === total ? `Showing all ${total} machines` : `Showing ${n} of ${total} machines`;
      if (empty) empty.hidden = n > 0;
    };
    btns.forEach((b) => b.addEventListener('click', () => {
      f = b.dataset.catF; btns.forEach((x) => x.classList.toggle('on', x === b)); apply();
    }));
    q?.addEventListener('input', apply);
    const param = new URLSearchParams(location.search).get('q');
    if (q && param) { q.value = param; apply(); }
  });
}
