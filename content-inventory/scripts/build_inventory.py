"""Build the website content inventory workbook from data.json.

Usage: python3 -I build_inventory.py <data.json> <menu_status.tsv> <out.xlsx>
"""
import collections
import hashlib
import json
import re
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

DATA, STATUS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
d = json.load(open(DATA, encoding="utf-8"))
BASE = "https://temp.niravmachinesindia.com"
CAPTURED = "10 Dec 2026"

status = {}
for line in open(STATUS, encoding="utf-8"):
    parts = line.rstrip("\n").split("\t")
    if len(parts) >= 2:
        status[parts[0]] = (parts[1], parts[2] if len(parts) > 2 else "")

# ------------------------------------------------------------------ styles
FONT = "Arial"
F_BASE = Font(name=FONT, size=10)
F_BOLD = Font(name=FONT, size=10, bold=True)
F_HDR = Font(name=FONT, size=10, bold=True, color="FFFFFF")
F_TITLE = Font(name=FONT, size=16, bold=True, color="1F3864")
F_SUB = Font(name=FONT, size=11, bold=True, color="1F3864")
F_LINK = Font(name=FONT, size=10, color="0563C1", underline="single")
F_MUTED = Font(name=FONT, size=9, color="666666")
FILL_HDR = PatternFill("solid", fgColor="1F3864")
FILL_PROD = PatternFill("solid", fgColor="D9E1F2")
FILL_THEAD = PatternFill("solid", fgColor="EDEDED")
FILL_CAPTION = PatternFill("solid", fgColor="FFF2CC")
FILL_WARN = PatternFill("solid", fgColor="FCE4D6")
FILL_L1 = PatternFill("solid", fgColor="D9E1F2")
THIN = Side(style="thin", color="BFBFBF")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP_TOP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
MAXLEN = 32000


def cut(v):
    if isinstance(v, str) and len(v) > MAXLEN:
        return v[:MAXLEN] + " …[truncated]"
    return v


def write_table(ws, headers, rows, widths, link_cols=(), row_height=None, freeze="A2"):
    for ci, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=ci, value=h)
        c.font, c.fill, c.alignment, c.border = F_HDR, FILL_HDR, CENTER, BORDER
    ws.row_dimensions[1].height = 32
    for ri, row in enumerate(rows, 2):
        for ci, v in enumerate(row, 1):
            c = ws.cell(row=ri, column=ci, value=cut(v))
            c.font, c.alignment, c.border = F_BASE, WRAP_TOP, BORDER
            if ci in link_cols and isinstance(v, str) and v.startswith("http"):
                c.hyperlink = v
                c.font = F_LINK
        if row_height:
            ws.row_dimensions[ri].height = row_height
    for ci, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(ci)].width = w
    ws.freeze_panes = freeze
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{len(rows) + 1}"


products = d["products"]
cats = d["categories"]
cat_by_id = {c["id"]: c for c in cats}

# ------------------------------------------------------------------ per-product data-quality notes
NAME_NOTES = {
    "rterty": 'Title is placeholder text "rterty". URL slug and content show it is the "2 in 1 Uncoiler Leveler".',
    "Laser Making Machine": 'Title typo: "Making" should be "Marking" (description is about laser marking).',
    "Hydraulic CNC GUilotine Shearing Machine": 'Title typo: "GUilotine" should be "Guillotine".',
    "Mechanical Theess Roller Rolling Machine": 'Title typo: "Theess" should be "Three".',
    "Motorside Slip Rolling Machine": 'Title typo: "Motorside" should be "Motorised".',
    "KGS Surface Grinder Machines – KGS620AHR / KGS620AHD": "Spec table lists KGS1640 / KGS1632 models, not KGS620. Verify the correct table.",
    "All Geared Precision Radial Drilling Machine MAG-2": "Title says MAG-2 but the spec table lists MAG-3 and MAG-4. Verify.",
    "Universal Lathe Machine": "Not assigned to any category, so it cannot be reached from category pages or menus.",
    "Laser Welding Machine": 'Filed under Welding. The Home page advertises a separate "Laser" category (its link is a 404).',
    "Laser Making Machine ": "",
    "Laser Cutting Machine": 'Filed under Welding. The Home page advertises a separate "Laser" category (its link is a 404).',
    "NCF Servo Roll Feeder": 'Filed under "Pneumatic feeder" although empty "Servo Feeder" and "Roll Feeder" categories exist.',
    "RFS High Speed Roller Feeder": 'Filed under "Pneumatic feeder" although an empty "Roll Feeder" category exists.',
    "Hydraulic Profile Bending Machine": 'Filed under "Roll Folding Machine" although an empty "Profile Bending" category exists.',
    "Automatic Pitch Control Tapping Machine 19mm": 'Filed under "Manual Tapping Machine" although a "Pitch Control Tapping Machine" category exists.',
    "Surface Grinders": "Generic title; consider naming the actual model.",
    "CNC lathe CK6130S,CK6136S,CK6140S": 'Title formatting, e.g. "CNC Lathe CK6130S / CK6136S / CK6140S".',
    "Motorised Beading Machine": "Spec table is identical to Motorside Slip Rolling Machine (ESR slip-roll models). Likely copied; verify.",
}
NAME_NOTES["Laser Making Machine"] += ' Filed under Welding; the Home page advertises a separate "Laser" category (404).'
NAME_NOTES.pop("Laser Making Machine ", None)

dup_groups = {"spec": collections.defaultdict(list), "desc": collections.defaultdict(list), "short": collections.defaultdict(list)}
for p in products:
    dup_groups["spec"][hashlib.md5(json.dumps(p["spec_tables"]).encode()).hexdigest()].append(p["name"])
    dup_groups["desc"][hashlib.md5(p["desc_text"].encode()).hexdigest()].append(p["name"])
    dup_groups["short"][hashlib.md5(p["short_text"].encode()).hexdigest()].append(p["name"])
