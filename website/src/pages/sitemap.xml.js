import { getCollection } from 'astro:content';
import { products, categories } from '../lib/catalog.js';

export async function GET({ site }) {
  const urls = ['/', '/products/', '/about/', '/contact/', '/enquiry/', '/faq/', '/articles/', '/blog/', '/privacy/'];
  categories.forEach((c) => urls.push(c.url));
  products.forEach((p) => urls.push(`/product/${p.slug}/`));
  (await getCollection('articles')).forEach((e) => urls.push(`/articles/${e.id}/`));
  (await getCollection('blog')).forEach((e) => urls.push(`/blog/${e.id}/`));
  const body = `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.map((u) => `  <url><loc>${new URL(u, site).href}</loc></url>`).join('\n')}\n</urlset>\n`;
  return new Response(body, { headers: { 'Content-Type': 'application/xml' } });
}
