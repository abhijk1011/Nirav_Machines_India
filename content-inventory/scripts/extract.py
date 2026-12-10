"""Extract a structured dataset of the Nirav Machines India site from the crawled files.

Usage: python3 -I extract.py <site_dir> <out_json>
"""
import glob
import html
import json
import os
import re
import sys

from bs4 import BeautifulSoup, Comment, NavigableString, Tag

SITE = sys.argv[1]
OUT = sys.argv[2]
BASE = "https://temp.niravmachinesindia.com"


def load(name):
    with open(os.path.join(SITE, name), encoding="utf-8") as f:
        return json.load(f)


def clean(s):
    s = html.unescape(s or "")
    s = s.replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- HTML -> structured text
BLOCK = {"p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "table", "tr", "br", "section"}


def is_heading_p(el):
    """A <p> whose whole text is bold is used as a section heading on this site."""
    if el.name not in ("p", "div"):
        return False
    txt = clean(el.get_text(" "))
    if not txt:
        return False
    bold = "".join(clean(b.get_text(" ")) for b in el.find_all(["strong", "b"]))
    return bold.replace(" ", "") == txt.replace(" ", "")


def html_to_blocks(fragment):
    """Return a list of (kind, text) blocks: kind in heading/para/bullet/table_row."""
    soup = BeautifulSoup(fragment or "", "html.parser")
    blocks = []

    def walk(node):
        for ch in node.children:
            if isinstance(ch, NavigableString):
                t = clean(str(ch))
                if t:
                    blocks.append(("para", t))
                continue
            if not isinstance(ch, Tag):
                continue
            n = ch.name
            if n in ("script", "style"):
                continue
            if n in ("h1", "h2", "h3", "h4", "h5", "h6"):
                t = clean(ch.get_text(" "))
                if t:
                    blocks.append(("heading", t))
            elif n in ("ul", "ol"):
                for li in ch.find_all("li", recursive=False):
                    t = clean(li.get_text(" "))
                    blocks.append(("bullet", t))  # empty bullets kept so they can be flagged
            elif n == "table":
                for tr in ch.find_all("tr"):
                    cells = [clean(c.get_text(" ")) for c in tr.find_all(["td", "th"])]
                    if any(cells):
                        blocks.append(("table_row", " | ".join(cells)))
            elif n == "p" or n == "div":
                if is_heading_p(ch) and not ch.find(["ul", "ol", "table"]):
                    blocks.append(("heading", clean(ch.get_text(" "))))
                elif ch.find(["ul", "ol", "table", "p", "div", "h1", "h2", "h3", "h4"]):
                    walk(ch)
                else:
                    # split on <br> to keep line structure
                    parts = []
                    cur = []
                    for sub in ch.descendants:
                        if isinstance(sub, Tag) and sub.name == "br":
                            parts.append(clean(" ".join(cur)))
                            cur = []
                        elif isinstance(sub, NavigableString):
                            cur.append(str(sub))
                    parts.append(clean(" ".join(cur)))
                    for p_ in parts:
                        if p_:
                            blocks.append(("para", p_))
            elif n == "br":
                continue
            else:
                if ch.find(list(BLOCK)):
                    walk(ch)
                else:
                    t = clean(ch.get_text(" "))
                    if t:
                        blocks.append(("para", t))

    walk(soup)
    return blocks


def blocks_to_text(blocks):
    out = []
    for kind, t in blocks:
        if kind == "heading":
            if out:
                out.append("")
            out.append(t.rstrip(" :").upper() if len(t) < 60 else t)
        elif kind == "bullet":
            if t:
                out.append("• " + t)
        else:
            out.append(t)
    return "\n".join(out).strip()


def sections(blocks):
    """Group blocks into (heading, [lines]) sections. Content before first heading -> ''."""
    secs = []
    cur_h, cur = "", []
    for kind, t in blocks:
        if kind == "heading":
            if cur_h or cur:
                secs.append((cur_h, cur))
            cur_h, cur = t, []
        elif t:
            cur.append(("• " + t) if kind == "bullet" else t)
    if cur_h or cur:
        secs.append((cur_h, cur))
    return secs


# ---------------------------------------------------------------- categories
cats = load("wp_cats.json")
cat_by_id = {c["id"]: c for c in cats}
for c in cats:
    c["name"] = clean(c["name"])


def ancestors(cid):
    chain = []
    while cid and cid in cat_by_id:
        chain.append(cid)
        cid = cat_by_id[cid]["parent"]
    return list(reversed(chain))


ROOT = 15  # "All Products"


def path_names(cid, drop_root=True):
    ids = ancestors(cid)
    if drop_root and ids and ids[0] == ROOT:
        ids = ids[1:]
    return [cat_by_id[i]["name"] for i in ids]


# ---------------------------------------------------------------- products
store = load("store_products_1.json") + load("store_products_2.json")
wp = {p["id"]: p for p in load("wp_products_1.json") + load("wp_products_2.json")}

prod_files = {os.path.basename(f)[len("product__"):-5]: f for f in glob.glob(os.path.join(SITE, "prod_html", "product__*.html"))}

products = []
for sp in store:
    pid = sp["id"]
    w = wp[pid]
    slug = sp["slug"]
    rec = {
        "id": pid,
        "name": clean(sp["name"]),
        "slug": slug,
        "url": sp["permalink"],
        "sku": sp["sku"],
        "date_created": w["date"],
        "date_modified": w["modified"],
        "type": sp["type"],
        "price": sp["prices"]["price"],
        "price_html": clean(re.sub("<[^>]+>", " ", sp["price_html"] or "")),
        "purchasable": sp["is_purchasable"],
        "in_stock": sp["is_in_stock"],
        "tags": [clean(t["name"]) for t in sp["tags"]],
        "brands": [clean(b["name"]) for b in sp["brands"]],
        "short_html": sp["short_description"],
        "desc_html": sp["description"],
    }
    # categories (WP assignment includes parents that were ticked)
    cids = w["product_cat"]
    leaf = [c for c in cids if not any(c != o and c in ancestors(o) for o in cids)]
    leaf_paths = sorted({tuple(path_names(c)) for c in leaf if path_names(c)}, key=lambda t: (-len(t), t))
    rec["category_ids"] = cids
    rec["category_names_assigned"] = [cat_by_id[c]["name"] for c in cids if c in cat_by_id]
    rec["category_paths"] = [" > ".join(p) for p in leaf_paths]
    prim = list(leaf_paths[0]) if leaf_paths else []
    rec["cat_l1"], rec["cat_l2"], rec["cat_l3"], rec["cat_l4"] = (prim + ["", "", "", ""])[:4]
    rec["main_categories"] = sorted({p[0] for p in leaf_paths if p})

    # short description / features
    sb = html_to_blocks(sp["short_description"])
    rec["short_text"] = blocks_to_text(sb)
    rec["short_empty_bullets"] = sum(1 for k, t in sb if k == "bullet" and not t)
    # description
    db = html_to_blocks(sp["description"])
    rec["desc_text"] = blocks_to_text(db)
    rec["desc_empty_bullets"] = sum(1 for k, t in db if k == "bullet" and not t)
    secs = sections(db)
    rec["desc_title"] = secs[0][0] if secs and secs[0][0] and secs[0][0] == next((t for k, t in db if t), "") else ""
    overview = []
    apps, std_acc, opt_acc = [], [], []
    for h, lines in secs:
        hl = h.lower()
        if not h or (h == rec["desc_title"] and not overview):
            overview.extend(l for l in lines if not l.startswith("• ") or not h)
            if h == rec["desc_title"]:
                overview.extend(l for l in lines if l.startswith("• "))
        if "application" in hl:
            apps.extend(lines)
        elif "standard accessor" in hl:
            std_acc.extend(lines)
        elif "optional accessor" in hl or "extra cost" in hl or "extra accessor" in hl:
            opt_acc.extend(lines)
    rec["overview"] = "\n".join(overview).strip()
    rec["applications"] = "\n".join(apps).strip()
    rec["std_accessories"] = "\n".join(std_acc).strip()
    rec["opt_accessories"] = "\n".join(opt_acc).strip()
    rec["desc_headings"] = [h for h, _ in secs if h]

    # images
    rec["images"] = [{"src": i["src"], "alt": i.get("alt", ""), "name": i.get("name", "")} for i in sp["images"]]

    # ---- HTML page (spec tab, related products, meta)
    f = prod_files.get(slug)
    rec["html_found"] = bool(f)
    rec["spec_tables"] = []
    rec["spec_notes"] = ""
    rec["related"] = []
    rec["meta_description"] = ""
    rec["page_title"] = ""
    rec["html_categories"] = ""
    rec["tabs"] = []
    if f:
        soup = BeautifulSoup(open(f, encoding="utf-8").read(), "html.parser")
        t = soup.find("title")
        rec["page_title"] = clean(t.get_text()) if t else ""
        md = soup.find("meta", attrs={"name": "description"})
        rec["meta_description"] = clean(md["content"]) if md and md.get("content") else ""
        pin = soup.find("span", class_="posted_in")
        rec["html_categories"] = clean(pin.get_text(" ")) if pin else ""
        rec["tabs"] = [clean(a.get_text()) for a in soup.select("ul.nav-tabs a")]
        spec = soup.find(id=re.compile(r"^web-design-wpt-"))
        if spec:
            for ti, tbl in enumerate(spec.find_all("table"), 1):
                rows = []
                for tr in tbl.find_all("tr"):
                    cells = []
                    for c in tr.find_all(["td", "th"]):
                        span = int(c.get("colspan", 1) or 1)
                        cells.append({"text": clean(c.get_text(" ")), "span": span, "th": c.name == "th"})
                    if not cells:
                        continue
                    is_head = ("spec-table-head" in (tr.get("class") or [])) or all(x["th"] for x in cells)
                    rows.append({"head": is_head, "cells": cells})
                rec["spec_tables"].append(rows)
            # text outside tables
            sp_copy = BeautifulSoup(str(spec), "html.parser")
            for tb in sp_copy.find_all("table"):
                tb.decompose()
            rec["spec_notes"] = blocks_to_text(html_to_blocks(str(sp_copy)))
        rel = soup.select("section.related li.product, div.related li.product, .related .product")
        names = []
        for r in rel:
            h = r.find(["h2", "h3", "h4", "h5"])
            if h:
                n = clean(h.get_text())
                if n and n not in names:
                    names.append(n)
        rec["related"] = names
    products.append(rec)


# ---- flatten spec tables: models + long format
GENERIC = {"value", "values", "details", "detail", "specification", "specifications", "parameters", "parameter", "description", "",
           "unit", "units", "item", "items", "model", "type"}


def expand(row):
    out = []
    for c in row["cells"]:
        out.extend([c["text"]] * c["span"])
    return out


def has_digit(s):
    return bool(re.search(r"\d", s or ""))


MODEL_HDR = re.compile(r"model|type|item|size of machine", re.I)


def digit_share(vals):
    vals = [v for v in vals if v]
    return sum(has_digit(v) for v in vals) / max(len(vals), 1)


for rec in products:
    models, params, orient = [], [], []
    for ti, rows in enumerate(rec["spec_tables"], 1):
        header = None
        section = ""
        data = []
        for r in rows:
            cells = expand(r)
            nonempty = [c for c in r["cells"] if c["text"]]
            all_th = all(c["th"] for c in r["cells"])
            wide = len(r["cells"]) <= 2 and any(c["span"] > 1 for c in r["cells"])
            if (wide and (header is None or all_th)) or len(r["cells"]) == 1:
                section = " : ".join(c["text"] for c in nonempty)
                continue
            if header is None:
                header = cells
                continue
            if r["head"]:
                continue  # header continuation row (units, sub-columns)
            data.append(cells)
        if not data or not header:
            continue
        top = [h for h in header[1:] if h]
        model_like = bool(MODEL_HDR.search(header[0] or ""))
        first_col = [c[0] for c in data if c and c[0]]
        transposed = model_like and len(top) > 1 and digit_share(top) < 0.5 and digit_share(first_col) >= 0.7
        orient.append("Models listed down first column" if transposed else "Models listed across top row")
        if transposed:
            for cells in data:
                others = [c for c in cells[1:] if c]
                if not cells[0] or digit_share(others) < 0.5:
                    continue  # unit / sub-header rows such as "Type | (mm) | (mm)"
                if cells[0] not in models:
                    models.append(cells[0])
            for h in header[1:]:
                if h and h not in params:
                    params.append(h)
        else:
            if model_like or digit_share(top) >= 0.5:
                for m in top:
                    if m.lower() not in GENERIC and m not in models:
                        models.append(m)
            for cells in data:
                if cells[0] and cells[0] not in params:
                    params.append(cells[0])
    rec["models"] = models
    rec["spec_params"] = params
    rec["spec_orientation"] = sorted(set(orient))

MODEL_OVERRIDES = {
    # tables whose layout defeats the generic rules; values read off the live page
    "V Notching Pedal Shearing": ["JTSM-V Notch"],
    "Heavy Duty Swing Shear Cut to Length Line": ["RMT100 – 8000 mm – 8B"],
    "Bench Lathe CQ6230D": ["CQ6230D (Variable-speed)"],
}
for rec in products:
    if rec["name"] in MODEL_OVERRIDES:
        rec["models"] = MODEL_OVERRIDES[rec["name"]]

# ---- th -> td corruption on the live site (e.g. "Widtd" for "Width")
LEGIT_TD = {"std", "ltd"}
for rec in products:
    blob = " ".join([rec["short_text"], rec["desc_text"], rec["spec_notes"]] +
                    [c["text"] for t in rec["spec_tables"] for r in t for c in r["cells"]])
    words = {}
    for w in re.findall(r"[A-Za-z]*td[A-Za-z]*", blob):
        if w.lower() in LEGIT_TD:
            continue
        words[w] = words.get(w, 0) + 1
    rec["td_corruption"] = {w: w.replace("td", "th").replace("Td", "Th") for w in sorted(words)}
    rec["td_corruption_count"] = sum(words.values())


# ---------------------------------------------------------------- category records
prod_by_cat = {}
for rec in products:
    for c in rec["category_ids"]:
        prod_by_cat.setdefault(c, []).append(rec["name"])
children = {}
for c in cats:
    children.setdefault(c["parent"], []).append(c["id"])


def descendants(cid):
    out = []
    for k in children.get(cid, []):
        out.append(k)
        out.extend(descendants(k))
    return out


cat_records = []
for c in cats:
    ids = ancestors(c["id"])
    names = path_names(c["id"], drop_root=False)
    desc_ids = descendants(c["id"])
    all_prods = set(prod_by_cat.get(c["id"], []))
    for d in desc_ids:
        all_prods.update(prod_by_cat.get(d, []))
    cat_records.append({
        "id": c["id"],
        "name": c["name"],
        "slug": c["slug"],
        "parent_id": c["parent"],
        "parent_name": cat_by_id[c["parent"]]["name"] if c["parent"] in cat_by_id else "",
        "level": len(ids) - 1,  # All Products = 0
        "path": " > ".join(names),
        "url": c["link"],
        "wp_count": c["count"],
        "direct_products": sorted(set(prod_by_cat.get(c["id"], []))),
        "all_products": sorted(all_prods),
        "children": [cat_by_id[k]["name"] for k in children.get(c["id"], [])],
        "description": clean(re.sub("<[^>]+>", " ", c["description"] or "")),
    })

# ---------------------------------------------------------------- pages / posts / cpts
pages = load("pages.json")
page_recs = []
for p in pages:
    blocks = html_to_blocks(p["content"]["rendered"])
    page_recs.append({
        "id": p["id"], "slug": p["slug"], "title": clean(p["title"]["rendered"]), "url": p["link"],
        "date": p["date"], "modified": p["modified"], "parent": p["parent"],
        "text": blocks_to_text(blocks), "words": len(blocks_to_text(blocks).split()),
    })
posts = load("posts.json")
post_recs = [{
    "id": p["id"], "slug": p["slug"], "title": clean(p["title"]["rendered"]), "url": p["link"], "date": p["date"],
    "words": len(clean(re.sub("<[^>]+>", " ", p["content"]["rendered"])).split()),
    "text": clean(re.sub("<[^>]+>", " ", p["content"]["rendered"]))[:400],
} for p in posts]

cpt = []
for kind, d in (("Service", "svc_html"), ("Project", "proj_html")):
    for f in sorted(glob.glob(os.path.join(SITE, d, "*.html"))):
        soup = BeautifulSoup(open(f, encoding="utf-8").read(), "html.parser")
        t = soup.find("title")
        slug = os.path.basename(f)[:-5].split("__", 1)[1]
        cpt.append({"type": kind, "title": clean(t.get_text()).replace(" – Nirav Machines India", ""),
                    "url": f"{BASE}/{'services' if kind == 'Service' else 'projects'}/{slug}/"})


# ---------------------------------------------------------------- page content in order (real pages)
def ordered_elements(fragment):
    """Walk a page in document order, emitting headings, text, list items, buttons, images, counters."""
    soup = BeautifulSoup(fragment, "html.parser")
    for s_ in soup(["script", "style", "noscript"]):
        s_.decompose()
    out = []
    seen_img = set()
    consumed = set()

    def mark(el):
        for d in el.descendants:
            consumed.add(id(d))

    def is_block(t):
        return t.name in ("p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "img", "table", "section") or t.name.startswith("rs-")

    for el in soup.descendants:
        if id(el) in consumed:
            continue
        if isinstance(el, Comment):
            continue
        if isinstance(el, NavigableString):
            t = clean(str(el))
            if t and el.parent is not None and el.parent.name not in ("script", "style"):
                out.append(("Text", t, ""))
            continue
        if not isinstance(el, Tag):
            continue
        n = el.name
        cls = " ".join(el.get("class") or [])
        if n == "img":
            src = el.get("data-src") or el.get("src") or ""
            if src and src not in seen_img and not src.startswith("data:") and "dummy.png" not in src:
                seen_img.add(src)
                out.append(("Image", clean(el.get("alt", "")), src))
            continue
        if "elementor-counter" in cls and el.find(attrs={"data-to-value": True}):
            num = el.find(attrs={"data-to-value": True})["data-to-value"]
            title = el.find(class_="elementor-counter-title")
            suf = el.find(class_="elementor-counter-number-suffix")
            out.append(("Counter", f"{num}{clean(suf.get_text()) if suf else ''} {clean(title.get_text()) if title else ''}".strip(), ""))
            mark(el)
            continue
        if n == "a" and "elementor-button" in cls:
            out.append(("Button", clean(el.get_text(" ")), el.get("href", "")))
            mark(el)
            continue
        if n in ("h1", "h2", "h3", "h4", "h5", "h6"):
            t = clean(el.get_text(" "))
            if t:
                out.append((n.upper(), t, ""))
            mark(el)
            continue
        if n == "li" and not el.find(["li", "p", "img"]):
            t = clean(el.get_text(" "))
            if t:
                out.append(("List item", t, ""))
            mark(el)
            continue
        if n == "a" and not el.find(is_block):
            t = clean(el.get_text(" "))
            if t:
                out.append(("Link", t, el.get("href", "")))
            mark(el)
            continue
        if (n == "p" or is_block(el)) and not el.find(is_block):
            t = clean(el.get_text(" "))
            if t:
                out.append(("Paragraph" if n == "p" else "Text", t, ""))
            mark(el)
    ded = []
    for x in out:
        if not ded or ded[-1] != x:
            ded.append(x)
    return ded


content_pages = {}
real = {"home": 17, "about-us": 213, "contact-us": 40, "pneumatic-accessories": 2826, "privacy-policy": 3}
pages_by_id = {p["id"]: p for p in pages}
for slug, pid in real.items():
    content_pages[slug] = ordered_elements(pages_by_id[pid]["content"]["rendered"])

# header/footer from rendered home html
home = open(os.path.join(SITE, "home.html"), encoding="utf-8").read()
hsoup = BeautifulSoup(home, "html.parser")


def menu_items(container):
    items = []

    def walk(ul, depth):
        for li in ul.find_all("li", recursive=False):
            a = li.find("a", recursive=False) or li.find("a")
            if a:
                items.append({"level": depth, "label": clean(a.get_text(" ")), "url": a.get("href", "")})
            sub = li.find("ul")
            if sub:
                walk(sub, depth + 1)
    ul = container.find("ul") if container else None
    if ul:
        walk(ul, 0)
    return items


header = hsoup.find("header")
nav = None
for ul in header.find_all("ul"):
    if ul.find("a", string=re.compile("About Us")):
        nav = ul
        break
header_menu = []


def walk_nav(ul, depth):
    for li in ul.find_all("li", recursive=False):
        a = li.find("a")
        if a:
            header_menu.append({"level": depth, "label": clean(a.get_text(" ")), "url": a.get("href", "")})
        sub = li.find("ul")
        if sub:
            walk_nav(sub, depth + 1)


walk_nav(nav, 1)
footer = hsoup.find("footer")
footer_text = "\n".join(l for l in (clean(x) for x in footer.get_text("\n").split("\n")) if l)
footer_links = [{"label": clean(a.get_text(" ")), "url": a.get("href", "")} for a in footer.find_all("a") if clean(a.get_text(" "))]
socials = sorted({a["href"] for a in hsoup.find_all("a", href=True) if re.search(r"facebook|instagram|linkedin|twitter|youtube", a["href"])})
logos = sorted({i.get("src") for i in hsoup.find_all("img") if "logo" in (i.get("src") or "")})
home_buttons = [{"label": clean(a.get_text(" ")), "url": a.get("href", "")} for a in hsoup.find_all("a", href=True) if "View Products" in a.get_text()]
quote_btn = [a.get("href") for a in hsoup.find_all("a") if "Request a Quote" in a.get_text()]

data = {
    "products": products, "categories": cat_records, "pages": page_recs, "posts": post_recs, "cpt": cpt,
    "content_pages": content_pages, "header_menu": header_menu, "footer_text": footer_text,
    "footer_links": footer_links, "socials": socials, "logos": logos, "home_buttons": home_buttons,
    "quote_btn": quote_btn,
}
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
print("products", len(products), "categories", len(cat_records), "pages", len(page_recs), "posts", len(post_recs), "cpt", len(cpt))
print("header menu items", len(header_menu), "socials", socials, "logos", logos, "quote", quote_btn)