sku_counts = collections.Counter(p["sku"] for p in products)


def product_notes(p):
    notes = []
    if p["name"] in NAME_NOTES and NAME_NOTES[p["name"]]:
        notes.append(NAME_NOTES[p["name"]])
    if p["td_corruption"]:
        pairs = ", ".join(f"{k}→{v}" for k, v in list(p["td_corruption"].items())[:12])
        more = " …" if len(p["td_corruption"]) > 12 else ""
        notes.append(f'Text corruption ("th" shown as "td", {p["td_corruption_count"]}×): {pairs}{more}')
    for kind, label in (("spec", "spec table"), ("desc", "description"), ("short", "key-features text")):
        key = {"spec": hashlib.md5(json.dumps(p["spec_tables"]).encode()).hexdigest(),
               "desc": hashlib.md5(p["desc_text"].encode()).hexdigest(),
               "short": hashlib.md5(p["short_text"].encode()).hexdigest()}[kind]
        others = [n for n in dup_groups[kind][key] if n != p["name"]]
        if others:
            notes.append(f"Identical {label} to: " + "; ".join(others))
    if p["short_empty_bullets"] or p["desc_empty_bullets"]:
        notes.append("Contains an empty bullet point.")
    if sku_counts[p["sku"]] > 1:
        notes.append(f"SKU shared with {sku_counts[p['sku']] - 1} other product(s).")
    if len(p["sku"]) > 20:
        notes.append(f"SKU malformed ({len(p['sku'])} characters of '-1-2' suffixes from repeated duplication).")
    return "\n".join(notes)


# ------------------------------------------------------------------ workbook
wb = Workbook()
ws_over = wb.active
ws_over.title = "Overview"

# ---------- Products
ws = wb.create_sheet("Products")
P_HEAD = [
    "S.No", "Product ID", "Product Name (as on site)", "Heading inside Description",
    "Main Category", "Sub-Category", "Type", "Sub-Type", "Full Category Path", "All Categories Ticked",
    "Spec Tables (count)", "Models / Variants (count)", "Model Numbers",
    "Key Features / Summary (beside image)", "Overview (description intro)", "Applications",
    "Standard Accessories", "Optional / Extra Accessories", "Full Description (complete text)",
    "Description Section Headings", "Spec Table Layout", "Spec Parameters Covered", "Notes inside Spec Tab",
    "Images (count)", "Main Image URL", "All Image URLs", "SKU (as on site)", "Price shown",
    "Product URL", "URL Slug", "Date Created", "Last Modified", "Data-Quality Notes (for redesign)",
]
order = sorted(products, key=lambda p: (p["cat_l1"] or "zz", p["cat_l2"], p["cat_l3"], p["cat_l4"], p["name"].lower()))
rows = []
for i, p in enumerate(order, 1):
    imgs = [x["src"] for x in p["images"]]
    rows.append([
        i, p["id"], p["name"], p["desc_title"],
        p["cat_l1"] or "(no category)", p["cat_l2"], p["cat_l3"], p["cat_l4"],
        "\n".join(p["category_paths"]), ", ".join(p["category_names_assigned"]),
        len(p["spec_tables"]), len(p["models"]), ", ".join(p["models"]),
        p["short_text"], p["overview"], p["applications"], p["std_accessories"], p["opt_accessories"],
        p["desc_text"], " | ".join(p["desc_headings"]), "; ".join(p["spec_orientation"]),
        ", ".join(p["spec_params"]), p["spec_notes"],
        len(imgs), imgs[0] if imgs else "", "\n".join(imgs), p["sku"],
        "No price shown (₹0, enquiry only)" if p["price"] in ("0", "", None) else p["price"],
        p["url"], p["slug"], p["date_created"][:10], p["date_modified"][:10], product_notes(p),
    ])
P_W = [6, 9, 34, 30, 13, 22, 22, 20, 40, 30, 9, 9, 40, 50, 55, 40, 40, 40, 70, 30, 22, 45, 30, 8, 45, 45, 22, 18, 45, 28, 11, 11, 60]
write_table(ws, P_HEAD, rows, P_W, link_cols=(25, 29), row_height=96, freeze="D2")
for ri in range(2, len(rows) + 2):
    if ws.cell(row=ri, column=33).value:
        ws.cell(row=ri, column=33).fill = FILL_WARN
P_COL = {h: get_column_letter(i) for i, h in enumerate(P_HEAD, 1)}
P_LAST = len(rows) + 1
prod_row_by_id = {p["id"]: i + 2 for i, p in enumerate(order)}

# ---------- Spec Tables (faithful copy)
ws = wb.create_sheet("Spec Tables")
max_cells = max((sum(c["span"] for c in r["cells"]) for p in products for t in p["spec_tables"] for r in t), default=1)
S_HEAD = ["Product ID", "Product Name", "Table #", "Row Type"] + [f"Col {i}" for i in range(1, max_cells + 1)]
for ci, h in enumerate(S_HEAD, 1):
    c = ws.cell(row=1, column=ci, value=h)
    c.font, c.fill, c.alignment, c.border = F_HDR, FILL_HDR, CENTER, BORDER
