// Header behaviour: dropdowns, hide-on-scroll, mobile menu and site search.
export function initHeader() {
  const header = document.querySelector('[data-header]');
  if (!header) return;

  /* ---------- dropdowns (hover on desktop, click everywhere) ---------- */
  const items = [...header.querySelectorAll('[data-drop-btn]')].map((btn) => btn.parentElement);
  const close = (li) => { li.classList.remove('open'); li.querySelector('[data-drop-btn]').setAttribute('aria-expanded', 'false'); };
  const open = (li) => { items.forEach((o) => o !== li && close(o)); li.classList.add('open'); li.querySelector('[data-drop-btn]').setAttribute('aria-expanded', 'true'); };
  const canHover = matchMedia('(hover: hover)').matches;
  items.forEach((li) => {
    const btn = li.querySelector('[data-drop-btn]');
    let t;
    btn.addEventListener('click', () => (li.classList.contains('open') ? close(li) : open(li)));
    if (canHover) {
      li.addEventListener('mouseenter', () => { clearTimeout(t); open(li); });
      li.addEventListener('mouseleave', () => { t = setTimeout(() => close(li), 160); });
    }
    li.addEventListener('focusout', (e) => { if (!li.contains(e.relatedTarget)) close(li); });
  });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') items.forEach(close); });
  document.addEventListener('click', (e) => { if (!header.contains(e.target)) items.forEach(close); });

  /* ---------- hide on scroll down, show on scroll up ---------- */
  let lastY = scrollY;
  addEventListener('scroll', () => {
    const y = scrollY;
    const anyOpen = items.some((li) => li.classList.contains('open'));
    header.classList.toggle('hide', y > 240 && y > lastY + 4 && !anyOpen);
    if (y < lastY - 4 || y < 240) header.classList.remove('hide');
    document.documentElement.classList.toggle('hdr-hidden', header.classList.contains('hide'));
    lastY = y;
  }, { passive: true });

  /* ---------- mobile menu ---------- */
  const mnav = document.querySelector('[data-mnav]');
  const menuBtn = header.querySelector('[data-menu-open]');
  const setMenu = (on) => {
    mnav.hidden = !on; menuBtn.setAttribute('aria-expanded', String(on));
    document.documentElement.style.overflow = on ? 'hidden' : '';
    if (on) mnav.querySelector('[data-menu-close]').focus(); else menuBtn.focus();
  };
  menuBtn?.addEventListener('click', () => setMenu(true));
  mnav?.querySelector('[data-menu-close]').addEventListener('click', () => setMenu(false));
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && mnav && !mnav.hidden) setMenu(false); });

  /* ---------- search ---------- */
  const dlg = document.querySelector('[data-search]');
  const input = dlg.querySelector('[data-search-input]');
  const out = dlg.querySelector('[data-search-results]');
  const hint = out.innerHTML;
  let index = null; let sel = -1; let lastFocus = null;

  const load = async () => { if (!index) index = await fetch('/search.json').then((r) => r.json()).catch(() => []); return index; };
  const openSearch = () => { lastFocus = document.activeElement; dlg.hidden = false; document.documentElement.style.overflow = 'hidden'; input.focus(); load(); };
  const closeSearch = () => { dlg.hidden = true; document.documentElement.style.overflow = ''; lastFocus?.focus?.(); };
  document.querySelectorAll('[data-search-open]').forEach((b) => b.addEventListener('click', openSearch));
  dlg.querySelector('[data-search-close]').addEventListener('click', closeSearch);
  dlg.addEventListener('click', (e) => { if (e.target === dlg) closeSearch(); });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !dlg.hidden) closeSearch();
    if ((e.key === '/' || (e.key === 'k' && (e.metaKey || e.ctrlKey))) && dlg.hidden && !/input|textarea|select/i.test(document.activeElement.tagName)) { e.preventDefault(); openSearch(); }
  });

  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const norm = (s) => s.toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, ' ').trim();
  const hl = (text, terms) => {
    let h = esc(text);
    terms.forEach((t) => { if (t.length > 1) h = h.replace(new RegExp(`(${t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'ig'), '<mark>$1</mark>'); });
    return h;
  };
  const render = async () => {
    const q = norm(input.value);
    if (!q) { out.innerHTML = hint; return; }
    const data = await load();
    const terms = q.split(' ');
    const scored = [];
    for (const d of data) {
      const hay = d.h;
      if (!terms.every((t) => hay.includes(t))) continue;
      const name = norm(d.t);
      let s = 0;
      terms.forEach((t) => { if (name.startsWith(t)) s += 6; else if (name.includes(t)) s += 3; else s += 1; });
      s += d.k === 'p' ? 1 : d.k === 'c' ? 2 : 0;
      scored.push([s, d]);
    }
    scored.sort((a, b) => b[0] - a[0]);
    const groups = { c: 'Categories', p: 'Machines', a: 'Guides & articles' };
    const icons = { c: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><rect x="4" y="4" width="7" height="7" rx="1.5"/><rect x="13" y="4" width="7" height="7" rx="1.5"/><rect x="4" y="13" width="7" height="7" rx="1.5"/><rect x="13" y="13" width="7" height="7" rx="1.5"/></svg>', a: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/></svg>' };
    let html = '';
    for (const k of ['c', 'p', 'a']) {
      const rows = scored.filter(([, d]) => d.k === k).slice(0, k === 'p' ? 8 : 4);
      if (!rows.length) continue;
      html += `<div class="sr-group">${groups[k]}</div>`;
      html += rows.map(([, d]) => `<a class="sr-item" href="${d.u}">${d.i ? `<img src="${d.i}" alt="" loading="lazy">` : `<span class="sr-ico">${icons[k] || ''}</span>`}<span class="sr-text"><strong>${hl(d.t, terms)}</strong><span>${hl(d.s || '', terms)}</span></span></a>`).join('');
    }
    out.innerHTML = html || `<p class="search-hint">No matches for “${esc(input.value)}”. <a href="/enquiry/" style="text-decoration:underline">Ask us</a> — we may still supply it.</p>`;
    sel = -1;
  };
  let tmr;
  input.addEventListener('input', () => { clearTimeout(tmr); tmr = setTimeout(render, 80); });
  input.addEventListener('keydown', (e) => {
    const links = [...out.querySelectorAll('.sr-item')];
    if (!links.length) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + links.length) % links.length;
      links.forEach((l, i) => l.classList.toggle('sel', i === sel));
      links[sel].scrollIntoView({ block: 'nearest' });
    } else if (e.key === 'Enter') {
      e.preventDefault(); (links[sel] || links[0]).click();
    }
  });
}
