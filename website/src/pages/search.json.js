import { getCollection } from 'astro:content';
import { products, categories, img, mainImage, leafOf, getCategory } from '../lib/catalog.js';

const norm = (s) => s.toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g, ' ').trim();

export async function GET() {
  const out = [];
  for (const c of categories) {
    const parent = c.parent ? getCategory(c.path.slice(0, -1)) : null;
    out.push({ k: 'c', t: c.name, s: `${c.products.length} machines${parent ? ` · ${parent.name}` : ''}`, u: c.url, h: norm(`${c.name} ${parent?.name ?? ''}`) });
  }
  for (const p of products) {
    const leaf = leafOf(p);
    out.push({ k: 'p', t: p.name, s: [leaf?.name, p.models.slice(0, 4).join(', ')].filter(Boolean).join(' · '), u: `/product/${p.slug}/`, i: img(mainImage(p), 360), h: norm(`${p.name} ${p.models.join(' ')} ${p.path.map((x) => getCategory(p.path.slice(0, p.path.indexOf(x) + 1))?.name ?? '').join(' ')}`) });
  }
  for (const [col, base] of [['articles', '/articles/'], ['blog', '/blog/']]) {
    for (const e of await getCollection(col)) out.push({ k: 'a', t: e.data.title, s: e.data.category, u: `${base}${e.id}/`, h: norm(`${e.data.title} ${e.data.description}`) });
  }
  return new Response(JSON.stringify(out), { headers: { 'Content-Type': 'application/json' } });
}