r = 2
for p in order:
    # product banner row
    ws.cell(row=r, column=1, value=p["id"])
    ws.cell(row=r, column=2, value=p["name"])
    ws.cell(row=r, column=4, value="Product")
    ws.cell(row=r, column=5, value=f'{p["name"]}  —  {" / ".join(p["category_paths"]) or "(no category)"}  —  {p["url"]}')
    for ci in range(1, len(S_HEAD) + 1):
        c = ws.cell(row=r, column=ci)
        c.fill, c.font = FILL_PROD, F_BOLD
    r += 1
    for ti, t in enumerate(p["spec_tables"], 1):
        for row in t:
            ws.cell(row=r, column=1, value=p["id"]).font = F_MUTED
            ws.cell(row=r, column=2, value=p["name"]).font = F_MUTED
            ws.cell(row=r, column=3, value=ti).font = F_MUTED
            is_caption = len(row["cells"]) <= 2 and any(c["span"] > 1 for c in row["cells"]) and all(c["th"] for c in row["cells"])
            kind = "Caption" if is_caption else ("Header" if row["head"] else "Data")
            ws.cell(row=r, column=4, value=kind).font = F_MUTED
            col = 5
            for cell in row["cells"]:
                c = ws.cell(row=r, column=col, value=cut(cell["text"]))
                c.font = F_BOLD if (row["head"] or cell["th"] or col == 5) else F_BASE
                c.alignment = WRAP_TOP if col == 5 else Alignment(horizontal="center", vertical="top", wrap_text=True)
                c.border = BORDER
                if kind == "Header":
                    c.fill = FILL_THEAD
                elif kind == "Caption":
                    c.fill = FILL_CAPTION
                if cell["span"] > 1:
                    ws.merge_cells(start_row=r, start_column=col, end_row=r, end_column=col + cell["span"] - 1)
                col += cell["span"]
            r += 1
    if p["spec_notes"]:
        ws.cell(row=r, column=1, value=p["id"]).font = F_MUTED
        ws.cell(row=r, column=2, value=p["name"]).font = F_MUTED
        ws.cell(row=r, column=4, value="Note").font = F_MUTED
        c = ws.cell(row=r, column=5, value=cut(p["spec_notes"]))
        c.font, c.alignment = F_BASE, WRAP_TOP
        r += 1
    r += 1  # spacer
ws.column_dimensions["A"].width = 9
ws.column_dimensions["B"].width = 26
ws.column_dimensions["C"].width = 7
ws.column_dimensions["D"].width = 9
ws.column_dimensions["E"].width = 34
for ci in range(6, len(S_HEAD) + 1):
    ws.column_dimensions[get_column_letter(ci)].width = 14
ws.freeze_panes = "E2"
ws.auto_filter.ref = f"A1:D{r}"
SPEC_LAST = r

# ---------- Categories
ws = wb.create_sheet("Categories")
children = collections.defaultdict(list)
for c in cats:
    children[c["parent_id"]].append(c)
menu_urls = {m["url"] for m in d["header_menu"]}
CAT_NOTES = {
    "Horizontal Bandsaw Doulbe Column Fully Automatic": 'Typo: "Doulbe" → "Double". Category holds a single product (acts as a product name).',
    "Double Column Bandsaw Machine": "Category holds a single product (acts as a product name).",
    "Horizontal Swing Arm Metal Cutting Bandsaw": "Category holds a single product (acts as a product name).",
    "Cut To Lenght": 'Typo: "Lenght" → "Length".',
    "Decoiler and Straightner": 'Typo: "Straightner" → "Straightener".',
    "Straightner": 'Typo: "Straightner" → "Straightener".',
    "Zigzag Feder decoiler and Straightner": 'Typos: "Feder" → "Feeder", "Straightner" → "Straightener"; capitalisation.',
    "Boster Air Compressor": 'Typo: "Boster" → "Booster".',
    "Cone Pully": 'Typo: "Pully" → "Pulley".',
    "Press brake": 'Capitalisation: "Press Brake".',
    "Imported All geared": 'Capitalisation: "Imported All Geared".',
    "Rotary grinding Machine": 'Capitalisation: "Rotary Grinding Machine".',
    "Pneumatic feeder": 'Capitalisation: "Pneumatic Feeder". Also holds NCF Servo Roll Feeder and RFS High Speed Roller Feeder, which are not pneumatic.',
    "Decoiler": 'URL slug is "decoiler-decoiler".',
    "Servo Feeder": "Empty, while NCF Servo Roll Feeder is filed under Pneumatic feeder.",
    "Roll Feeder": "Empty, while RFS High Speed Roller Feeder and NCF Servo Roll Feeder are filed under Pneumatic feeder.",
    "Profile Bending": "Empty, while Hydraulic Profile Bending Machine is filed under Roll Folding Machine.",
    "Pneumatic Accessories": 'Empty category. The menu item instead opens a separate page (Filters, FRL Units, Pneumatic Gun).',
    "General": "Empty, yet linked from both the header and footer menus.",
    "Pitch Control Tapping Machine": "Automatic Pitch Control Tapping Machine 19mm is filed under Manual Tapping Machine instead.",
    "All Products": "Root category containing everything.",
}
cat_rows = []


def dfs(pid, depth):
    for c in sorted(children.get(pid, []), key=lambda x: x["name"].lower()):
        notes = []
        if c["parent_id"] in cat_by_id and cat_by_id[c["parent_id"]]["name"] == c["name"]:
            notes.append(f'Same name as its parent ("{c["name"]} > {c["name"]}"); redundant level.')
        if c["name"] in CAT_NOTES:
            notes.append(CAT_NOTES[c["name"]])
        if not c["all_products"]:
            notes.insert(0, "EMPTY – no products." + (" Linked in header menu → visitors see “No products were found”." if c["url"] in menu_urls else ""))
        cat_rows.append([
            c["id"], c["level"], ("      " * max(c["level"] - 1, 0)) + ("└ " if c["level"] > 1 else "") + c["name"] if c["level"] else c["name"],
            c["name"], c["path"].replace("All Products > ", "") if c["level"] else c["path"],
            c["parent_name"], c["slug"], c["url"],
            len(c["direct_products"]), len(c["all_products"]), c["wp_count"],
            ", ".join(sorted(x for x in c["children"])), "\n".join(c["direct_products"]),
            "Yes" if c["url"] in menu_urls else "No", "\n".join(notes), c["description"] or "(none)",
        ])
        dfs(c["id"], depth + 1)


