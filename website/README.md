# Nirav Machines India — website

A static product-catalogue site (no shop, no prices), built with [Astro](https://astro.build) and deployed on Netlify.

```
npm install
npm run dev       # http://localhost:4321
npm run build     # writes dist/
npm run preview   # serves dist/
```

## Deploying on Netlify

`netlify.toml` sits at the **repository root** and already sets the base folder (`website`), the build command, Node 22, cache headers and security headers. Connect the repository in Netlify and keep the defaults.

- **Demo / preview:** `SITE_NOINDEX = "true"` in `netlify.toml` adds `noindex, nofollow` to every page, so the demo doesn't compete with the live site in search results. **Delete that line when the site goes live** on niravmachinesindia.com.
- **Forms:** the contact, enquiry and "Let's connect" forms are Netlify Forms (`data-netlify="true"`, with a honeypot field). Submissions appear under *Forms* in the Netlify dashboard; set up e-mail notifications there.
- **Old URLs:** `public/_redirects` sends the old site's category and product URLs to their new pages.

## Where things live

| What | File |
| --- | --- |
| Company details, phone numbers, nav, top products, testimonials, FAQs, About copy | `src/data/site.js` |
| Products and categories (generated, don't hand-edit) | `src/data/catalog.json` |
| Machine page text: names, summaries, overview, features, accessories, applications | `scripts/product-copy.md` |
| Corrections to each machine's specification table | `scripts/spec_fixes.py` |
| Category names and descriptions | `TREE` in `scripts/build_data.py` |
| Articles and blog posts (Markdown) | `src/content/articles/`, `src/content/blog/` |
| Design tokens, buttons, cards, forms | `src/styles/global.css` |
| Home page sections | `src/components/home/` |
| Product images (360/600/1000 px WebP, plus transparent `-cut` versions) | `public/images/p/` |
| Category, hero and section photos | `public/images/site/` |
| Hero video (1080p desktop, 720p phones) and its poster frame; chapter times are in `src/components/home/Hero.astro` | `public/video/` |
| Logo, favicon, social share image | `public/images/brand/`, `public/favicon*`, `public/images/og/` |

### Adding a blog post or article

Create a Markdown file in `src/content/blog/` (or `articles/`) with this front matter:

```yaml
---
title: "Post title"
description: "One or two sentences for search results and cards."
date: 2026-12-01
category: "Maintenance & safety"
cover: cnc-press-brake          # a product slug: its image becomes the cover
related: [cnc-press-brake]      # product slugs shown under the post
categories: [sheet-metal/press-brakes]
---
```

### Rebuilding the catalogue

The catalogue is generated from the crawl of the old site in `content-inventory/site-data.json`:

```
python3 website/scripts/build_data.py
```

The build then applies the edited machine text in `scripts/product-copy.md` and the table corrections in `scripts/spec_fixes.py` (through `scripts/copyedit.py`, which also tidies units and spelling in every table). To change what a machine page says, edit `product-copy.md` and run the command again. Do not edit `catalog.json` by hand: the next build overwrites it. Giving a machine a new `slug:` in `product-copy.md` adds a 301 redirect from its old address.

`content-inventory/spec-review.md` lists what was changed and the specification values the team should confirm with suppliers.

`scripts/process_images.py` (background removal, studio backdrop, sizing) and `scripts/process_site_photos.py` (upscaling, colour grading, cropping) produced the images; they need Python with Pillow, OpenCV and rembg.

## Before launch: placeholders to replace

- **Testimonials** in `src/data/site.js` are labelled samples. Replace them with real customer quotes and remove the "Sample review" badge in `src/components/home/Testimonials.astro`.
- **Privacy policy** (`src/pages/privacy.astro`) is a template and needs legal review.
- **Logo:** the mark was traced from the favicon. A vector original (SVG/AI/EPS) from the brand would be sharper.
- Specifications are as published on the old site ("as stated by the manufacturer"), with clear errors corrected. Check the open items in `content-inventory/spec-review.md` with the team.
