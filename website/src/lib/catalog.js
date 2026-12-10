import data from '../data/catalog.json';
import meta from '../data/image-meta.json';

export const products = data.products;
export const categories = data.categories;

const bySlug = new Map(products.map((p) => [p.slug, p]));
const catByKey = new Map(categories.map((c) => [c.path.join('/'), c]));

export const getProduct = (slug) => bySlug.get(slug);
export const getCategory = (path) => catByKey.get(Array.isArray(path) ? path.join('/') : path);
export const mains = categories.filter((c) => c.level === 1);
export const childrenOf = (cat) => cat.children.map((s) => getCategory([...cat.path, s])).filter(Boolean);
export const productsIn = (cat) => cat.products.map(getProduct).filter(Boolean);

export const productUrl = (p) => `/product/${p.slug}/`;

/** Image helpers. Every product image has -360/-600/-1000 webp; cut-outs also have -cut. */
const BASE = '/images/p/';
export const imgKind = (key) => meta[key]?.kind ?? 'cutout';
export const hasCut = (key) => !!meta[key]?.cut;
export const img = (key, size = 600) => `${BASE}${key}-${size}.webp`;
export const srcset = (key) => `${img(key, 360)} 360w, ${img(key, 600)} 600w, ${img(key, 1000)} 1000w`;
export const cut = (key) => (hasCut(key) ? `${BASE}${key}-cut.webp` : img(key, 1000));
export const mainImage = (p) => p.images[0];

export const breadcrumbsFor = (path) => {
  const out = [{ label: 'Products', href: '/products/' }];
  for (let i = 1; i <= path.length; i++) {
    const c = getCategory(path.slice(0, i));
    if (c) out.push({ label: c.name, href: c.url });
  }
  return out;
};

export const mainOf = (p) => getCategory(p.path.slice(0, 1));
export const leafOf = (p) => getCategory(p.path);

/** Related products: same leaf first, then same parent, excluding the product itself. */
export const relatedTo = (p, n = 4) => {
  const seen = new Set([p.slug]);
  const out = [];
  for (let depth = p.path.length; depth >= 1 && out.length < n; depth--) {
    const c = getCategory(p.path.slice(0, depth));
    for (const s of c?.products ?? []) {
      if (!seen.has(s)) { seen.add(s); out.push(getProduct(s)); if (out.length >= n) break; }
    }
  }
  return out.filter(Boolean);
};

/** A short, card-friendly line for a product. */
export const blurb = (p, max = 120) => {
  const s = (p.summary || '').trim();
  if (s.length <= max) return s;
  const cut = s.slice(0, max);
  return cut.slice(0, cut.lastIndexOf(' ')).replace(/[,;:–—-]\s*$/, '') + '…';
};

export const counts = {
  products: products.length,
  categories: categories.length,
  mains: mains.length,
  models: products.reduce((n, p) => n + p.models.length, 0),
};

/** Representative product (and image) for a category tile. */
const REP = {
  'sheet-metal': 'cnc-press-brake',
  'sheet-metal/power-presses': 'nirav-c-type-power-press',
  'sheet-metal/roll-folding-machines': 'motorised-slip-rolling-machine',
  'sheet-metal/coil-handling-systems': 'nchw2a-3-in-1-decoiler-straightener-feeder',
  machining: 'universal-lathe-machine',
  'machining/lathe-machines': 'universal-lathe-machine',
  'machining/tapping-machines': '12-mm-tapping-machine',
  laser: 'laser-cutting-machine',
  welding: 'pneumatic-spot-welding-machine',
  pneumatics: 'screw-air-compressor',
  'pneumatics/air-compressors': 'screw-air-compressor',
};
export const repProduct = (cat) => getProduct(REP[cat.path.join('/')]) ?? productsIn(cat).find((p) => imgKind(p.images[0]) === 'cutout') ?? productsIn(cat)[0];
export const repImage = (cat, size = 360) => img(mainImage(repProduct(cat)), size);

/** Split "Heading: detail" bullets so the heading can be bold. Returns [lead|null, rest]. */
export function splitLead(text) {
  const m = /^((?:[^:.]|(?<=\d)\.(?=\d)){2,60}?)\s*:\s+(.+)$/.exec(text);
  return m ? [m[1], m[2]] : [null, text];
}