dfs(0, 0)
C_HEAD = ["Category ID", "Level", "Category Tree", "Category Name", "Full Path", "Parent Category", "URL Slug", "Category URL",
          "Products Directly Assigned", "Products incl. Sub-Categories", "Count reported by site", "Sub-Categories",
          "Products Directly in this Category", "In Header Menu?", "Notes (for redesign)", "Category Description on site"]
write_table(ws, C_HEAD, cat_rows, [9, 6, 48, 34, 60, 24, 34, 50, 10, 11, 9, 40, 50, 9, 60, 14], link_cols=(8,), freeze="D2")
for ri, row in enumerate(cat_rows, 2):
    if row[1] == 1:
        for ci in range(1, len(C_HEAD) + 1):
            ws.cell(row=ri, column=ci).fill = FILL_L1
            ws.cell(row=ri, column=ci).font = F_BOLD
    if row[9] == 0:
        ws.cell(row=ri, column=10).fill = FILL_WARN
    if row[14]:
        ws.cell(row=ri, column=15).fill = FILL_WARN
C_LAST = len(cat_rows) + 1

# ---------- Product Images
ws = wb.create_sheet("Product Images")
img_rows = []
for p in order:
    for k, im in enumerate(p["images"], 1):
        img_rows.append([p["id"], p["name"], p["cat_l1"] or "(no category)", k, "Main image" if k == 1 else "Gallery",
                         im["src"], im["src"].rsplit("/", 1)[-1], im["alt"] or "(empty)"])
write_table(ws, ["Product ID", "Product Name", "Main Category", "Image #", "Role", "Image URL (full size)", "File Name", "Alt Text on site"],
            img_rows, [10, 40, 14, 8, 12, 90, 45, 14], link_cols=(6,), freeze="C2")
IMG_LAST = len(img_rows) + 1

# ---------- Navigation
ws = wb.create_sheet("Navigation")
cat_by_url = {c["url"]: c for c in cats}


def link_info(url):
    full = BASE + url if url.startswith("/") else url
    if url in ("#", ""):
        return full, "Anchor (#) – goes nowhere", "", "", "Button does nothing; needs an enquiry form or page."
    if "/product-category/" in full:
        c = cat_by_url.get(full)
        st = status.get(full, ("", ""))
        if c:
            n = len(c["all_products"])
            note = "Empty category → “No products were found”." if n == 0 else ""
            return full, "Category", n, st[0] or "200", note
        note = "Non-canonical category URL (real path is /product-category/all-products/…)."
        if st[0] == "404":
            note = "BROKEN – page not found (404). No Laser category exists."
        return full, "Category (alternate URL)", "", st[0], note
    if "/product/" in full:
        return full, "Product page", 1, status.get(full, ("200", ""))[0], "Menu links straight to a product, not a category."
    if full.startswith(BASE):
        note = "Opens a separate page, not a product category." if "pneumatic-accessories" in full else ""
        return full, "Page", "", status.get(full, ("200", ""))[0], note
    if url.startswith("mailto:") or url.startswith("tel:"):
        return url, "Email / phone link", "", "", ""
    if re.search(r"facebook|instagram|linkedin|twitter|youtube", url):
        return url, "Social profile", "", "", "Placeholder – points to the network's home page, not a company profile."
    return url, "External", "", "not checked", "Website developer credit."


nav_rows = []
for m in d["header_menu"]:
    full, kind, n, st, note = link_info(m["url"])
    nav_rows.append(["Header menu", m["level"], ("      " * (m["level"] - 1)) + m["label"], full, kind, n, st, note])
for b in d["quote_btn"]:
    full, kind, n, st, note = link_info(b)
    nav_rows.append(["Header button", 1, "Request a Quote", full, kind, n, st, note])
seen = set()
for f in d["footer_links"]:
    key = (f["label"], f["url"])
    if key in seen:
        continue
    seen.add(key)
    full, kind, n, st, note = link_info(f["url"])
    nav_rows.append(["Footer", 1, f["label"], full, kind, n, st, note])
home_labels = ["Sheet Metal", "Machining", "Laser", "Pneumatics", "Welding", "All Products"]
for lbl, b in zip(home_labels, d["home_buttons"]):
    full, kind, n, st, note = link_info(b["url"])
    nav_rows.append(["Home page – category box", 1, f"{lbl} → View Products", full, kind, n, st, note])
for s_ in d["socials"]:
    full, kind, n, st, note = link_info(s_)
    nav_rows.append(["Header / footer social icon", 1, re.sub(r"https?://(www\.)?([^.]+).*", r"\2", s_).title(), full, kind, n, st, note])
write_table(ws, ["Location", "Menu Level", "Menu Label", "Link Target", "Link Type", "Products at Target", "HTTP Status", "Notes"],
            nav_rows, [24, 7, 48, 95, 24, 10, 10, 60], link_cols=(4,), freeze="D2")
for ri, row in enumerate(nav_rows, 2):
    if row[7]:
        ws.cell(row=ri, column=8).fill = FILL_WARN

# ---------- Page Content
ws = wb.create_sheet("Page Content")
PAGE_LABEL = {"home": ("Home", BASE + "/"), "about-us": ("About Us", BASE + "/about-us/"),
              "contact-us": ("Contact Us", BASE + "/contact-us/"),
              "pneumatic-accessories": ("Pneumatic Accessories", BASE + "/pneumatic-accessories/"),
              "privacy-policy": ("Privacy Policy (WordPress default text)", BASE + "/privacy-policy/")}
pc_rows = []
for slug, (label, url) in PAGE_LABEL.items():
    k = 0
    for el, text, link in d["content_pages"][slug]:
        if el == "Text" and re.match(r"^(START|END) .*SLIDER", text):
            continue
        k += 1
        if slug == "home" and k <= 12 and el == "Text":
            el = "Hero slider text"
        pc_rows.append([label, k, el, text, link])
k = 0
for line in d["footer_text"].split("\n"):
    k += 1
    pc_rows.append(["Footer (all pages)", k, "Text", line, ""])
write_table(ws, ["Page", "Order on Page", "Element", "Text Content", "Link / Image URL"], pc_rows, [26, 8, 16, 110, 70],
            link_cols=(5,), freeze="C2")

# ---------- Company Info
ws = wb.create_sheet("Company Info")


def find(slug, pattern):
    for el, text, link in d["content_pages"][slug]:
        if re.search(pattern, text):
            return text
    return ""


home_c = d["content_pages"]["home"]
why = [t for e, t, l in home_c if e == "List item"]
faq = []
for i, (e, t, l) in enumerate(home_c):
    if e == "H5":
        ans = home_c[i + 1][1] if i + 1 < len(home_c) else ""
        faq.append(f"Q: {t}\nA: {ans}")
counters = [t for e, t, l in home_c if e == "Counter"]
contact = d["content_pages"]["contact-us"]


def after(heading):
    out = []
    for i, (e, t, l) in enumerate(contact):
        if e == "H3" and t == heading:
            for e2, t2, l2 in contact[i + 1:]:
                if e2.startswith("H"):
                    break
                out.append(t2)
    return "\n".join(out)


about = d["content_pages"]["about-us"]


def about_after(heading):
    for i, (e, t, l) in enumerate(about):
        if e.startswith("H") and t == heading:
            nxt = [t2 for e2, t2, l2 in about[i + 1:i + 3] if e2 in ("Paragraph", "Text")]
            return nxt[0] if nxt else ""
    return ""


info = [
    ("Identity", "Company name", "Nirav Machines India", "Site title"),
    ("Identity", "Site tagline (browser title)", "Engineering Your Dream With Us", "Site settings / <title>"),
    ("Identity", "Brand promise used in copy", '“Engineering Your Dreams” (About & footer) / “Engineer Your Dreams” (About)', "About Us, Footer"),
    ("Identity", "Brands carried", "Nirav, NMI, Mahek", "Home – hero slider"),
    ("Identity", "Established", "Since 1998 (Home). About Us: business began ~30 years ago as M/s. Purvee Traders; Mr. Nirav Shah joined in 1998.", "Home, About Us"),
    ("People", "Founders", "Mr. Vinaykant Shah (Vinobhai) and Mrs. Purnima Shah", "About Us"),
    ("People", "Leadership", "Mr. Nirav Shah (Commerce graduate) – joined 1998", "About Us"),
    ("History", "Locations / showrooms", "Started with a small showroom in Bhyander; expanded to Malad and Vasai; new Vasai showroom opened by 2008", "About Us"),
    ("History", "Trade expos", "Imtex, Blech, MMT Expo", "About Us"),
    ("Contact", "Phone", after("Phone"), "Contact Us, Footer"),
    ("Contact", "Email", after("Email"), "Contact Us, Footer"),
    ("Contact", "Address", after("Address"), "Contact Us, Footer"),
    ("Contact", "Business hours", after("Timing"), "Contact Us"),
    ("Contact", "Contact form", 'Contact page has a "Get In Touch" form', "Contact Us"),
    ("Positioning", "Intro paragraph (About)", find("about-us", r"^Nirav Machines India is a trusted name"), "About Us"),
    ("Positioning", "Product range statement", find("home", r"^Nirav Machines India offers a comprehensive range"), "Home"),
    ("Positioning", "Vision", about_after("Vision"), "About Us"),
    ("Positioning", "Mission", about_after("Mission"), "About Us"),
    ("Positioning", "Quality", about_after("Quality"), "About Us"),
    ("Positioning", "Team", about_after("Team"), "About Us"),
    ("Positioning", "Conclusion", about_after("Conclusion"), "About Us"),
    ("Positioning", "Why choose us (8 points)", "\n".join("• " + w for w in why), "Home"),
    ("Positioning", "Footer blurb", next((l for l in d["footer_text"].split("\n") if "Engineering Your Dreams" in l), ""), "Footer"),
    ("Stats", "Home page counters", "\n".join(counters) + "\n(Verify – these may be theme defaults.)", "Home"),
    ("FAQ", "Home page FAQ (5 questions)", "\n\n".join(faq), "Home"),
    ("Assets", "Logo files", "\n".join((BASE + l) if l.startswith("/") else l for l in d["logos"]), "Header / Footer"),
    ("Assets", "Social media links", "\n".join(d["socials"]) + "\n(Placeholders – no real company profiles linked.)", "Header / Footer"),
    ("Website", "Copyright line", next((l for l in d["footer_text"].split("\n") if "rights reserved" in l), ""), "Footer"),
    ("Website", "Maintained by", "Mash Techsol (mashtechsol.com)", "Footer"),
    ("Website", "Platform", "WordPress + WooCommerce (catalogue only, no prices), Elementor page builder, “Industroz” theme, Revolution Slider, Instagram Feed plugin", "Page source"),
    ("Website", "Current address", BASE + "/ (temporary sub-domain)", ""),
]
write_table(ws, ["Group", "Field", "Value (as on site)", "Source Page"], [list(x) for x in info], [14, 30, 110, 22])
for ri in range(2, len(info) + 2):
    ws.row_dimensions[ri].height = None

# ---------- Site Inventory
ws = wb.create_sheet("Site Inventory")
PAGE_CLASS = {
    "home": ("Real content – current front page", "Keep content; redesign"),
    "about-us": ("Real content", "Keep content; redesign"),
    "contact-us": ("Real content", "Keep content; redesign"),
    "pneumatic-accessories": ("Real but thin (3 headings + photos)", "Turn into proper products/category"),
    "privacy-policy": ("WordPress default template text", "Rewrite for the business"),
    "shop": ("WooCommerce system page (empty)", "Not needed for an enquiry-only catalogue"),
    "cart": ("WooCommerce system page (empty)", "Not needed for an enquiry-only catalogue"),
    "checkout": ("WooCommerce system page (empty)", "Not needed for an enquiry-only catalogue"),
    "my-account": ("WooCommerce system page (empty)", "Not needed for an enquiry-only catalogue"),
    "sample-page": ("WordPress default sample page", "Delete"),
    "home-new": ("Unused alternate home page (theme demo slider)", "Delete"),
}
inv_rows = []
for p in sorted(d["pages"], key=lambda x: (x["slug"] not in PAGE_CLASS, x["title"].lower())):
    cls, rec = PAGE_CLASS.get(p["slug"], ("Theme demo page (Industroz placeholder content)", "Delete – do not migrate"))
    inv_rows.append(["Page", p["title"], p["url"], p["words"], p["date"][:10], cls, rec, p["text"][:300]])
for p in d["posts"]:
    inv_rows.append(["Blog post", p["title"], p["url"], p["words"], p["date"][:10], "Theme demo post (placeholder text)", "Delete – do not migrate", p["text"][:300]])
for c in d["cpt"]:
    inv_rows.append([c["type"], c["title"], c["url"], "", "", f"Theme demo {c['type'].lower()} (not Nirav content)", "Delete – do not migrate", ""])
for c in [x for x in cats]:
    pass
inv_rows.append(["Product pages", f"{len(products)} products", BASE + "/product/…", "", "", "Real content", "Migrate – see Products & Spec Tables sheets", ""])
inv_rows.append(["Category pages", f"{len(cats)} categories", BASE + "/product-category/all-products/…", "", "", "Real structure", "Migrate – see Categories sheet", ""])
write_table(ws, ["Content Type", "Title", "URL", "Words", "Published", "What it is", "Recommendation for Redesign", "Text Preview"],
            inv_rows, [14, 44, 70, 8, 11, 40, 36, 80], link_cols=(3,), freeze="C2")

# ---------- Issues & Fixes
ws = wb.create_sheet("Issues & Fixes")
td_products = [p for p in products if p["td_corruption"]]
td_total = sum(p["td_corruption_count"] for p in products)
td_words = collections.Counter()
for p in products:
    for k in p["td_corruption"]:
        td_words[k] += 1
empty_cats = [c for c in cats if not c["all_products"]]
empty_in_menu = [c for c in empty_cats if c["url"] in menu_urls]
title_diff = [p for p in products if p["desc_title"] and p["desc_title"].lower() != p["name"].lower()]
one_img = sum(1 for p in products if len(p["images"]) == 1)
bad_sku = sum(1 for p in products if len(p["sku"]) > 20)
shared_sku = max(sku_counts.values())
issues = [
    ("High", "Product content", 'Text corruption: the letters "th" appear as "td" throughout spec tables and descriptions.',
     f"{len(td_products)} products, {td_total} occurrences. Most common: " + ", ".join(f"{w}→{w.replace('td', 'th')}" for w, _ in td_words.most_common(10)),
     'Replace "td" with "th" during migration (only "Std" is a real word). Per-product list in Products → Data-Quality Notes.'),
    ("High", "Product content", 'Product title is placeholder text "rterty".', "/product/2-in-1-uncoiler-leveler/",
     'Rename to "2 in 1 Uncoiler Leveler".'),
    ("High", "Product content", "Spec table does not match the product title.",
     "KGS620AHR/AHD page shows KGS1640/KGS1632 table; MAG-2 page lists MAG-3 & MAG-4; Motorised Beading Machine shows slip-roll (ESR) table.",
     "Confirm correct specifications with the product team."),
    ("High", "Categories", "Product not in any category.", "Universal Lathe Machine", "Assign to Machining > Lathe Machines."),
    ("High", "Categories", 'Home page promotes a "Laser" category that does not exist; its button is a 404.',
     "Laser Cutting, Laser Marking and Laser Welding machines are filed under Welding.", "Create a Laser category (or remove the Home box)."),
    ("High", "Navigation", f"{len(empty_in_menu)} header-menu items open empty categories (“No products were found”).",
     ", ".join(c["name"] for c in empty_in_menu), "Hide empty categories from menus or fill them."),
    ("High", "Navigation", '"Request a Quote" header button links to "#" and does nothing.', "Header on every page",
     "Build a real quote/enquiry form (product-aware)."),
    ("High", "Site content", "Theme demo content is still published.",
     f"{len(d['posts'])} blog posts (lorem text), 10 services, 10 projects, {sum(1 for p in d['pages'] if p['slug'] not in PAGE_CLASS)} demo pages (Our Team, FAQ, Pricing Plan, Project Grid…)",
     "Do not migrate. See Site Inventory sheet."),
    ("Medium", "Categories", "Products filed in the wrong category while the matching category is empty.",
     "NCF Servo Roll Feeder & RFS High Speed Roller Feeder → Pneumatic feeder (Servo/Roll Feeder empty); Hydraulic Profile Bending → Roll Folding (Profile Bending empty); Automatic Pitch Control Tapping 19mm → Manual Tapping",
     "Re-file during migration."),
    ("Medium", "Categories", f"{len(empty_cats)} empty categories.", ", ".join(c["name"] for c in empty_cats), "Remove or populate."),
    ("Medium", "Categories", "Spelling/capitalisation errors in category names.",
     "Doulbe, Lenght, Straightner, Feder, Boster, Pully, Press brake, Imported All geared, Rotary grinding Machine, Pneumatic feeder",
     "Correct names and URL slugs (set up redirects)."),
    ("Medium", "Categories", "Over-deep / redundant hierarchy.",
     'CNC Lathe > CNC Lathe; Bandsaw > Imported > three categories with one product each; slug "decoiler-decoiler"; up to 5 levels deep',
     "Flatten to 3 levels max: Main > Sub-category > Type."),
    ("Medium", "Product content", "Spelling errors in product titles.", "Laser Making (Marking), GUilotine (Guillotine), Theess (Three), Motorside (Motorised)", "Correct titles and slugs."),
    ("Medium", "Product content", "Product title differs from the heading inside its description.",
     f"{len(title_diff)} products, e.g. " + "; ".join(f'"{p["name"]}" vs "{p["desc_title"]}"' for p in title_diff[:3]),
     "Pick one canonical name per product (see Products columns C & D)."),
    ("Medium", "Product content", "Duplicated text between products.",
     "Same description: Vinay Mechanical / Nirav Pillar Type / Nirav C Type Power Press. Same key features: 4 power presses, 2 KGS grinders, 2 GHS band saws.",
     "Write distinct copy per product."),
    ("Medium", "Product content", "Spec tables use inconsistent layouts.",
     "Models across the top on most; down the first column on ~25 (presses, shears, compressors); multi-row headers, merged cells, unit rows.",
     "Define a standard spec schema (model → parameter → value) per category for the new site."),
    ("Medium", "Product data", "SKUs are malformed and duplicated.",
     f"{bad_sku} SKUs longer than 20 characters (up to 102) from repeated 'duplicate product'; one SKU shared by {shared_sku} products.",
     "Assign clean product codes."),
    ("Medium", "SEO", "No meta descriptions on any page or product; all 83 category descriptions are empty.", "Site-wide", "Write SEO titles/descriptions; add category intro text."),
    ("Medium", "SEO / Accessibility", "All product images have empty alt text.", f"{IMG_LAST - 1} of {IMG_LAST - 1} images", "Add descriptive alt text."),
    ("Medium", "Navigation", "Social media icons are placeholders.", ", ".join(d["socials"]), "Link real company profiles or remove icons."),
    ("Medium", "Navigation", "Home category buttons use non-canonical URLs.", "/product-category/products/… instead of /product-category/all-products/…", "Use canonical links."),
    ("Medium", "Site content", "Home page image is hot-linked from the theme demo server.", "gridvalley.net/wp/industroz/…/s1.jpg", "Replace with own image."),
    ("Medium", "Site content", "Home counters may be theme defaults.", ", ".join(counters), "Confirm real figures."),
    ("Medium", "Site content", "Privacy Policy is the WordPress default text; Sample Page is still live.", "/privacy-policy/, /sample-page/", "Write a real privacy policy; delete sample page."),
    ("Medium", "Product content", '"Pneumatic Accessories" is a thin page instead of products.', "Filters, FRL Units, Pneumatic Gun (headings + photos only)", "Create proper product entries."),
    ("Medium", "Business model", "WooCommerce shop with no prices: every product is ₹0 and not purchasable; Cart/Checkout/My Account pages exist.",
     "All 124 products", "Rebuild as an enquiry-driven catalogue (no cart)."),
    ("Low", "Navigation", "Welding menu mixes direct product links with categories; Pneumatic Accessories opens a page, not a category.", "Header menu", "Use categories consistently."),
    ("Low", "Site content", "Typos on Home page.", '"Years Of Experiance Provide Our best Services With Planing."', 'Fix: "Experience", "Planning".'),
    ("Low", "Site content", "Inconsistent history claims.", '"Since 1998" vs "over three decades" vs "30 years ago"', "Agree one statement."),
    ("Low", "Site content", "Outdated copyright year.", "Footer: Copyright 2024", "Use current year."),
    ("Low", "Product content", "Empty bullet point in key features.", "Wire Butt Machine", "Remove."),
    ("Low", "Product content", "Most products have a single photo.", f"{one_img} of {len(products)} products have 1 image", "Add gallery images where available."),
    ("Info", "Technical", "Site runs on WordPress + WooCommerce + Elementor (Industroz theme) at a temporary sub-domain; the public REST API exposes all content.",
     BASE, "All data in this workbook was taken from the live site and its public API."),
]
write_table(ws, ["Priority", "Area", "Issue", "Where / Examples", "Recommendation for Redesign"],
            [list(x) for x in issues], [9, 18, 60, 80, 55], freeze="C2")
PRI_FILL = {"High": PatternFill("solid", fgColor="F8CBAD"), "Medium": PatternFill("solid", fgColor="FFE699"),
            "Low": PatternFill("solid", fgColor="E2EFDA"), "Info": PatternFill("solid", fgColor="DDEBF7")}
for ri, x in enumerate(issues, 2):
    ws.cell(row=ri, column=1).fill = PRI_FILL[x[0]]
ISS_LAST = len(issues) + 1

# ---------- Overview (formulas reference the sheets above)
ws = ws_over
ws["A1"] = "Nirav Machines India — Website Content Inventory"
ws["A1"].font = F_TITLE
ws["A2"] = f"Source: {BASE}/   ·   Captured {CAPTURED}   ·   Every product, category, page and menu link on the live site"
ws["A2"].font = F_MUTED
ws["A4"] = "Key figures"
ws["A4"].font = F_SUB
pc = P_COL
figs = [
    ("Products", f"=COUNTA(Products!{pc['Product ID']}2:{pc['Product ID']}{P_LAST})"),
    ("Model variants listed in spec tables", f"=SUM(Products!{pc['Models / Variants (count)']}2:{pc['Models / Variants (count)']}{P_LAST})"),
    ("Spec tables", f"=SUM(Products!{pc['Spec Tables (count)']}2:{pc['Spec Tables (count)']}{P_LAST})"),
    ("Product images", f"=COUNTA('Product Images'!A2:A{IMG_LAST})"),
    ("Categories (all levels)", f"=COUNTA(Categories!A2:A{C_LAST})"),
    ("Empty categories", f"=COUNTIF(Categories!J2:J{C_LAST},0)"),
    ("Products with data-quality notes", f'=COUNTIF(Products!{pc["Data-Quality Notes (for redesign)"]}2:{pc["Data-Quality Notes (for redesign)"]}{P_LAST},"?*")'),
    ("Issues logged for redesign", f"=COUNTA('Issues & Fixes'!A2:A{ISS_LAST})"),
    ("  of which High priority", f"=COUNTIF('Issues & Fixes'!A2:A{ISS_LAST},\"High\")"),
]
r = 5
for label, f in figs:
    ws.cell(row=r, column=1, value=label).font = F_BASE
    c = ws.cell(row=r, column=2, value=f)
    c.font = F_BOLD
    c.number_format = "#,##0"
    c.alignment = Alignment(horizontal="right")
    r += 1
r += 1
ws.cell(row=r, column=1, value="Products by main category").font = F_SUB
r += 1
for ci, h in enumerate(["Main Category", "Products", "Share"], 1):
    c = ws.cell(row=r, column=ci, value=h)
    c.font, c.fill, c.alignment = F_HDR, FILL_HDR, CENTER
r += 1
first = r
mc = pc["Main Category"]
for name in ["Sheet Metal", "Machining", "Welding", "Pneumatics", "General", "(no category)"]:
    ws.cell(row=r, column=1, value=name).font = F_BASE
    c = ws.cell(row=r, column=2, value=f'=COUNTIF(Products!{mc}2:{mc}{P_LAST},A{r})')
    c.font, c.number_format = F_BASE, "#,##0"
    c = ws.cell(row=r, column=3, value=f"=IF($B${first + 6}=0,0,B{r}/$B${first + 6})")
    c.font, c.number_format = F_BASE, "0.0%"
    r += 1
ws.cell(row=r, column=1, value="Total").font = F_BOLD
c = ws.cell(row=r, column=2, value=f"=SUM(B{first}:B{r - 1})")
c.font, c.number_format = F_BOLD, "#,##0"
c = ws.cell(row=r, column=3, value=f"=SUM(C{first}:C{r - 1})")
c.font, c.number_format = F_BOLD, "0.0%"
r += 2
ws.cell(row=r, column=1, value="Sheets in this workbook").font = F_SUB
r += 1
guide = [
    ("Products", "One row per product: name, category path, model numbers, key features, overview, applications, accessories, full description, images, SKU, URL, dates, and data-quality notes."),
    ("Spec Tables", "Every specification table copied exactly as shown on each product's Specifications tab (merged cells kept). Filter by Product ID or name."),
    ("Categories", "All categories as an indented tree with paths, URLs, product counts, products inside, menu presence and notes."),
    ("Product Images", "Every product photo URL (main + gallery), one row per image."),
    ("Navigation", "Header menu (all levels), Request-a-Quote button, footer links, Home page category buttons and social icons, with link checks."),
    ("Page Content", "Home, About Us, Contact Us, Pneumatic Accessories, Privacy Policy and footer text in page order, with images and buttons."),
    ("Company Info", "Company facts gathered from the site: brands, history, founders, contact details, vision/mission, FAQ, stats, logos."),
    ("Site Inventory", "Every page, blog post, service and project on the site, marked real vs theme-demo, with a keep/delete recommendation."),
    ("Issues & Fixes", "Problems found on the current site, prioritised, with recommendations for the redesign."),
]
for name, desc in guide:
    c = ws.cell(row=r, column=1, value=name)
    c.font = F_LINK
    c.hyperlink = f"#'{name}'!A1"
    c2 = ws.cell(row=r, column=2, value=desc)
    c2.font, c2.alignment = F_BASE, Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
    ws.row_dimensions[r].height = 28
    r += 1
r += 1
ws.cell(row=r, column=1, value="How this was captured").font = F_SUB
r += 1
for line in [
    "Products, categories and pages were read from the site's public WordPress/WooCommerce data feeds; every product, category and page URL was then opened to capture the Specifications tab, gallery and menus.",
    "Text is recorded exactly as published, including the site's own typos. Suggested corrections are only in the notes and Issues columns.",
    'Rows shaded orange carry a note worth checking before the content moves to the new site.',
]:
    c = ws.cell(row=r, column=1, value=line)
    c.font, c.alignment = F_BASE, Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6)
    ws.row_dimensions[r].height = 30
    r += 1
ws.column_dimensions["A"].width = 38
ws.column_dimensions["B"].width = 16
for col in "CDEF":
    ws.column_dimensions[col].width = 22
ws.sheet_view.showGridLines = False

for sh in wb.worksheets:
    sh.sheet_properties.outlinePr = None
wb.save(OUT)
print("saved", OUT, "| products", len(rows), "| spec rows", SPEC_LAST, "| categories", len(cat_rows), "| images", len(img_rows),
      "| nav", len(nav_rows), "| page content", len(pc_rows), "| inventory", len(inv_rows), "| issues", len(issues))
