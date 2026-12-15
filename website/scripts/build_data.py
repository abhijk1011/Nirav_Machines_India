"""Build the website catalogue from the content inventory.

Reads  content-inventory/site-data.json  (snapshot of the old site)
Writes website/src/data/catalog.json     (cleaned products + category tree)
       website/public/_redirects         (old URLs -> new URLs, for Netlify)

Run from the repository root:  python3 website/scripts/build_data.py [image_meta.json]
"""
import html
import json
import os
import re
import sys

from bs4 import BeautifulSoup, NavigableString, Tag

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "content-inventory", "site-data.json")
OUT = os.path.join(ROOT, "website", "src", "data", "catalog.json")
REDIRECTS = os.path.join(ROOT, "website", "public", "_redirects")
IMAGE_META = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "website", "src", "data", "image-meta.json")

data = json.load(open(SRC, encoding="utf-8"))

# ------------------------------------------------------------------ text clean-up
LEGIT_TD = {"std", "ltd"}


def fix_td(s):
    """The old site printed 'th' as 'td' (Widtd, tdread, tde...). Undo it."""
    def rep(m):
        w = m.group(0)
        if w.lower() in LEGIT_TD:
            return w
        return w.replace("td", "th").replace("Td", "Th")
    return re.sub(r"[A-Za-z]*td[A-Za-z]*", rep, s or "")


def clean(s):
    s = html.unescape(s or "").replace("\xa0", " ")
    s = re.sub(r"\s+", " ", s).strip()
    s = s.replace("：", ": ").replace("，", ", ").replace("。", ". ")
    return fix_td(s)


TITLE_FIX = {
    "rterty": "2 in 1 Uncoiler Leveler",
    "Laser Making Machine": "Laser Marking Machine",
    "Hydraulic CNC GUilotine Shearing Machine": "Hydraulic CNC Guillotine Shearing Machine",
    "Mechanical Theess Roller Rolling Machine": "Mechanical Three Roller Rolling Machine",
    "Motorside Slip Rolling Machine": "Motorised Slip Rolling Machine",
    "CNC lathe CK6130S,CK6136S,CK6140S": "CNC Lathe CK6130S / CK6136S / CK6140S",
}
SLUG_FIX = {
    "laser-making-machine": "laser-marking-machine",
    "hydraulic-cnc-guilotine-shearing-machine": "hydraulic-cnc-guillotine-shearing-machine",
    "mechanical-theess-roller-rolling-machine": "mechanical-three-roller-rolling-machine",
    "motorside-slip-rolling-machine": "motorised-slip-rolling-machine",
    "automatic-pitch-control-tapping-machine-19mm-copy": "pitch-control-tapping-machines-dm-series",
    "cnc-lathe-ck6130sck6136sck6140s": "cnc-lathe-ck6130s-ck6136s-ck6140s",
}

# ------------------------------------------------------------------ html -> structured sections


def is_heading_p(el):
    if el.name not in ("p", "div"):
        return False
    txt = clean(el.get_text(" "))
    if not txt or len(txt) > 140:
        return False
    bold = "".join(clean(b.get_text(" ")) for b in el.find_all(["strong", "b"]))
    return bold.replace(" ", "") == txt.replace(" ", "")


def li_items(li):
    """Text of a list item as one or more bullet strings.

    A short heading followed by a nested list becomes 'Heading: sub one; sub two'.
    A sentence-length heading, and anything after the nested list (often an unclosed
    <li> in the source), stays as separate bullets.
    """
    if not li.find(["ul", "ol"]):
        t = clean(li.get_text(" "))
        return [t] if t else []
    head, subs, after, seen = [], [], [], False
    for c in li.children:
        if isinstance(c, Tag) and c.name in ("ul", "ol"):
            seen = True
            for x in c.find_all("li", recursive=False):
                subs.extend(li_items(x))
        elif isinstance(c, Tag) and c.name == "li":
            after.extend(li_items(c))
        else:
            t = clean(str(c) if isinstance(c, NavigableString) else c.get_text(" "))
            if t:
                (after if seen else head).append(t)
    head = clean(" ".join(head)).rstrip(" :")
    subs = [x.rstrip(" .;") for x in subs if x]
    if head and subs and len(head) <= 60 and not head.endswith("."):
        return [f"{head}: {'; '.join(subs)}"] + after
    return [x for x in [head] + subs + after if x]


def blocks(fragment):
    soup = BeautifulSoup(fragment or "", "html.parser")
    out = []

    def walk(node):
        for ch in node.children:
            if isinstance(ch, NavigableString):
                t = clean(str(ch))
                if t:
                    out.append(("p", t))
                continue
            if not isinstance(ch, Tag) or ch.name in ("script", "style"):
                continue
            n = ch.name
            if n in ("h1", "h2", "h3", "h4", "h5", "h6"):
                t = clean(ch.get_text(" "))
                if t:
                    out.append(("h", t))
            elif n in ("ul", "ol"):
                items = [t for li in ch.find_all("li", recursive=False) for t in li_items(li)]
                items = [i for i in items if i]
                if items:
                    out.append(("ul", items))
            elif n == "table":
                rows = []
                for tr in ch.find_all("tr"):
                    cells = [clean(c.get_text(" ")) for c in tr.find_all(["td", "th"])]
                    if any(cells):
                        rows.append(cells)
                if rows:
                    out.append(("table", rows))
            elif n in ("p", "div", "section", "span", "strong", "b", "em"):
                if n in ("p", "div") and is_heading_p(ch) and not ch.find(["ul", "ol", "table"]):
                    out.append(("h", clean(ch.get_text(" "))))
                elif ch.find(["ul", "ol", "table", "p", "div", "h1", "h2", "h3", "h4", "h5"]):
                    walk(ch)
                else:
                    parts, cur = [], []
                    for sub in ch.descendants:
                        if isinstance(sub, Tag) and sub.name == "br":
                            parts.append(clean(" ".join(cur)))
                            cur = []
                        elif isinstance(sub, NavigableString):
                            cur.append(str(sub))
                    parts.append(clean(" ".join(cur)))
                    for p_ in parts:
                        if p_:
                            out.append(("p", p_))
            elif n == "br":
                continue
            else:
                t = clean(ch.get_text(" "))
                if t:
                    out.append(("p", t))

    walk(soup)
    return out


def to_sections(bl):
    """Group blocks into [{heading, items:[{type, ...}]}]; '• ' paragraphs become bullets."""
    secs = []
    cur = {"heading": "", "items": []}
    for kind, val in bl:
        if kind == "h":
            if cur["heading"] or cur["items"]:
                secs.append(cur)
            cur = {"heading": val.rstrip(" :").strip(), "items": []}
        elif kind == "p":
            t = val.strip()
            if re.match(r"^[•\-\*·]\s*", t):
                t = re.sub(r"^[•\-\*·]\s*", "", t)
                if cur["items"] and cur["items"][-1]["type"] == "ul":
                    cur["items"][-1]["items"].append(t)
                else:
                    cur["items"].append({"type": "ul", "items": [t]})
            else:
                cur["items"].append({"type": "p", "text": t})
        elif kind == "ul":
            cur["items"].append({"type": "ul", "items": val})
        elif kind == "table":
            cur["items"].append({"type": "table", "rows": val})
    if cur["heading"] or cur["items"]:
        secs.append(cur)
    return secs


def first_sentences(text, limit=190):
    text = re.sub(r"\s+", " ", text).strip()
    sents = re.split(r"(?<=[.!?])\s+(?=[A-Z])", text)
    out = ""
    for s in sents:
        if not out:
            out = s
        elif len(out) + 1 + len(s) <= limit:
            out += " " + s
        else:
            break
    if len(out) > limit + 40:
        out = out[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return out


# ------------------------------------------------------------------ category tree (max 3 levels)
# (slug, name, description, children)
TREE = [
    ("sheet-metal", "Sheet Metal", "Presses, press brakes, shears, coil handling lines and forming machines for every stage of sheet-metal fabrication — from light job-shop work to high-volume production.", [
        ("power-presses", "Power Presses", "Mechanical, pneumatic, hydraulic and high-speed presses for blanking, punching, forming and progressive-die work.", []),
        ("press-brakes", "Press Brakes", "Hydraulic, NC, CNC and servo-electric press brakes for accurate, repeatable bending of sheet and plate.", [
            ("imported-press-brakes", "Imported Press Brakes", "CNC, NC and servo-electric press brakes with modern controls and back-gauges."),
            ("indian-press-brakes", "Indian Press Brakes", "Strong Indian-made hydraulic press brakes in many tonnages and bending lengths."),
        ]),
        ("shearing-machines", "Shearing Machines", "Pedal, mechanical, hydraulic, swing-beam and CNC guillotine shears for clean, straight cuts in mild and stainless steel.", []),
        ("coil-handling-systems", "Coil Handling Systems", "Decoilers, straighteners, feeders and cut-to-length lines that keep coil-fed press lines running smoothly.", [
            ("decoiler-straighteners", "Decoiler & Straighteners", "Space-saving machines that uncoil and straighten strip in one unit, ready for the press."),
            ("decoilers", "Decoilers", "Motorised decoilers and recoilers that unwind or rewind coil smoothly."),
            ("straighteners", "Straighteners", "Straighteners that take the curve out of coiled strip before it goes into the press."),
            ("feeders", "Feeders", "Pneumatic, servo and roller feeders for accurate, high-speed strip feeding."),
            ("zigzag-feeders", "Zigzag Feeders", "Servo feeders that move the strip in a zigzag path, so less material is wasted in blanking."),
            ("cut-to-length-lines", "Cut-to-Length Lines", "Complete lines that uncoil, level and cut sheet to length."),
            ("heavy-duty-coil-handlers", "Heavy Duty Coil Handlers", "3-in-1 machines that decoil, straighten and feed heavier and wider coils."),
        ]),
        ("plate-bending", "Plate Bending Machines", "Three-roll and pyramid plate-bending rolls, hand-operated and hydraulic, for cylinders, cones and arcs.", []),
        ("roll-folding-machines", "Roll Folding & Rolling", "Slip-rolling and beading machines for forming, rolling and reinforcing sheet metal.", [
            ("rolling-machines", "Slip Rolling Machines", "Manual and motorised slip rolls for rolling sheet into cylinders and curves."),
            ("beading-machines", "Beading Machines", "Hand-type and motorised beading machines for swaging, beading and edge work."),
        ]),
        ("pipe-bending", "Pipe Bending Machines", "Manual and hydraulic pipe benders for tubes and pipes in fabrication and installation work.", []),
        ("profile-bending", "Profile & Section Bending", "Hydraulic and electric section-bending machines for pipes, angles, flats and profiles.", []),
        ("ironworkers", "Ironworkers", "Multi-station ironworkers that punch, shear, notch and cut sections on one machine.", []),
        ("hand-presses", "Fly Presses", "Single-body, double-body and steel-body fly presses for light punching and pressing.", []),
        ("combination-machines", "Combination Machines", "Folding machines, pan & box brakes, foot shears and 3-in-1 shear-brake-roll machines for small workshops.", []),
        ("busbar-machines", "Busbar Machines", "Portable and heavy-duty busbar processors that cut, punch and bend copper and aluminium bars.", []),
    ]),
    ("machining", "Machining", "Lathes, milling, drilling, tapping, grinding and sawing machines for tool rooms, maintenance shops and production lines.", [
        ("lathe-machines", "Lathe Machines", "All-geared, bench, conventional and CNC lathes for turning, facing and threading.", [
            ("precision-all-geared-lathes", "Precision All Geared Lathes", "Precision all-geared lathes with hardened bedways and wide speed ranges."),
            ("heavy-duty-all-geared-lathes", "Heavy Duty All Geared Lathes", "Large-swing, heavy-duty lathes for big and heavy workpieces."),
            ("bench-lathes", "Bench Lathes", "Compact metal bench lathes for tool rooms, training and light production."),
            ("cnc-lathes", "CNC Lathes", "CNC turning centres and mini CNC lathes for repeatable precision."),
            ("conventional-lathes", "Conventional Lathes", "Light and medium duty conventional lathes, including Shimoga lathes."),
        ]),
        ("milling-machines", "Milling Machines", "All-geared, knee-type, turret and universal milling machines for precise milling, drilling and boring.", [
            ("all-geared-milling-machines", "All Geared Milling Machines", "All-geared universal and vertical milling machines."),
            ("knee-milling-machines", "Knee Milling Machines", "Knee-type milling machines, vertical and universal, for tool-room and production work."),
            ("mechanical-milling-machines", "Mechanical Milling Machines", "Sturdy vertical milling machines with a mechanical drive."),
            ("turret-milling-machines", "Turret Milling Machines", "Turret milling machines with swivelling heads for flexible machining."),
        ]),
        ("radial-drilling-machines", "Radial Drilling Machines", "Cone-pulley, all-geared and hydraulic radial drills for large and heavy components.", [
            ("all-geared-radial-drills", "All Geared Radial Drills", "All-geared precision radial drilling machines."),
            ("cone-pulley-radial-drills", "Cone Pulley Radial Drills", "Fine-feed cone-pulley radial drilling machines."),
            ("imported-radial-drills", "Imported All Geared Radial Drills", "Imported all-geared radial drills, from compact models to large hydraulic machines with power feed."),
        ]),
        ("drilling-machines", "Drilling Machines", "Pillar, gear-head and drill-cum-milling machines for everyday drilling and tapping.", []),
        ("tapping-machines", "Tapping Machines", "Manual, pitch-control and servo-electric tapping machines for fast, accurate threads.", [
            ("manual-tapping-machines", "Manual Tapping Machines", "Manual tapping machines from 6 mm to 19 mm capacity."),
            ("pitch-control-tapping-machines", "Pitch Control Tapping Machines", "Automatic pitch-control tapping machines for consistent thread quality."),
            ("electric-tapping-machines", "Electric Tapping Machines", "Servo-electric arm tapping machines for quick tap changes and wide reach."),
        ]),
        ("bandsaw-machines", "Bandsaw Machines", "Swing-arm, double-column and CNC automatic band saws for cutting bars, tubes and sections.", [
            ("imported-bandsaws", "Imported Bandsaws", "Double-column, CNC automatic and swing-arm metal-cutting band saws."),
            ("indian-bandsaws", "Indian Bandsaws", "Indian-built horizontal metal-cutting band saws."),
        ]),
        ("surface-grinders", "Surface Grinders", "Manual and hydraulic surface grinders for fine finishes and tight tolerances.", [
            ("hydraulic-surface-grinders", "Hydraulic Surface Grinders", "Hydraulic surface grinders with automatic table and cross feed."),
            ("manual-surface-grinders", "Manual Surface Grinders", "Manual surface grinders for tool rooms and precision shops."),
        ]),
        ("centerless-grinders", "Centerless Grinders", "Centerless grinding machines for fast, high-volume grinding of round parts.", []),
        ("cylindrical-grinders", "Cylindrical Grinders", "Universal cylindrical grinding machines for precise outside and inside diameters.", []),
        ("hacksaw-machines", "Hacksaw Machines", "Hydraulic-control power hacksaws for economical bar cutting.", []),
        ("shaping-machines", "Shaping Machines", "Cone-pulley drive shaping machines for flat surfaces, slots and keyways.", []),
        ("slotting-machines", "Slotting Machines", "Slotting machines for internal keyways, splines and slots.", []),
    ]),
    ("laser", "Laser", "Fiber laser cutting, marking and welding machines for fast, precise and clean processing of metal parts.", []),
    ("welding", "Welding", "Spot, projection and butt welding machines for strong, consistent joints in wire, sheet and band-saw blades.", [
        ("spot-projection-welding", "Spot & Projection Welding", "Pedal-operated and pneumatic spot welders and projection welding machines.", []),
        ("butt-welding", "Butt Welding", "Wire butt welders and band-saw blade butt welding machines.", []),
    ]),
    ("pneumatics", "Pneumatics", "Screw, reciprocating and high-pressure booster air compressors, plus filters, FRL units and air tools.", [
        ("air-compressors", "Air Compressors", "Screw, reciprocating and booster compressors for workshop and plant air.", []),
        ("pneumatic-accessories", "Pneumatic Accessories", "Compressed-air filters, FRL units and air guns that complete your air system.", []),
    ]),
]

# old leaf path -> new path (main, sub, type)
PATH_MAP = {
    "Machining > Bandsaw > Imported > Double Column Bandsaw Machine": ("machining", "bandsaw-machines", "imported-bandsaws"),
    "Machining > Bandsaw > Imported > Horizontal Bandsaw Doulbe Column Fully Automatic": ("machining", "bandsaw-machines", "imported-bandsaws"),
    "Machining > Bandsaw > Imported > Horizontal Swing Arm Metal Cutting Bandsaw": ("machining", "bandsaw-machines", "imported-bandsaws"),
    "Machining > Bandsaw > Indian": ("machining", "bandsaw-machines", "indian-bandsaws"),
    "Machining > Centerless Grinder": ("machining", "centerless-grinders"),
    "Machining > Cylindrical Grinding Machines": ("machining", "cylindrical-grinders"),
    "Machining > Drilling Machines": ("machining", "drilling-machines"),
    "Machining > Hacksaw Machine": ("machining", "hacksaw-machines"),
    "Machining > Lathe Machines > All Geared > Heavy Duty All Geared": ("machining", "lathe-machines", "heavy-duty-all-geared-lathes"),
    "Machining > Lathe Machines > All Geared > Precision All Geared Lathe": ("machining", "lathe-machines", "precision-all-geared-lathes"),
    "Machining > Lathe Machines > Bench Lathe": ("machining", "lathe-machines", "bench-lathes"),
    "Machining > Lathe Machines > CNC Lathe > CNC Lathe": ("machining", "lathe-machines", "cnc-lathes"),
    "Machining > Lathe Machines > Conventional > Light Duty": ("machining", "lathe-machines", "conventional-lathes"),
    "Machining > Lathe Machines > Conventional > Medium Duty": ("machining", "lathe-machines", "conventional-lathes"),
    "Machining > Lathe Machines > Conventional > Shimoga Lathe": ("machining", "lathe-machines", "conventional-lathes"),
    "Machining > Milling Machines > All Geared Milling Machine": ("machining", "milling-machines", "all-geared-milling-machines"),
    "Machining > Milling Machines > Knee Milling Machine": ("machining", "milling-machines", "knee-milling-machines"),
    "Machining > Milling Machines > Mechanical Milling Machine": ("machining", "milling-machines", "mechanical-milling-machines"),
    "Machining > Milling Machines > Turret Milling": ("machining", "milling-machines", "turret-milling-machines"),
    "Machining > Radial Drilling Machines > All Geared": ("machining", "radial-drilling-machines", "all-geared-radial-drills"),
    "Machining > Radial Drilling Machines > Cone Pully": ("machining", "radial-drilling-machines", "cone-pulley-radial-drills"),
    "Machining > Radial Drilling Machines > Imported All geared": ("machining", "radial-drilling-machines", "imported-radial-drills"),
    "Machining > Shaping Machines": ("machining", "shaping-machines"),
    "Machining > Slotting Machine": ("machining", "slotting-machines"),
    "Machining > Surface Grinder > Hydraulic Surface Grinder": ("machining", "surface-grinders", "hydraulic-surface-grinders"),
    "Machining > Surface Grinder > Manual Surface Grinder": ("machining", "surface-grinders", "manual-surface-grinders"),
    "Machining > Tapping Machines > Electric Tapping Machine": ("machining", "tapping-machines", "electric-tapping-machines"),
    "Machining > Tapping Machines > Manual Tapping Machine": ("machining", "tapping-machines", "manual-tapping-machines"),
    "Machining > Tapping Machines > Pitch Control Tapping Machine": ("machining", "tapping-machines", "pitch-control-tapping-machines"),
    "Pneumatics > Boster Air Compressor": ("pneumatics", "air-compressors"),
    "Pneumatics > Reciprocating Air Compressor": ("pneumatics", "air-compressors"),
    "Pneumatics > Screw Air Compressor": ("pneumatics", "air-compressors"),
    "Sheet Metal > Busbar": ("sheet-metal", "busbar-machines"),
    "Sheet Metal > Coil Handling System": ("sheet-metal", "coil-handling-systems", "decoiler-straighteners"),
    "Sheet Metal > Coil Handling System > Cut To Lenght": ("sheet-metal", "coil-handling-systems", "cut-to-length-lines"),
    "Sheet Metal > Coil Handling System > Decoiler": ("sheet-metal", "coil-handling-systems", "decoilers"),
    "Sheet Metal > Coil Handling System > Decoiler and Straightner": ("sheet-metal", "coil-handling-systems", "decoiler-straighteners"),
    "Sheet Metal > Coil Handling System > Feeder > Pneumatic feeder": ("sheet-metal", "coil-handling-systems", "feeders"),
    "Sheet Metal > Coil Handling System > Heavy Duty Coil Handler": ("sheet-metal", "coil-handling-systems", "heavy-duty-coil-handlers"),
    "Sheet Metal > Coil Handling System > Straightner": ("sheet-metal", "coil-handling-systems", "straighteners"),
    "Sheet Metal > Coil Handling System > Zigzag Feder decoiler and Straightner": ("sheet-metal", "coil-handling-systems", "zigzag-feeders"),
    "Sheet Metal > Combination": ("sheet-metal", "combination-machines"),
    "Sheet Metal > Hand Press": ("sheet-metal", "hand-presses"),
    "Sheet Metal > Iron Worker": ("sheet-metal", "ironworkers"),
    "Sheet Metal > Pipe Bending": ("sheet-metal", "pipe-bending"),
    "Sheet Metal > Plate Bending": ("sheet-metal", "plate-bending"),
    "Sheet Metal > Power Press": ("sheet-metal", "power-presses"),
    "Sheet Metal > Press brake > Imported Press Brake": ("sheet-metal", "press-brakes", "imported-press-brakes"),
    "Sheet Metal > Press brake > Indian Press Brake": ("sheet-metal", "press-brakes", "indian-press-brakes"),
    "Sheet Metal > Roll Folding Machine": ("sheet-metal", "roll-folding-machines"),
    "Sheet Metal > Roll Folding Machine > Beading Machine": ("sheet-metal", "roll-folding-machines", "beading-machines"),
    "Sheet Metal > Roll Folding Machine > Rolling Machine": ("sheet-metal", "roll-folding-machines", "rolling-machines"),
    "Sheet Metal > Shearing": ("sheet-metal", "shearing-machines"),
    "Welding": ("welding",),
    "Welding > Spot Welding Machine": ("welding", "spot-projection-welding"),
}
# per-product re-filing (old slug -> new path)
PRODUCT_PATH = {
    "universal-lathe-machine": ("machining", "lathe-machines", "precision-all-geared-lathes"),
    "laser-cutting-machine": ("laser",),
    "laser-making-machine": ("laser",),
    "laser-welding-machine": ("laser",),
    "wire-butt-machine": ("welding", "butt-welding"),
    "bandsaw-butt-welding-machine": ("welding", "butt-welding"),
    "projection-welding-machine": ("welding", "spot-projection-welding"),
    "hydraulic-pipe-bending-machine": ("sheet-metal", "pipe-bending"),
    "hydraulic-profile-bending-machine": ("sheet-metal", "profile-bending"),
    "electric-section-pipe-roll-bending-machine": ("sheet-metal", "profile-bending"),
    "hydraulic-section-pipe-roll-bending-machine": ("sheet-metal", "profile-bending"),
    "automatic-pitch-control-tapping-machine-19mm": ("machining", "tapping-machines", "pitch-control-tapping-machines"),
}

# hand-written one/two-line summaries where the scraped intro reads poorly
SUMMARY_FIX = {
    "cnc-lathe-ck6130sck6136sck6140s": "Slant-free flat-bed CNC lathes with servo-driven ball-screw feeds and a choice of 4/6-station tool posts or gang tooling.",
    "cnc-servo-electric-press-brake": "Servo-electric CNC press brake with heavy-duty ball-screw drives — fast, quiet and energy-efficient bending with low maintenance.",
    "high-speed-press": "C-type high-speed precision punch press for mass production of electronic, motor-lamination and small metal parts.",
    "pitch-control-tapping-machines-dm-series": "DM Series pitch-control tapping machines covering M4–M10 tapping with precise spindle control for consistent threads.",
    "automatic-pitch-control-tapping-machine-19mm-copy": "DM Series pitch-control tapping machines covering M4–M10 tapping with precise spindle control for consistent threads.",
    "high-precision-lathe-machine-cdc-series": "High-precision lathes with an oversized 80 mm spindle bore, hardened and ground gears and overload-protected feeds.",
    "reciprocating-air-compressor": "Reliable reciprocating air compressors for workshops and plants, in single- and multi-stage models.",
    "booster-air-compressor-high-pressure-models": "Multi-stage high-pressure booster and duplex compressors for applications that need pressure well above plant air.",
}

# images that are not product photos (a screenshot of the old media library)
EXCLUDE_IMAGES = {"2025_04_hand-type-beading-machine"}

# accessories that existed only as a page on the old site
ACCESSORIES = [
    {"slug": "compressed-air-filters", "name": "Compressed Air Filters",
     "summary": "Line filters and replacement elements that remove dust, water and oil from compressed air before it reaches your tools.",
     "images": ["2025_12_pneumatic-accessories-filters-1", "2025_12_pneumatic-accessories-filters-2"],
     "features": ["Removes dust, water and oil mist", "Protects valves, cylinders and air tools", "Replacement elements available", "Multiple sizes and flow ratings"]},
    {"slug": "frl-units", "name": "FRL Units (Filter-Regulator-Lubricator)",
     "summary": "Filter, regulator and lubricator assemblies that deliver clean, steady, lubricated air at the point of use.",
     "images": ["2025_12_pneumatic-accessories-frl-units-1", "2025_12_pneumatic-accessories-frl-units-2"],
     "features": ["Filter, regulator and lubricator in one unit", "Pressure gauge for easy setting", "Transparent bowls for quick inspection", "For machine and tool air supplies"]},
    {"slug": "pneumatic-air-guns", "name": "Pneumatic Air Guns & Hoses",
     "summary": "Spray guns, blow guns and coiled air hoses with quick couplings for everyday workshop air tasks.",
     "images": ["2025_12_pneumatic-accessories-of-gun-1", "2025_12_pneumatic-accessories-of-gun-2"],
     "features": ["Spray and blow guns", "Coiled PU air hoses", "Quick-release couplings", "Lightweight, easy handling"]},
]

# ------------------------------------------------------------------ build categories
cats = []
by_slug = {}


def add(slug, name, desc, parent, level, path):
    c = {"slug": slug, "name": name, "description": desc, "parent": parent, "level": level,
         "path": path, "url": "/products/" + "/".join(path) + "/", "children": [], "products": []}
    cats.append(c)
    by_slug[slug] = c
    if parent:
        by_slug[parent]["children"].append(slug)
    return c


for main in TREE:
    mslug, mname, mdesc, subs = main
    add(mslug, mname, mdesc, None, 1, [mslug])
    for sub in subs:
        sslug, sname, sdesc, types = sub
        add(sslug, sname, sdesc, mslug, 2, [mslug, sslug])
        for t in types:
            tslug, tname, tdesc = t
            add(tslug, tname, tdesc, sslug, 3, [mslug, sslug, tslug])

# ------------------------------------------------------------------ build products
img_meta = json.load(open(IMAGE_META)) if os.path.exists(IMAGE_META) else {}

products = []
for p in data["products"]:
    old_slug = p["slug"]
    slug = SLUG_FIX.get(old_slug, old_slug)
    name = TITLE_FIX.get(p["name"], fix_td(p["name"]))
    oldpath = p["category_paths"][0] if p["category_paths"] else None
    newpath = PRODUCT_PATH.get(old_slug) or PATH_MAP.get(oldpath)
    if not newpath:
        raise SystemExit(f"no category for {old_slug} ({oldpath})")
    desc_secs = to_sections(blocks(p["desc_html"]))
    feat_secs = to_sections(blocks(p["short_html"]))
    # heading inside description (often a longer product title)
    heading = ""
    if desc_secs and desc_secs[0]["heading"] and len(desc_secs[0]["heading"]) < 120 and not re.search(r"feature|application|accessor", desc_secs[0]["heading"], re.I):
        heading = desc_secs[0]["heading"]
        desc_secs[0]["heading"] = ""
    # pull applications / accessories out of the description
    apps, std_acc, opt_acc, body = [], [], [], []
    for s in desc_secs + feat_secs:
        h = s["heading"].lower()
        bucket = None
        if "application" in h:
            bucket = apps
        elif "standard accessor" in h or h in ("accessories",):
            bucket = std_acc
        elif "optional accessor" in h or "extra cost" in h or "extra accessor" in h:
            bucket = opt_acc
        if bucket is not None:
            for it in s["items"]:
                if it["type"] == "ul":
                    bucket.extend(it["items"])
                elif it["type"] == "p":
                    bucket.append(it["text"])
            s["_used"] = True
    description = [s for s in desc_secs if not s.get("_used") and (s["heading"] or s["items"])]
    key_features = [s for s in feat_secs if not s.get("_used") and (s["heading"] or s["items"])]
    # summary
    summary = SUMMARY_FIX.get(old_slug) or SUMMARY_FIX.get(slug, "")
    if not summary:
        for s in description + key_features:
            for it in s["items"]:
                if it["type"] == "p" and len(it["text"]) > 60:
                    summary = first_sentences(it["text"])
                    break
            if summary:
                break
    if not summary:
        bullets = [b for s in key_features + description for it in s["items"] if it["type"] == "ul" for b in it["items"]]
        summary = "; ".join(bullets[:2])
    # feature bullets for quick view (top 6)
    feature_bullets = [b for s in key_features for it in s["items"] if it["type"] == "ul" for b in it["items"]]
    if not feature_bullets:
        feature_bullets = [b for s in description for it in s["items"] if it["type"] == "ul" for b in it["items"]]
    # spec tables
    spec_tables = []
    for t in p["spec_tables"]:
        rows = []
        for r in t:
            rows.append({"head": r["head"], "cells": [{"t": clean(c["text"]), "s": c["span"], "th": c["th"]} for c in r["cells"]]})
        spec_tables.append(rows)
    models = [clean(m) for m in p["models"]]
    images = []
    for im in p["images"]:
        key = os.path.splitext(im["src"].split("/uploads/")[1].replace("/", "_"))[0]
        if key not in images and key not in EXCLUDE_IMAGES:
            images.append(key)
    # drawings to the back of the gallery
    images.sort(key=lambda k: 1 if img_meta.get(k, {}).get("kind") == "drawing" else 0)
    products.append({
        "id": p["id"], "slug": slug, "oldSlug": old_slug, "name": name, "heading": heading,
        "path": list(newpath), "summary": summary, "features": feature_bullets[:8],
        "keyFeatures": key_features, "description": description,
        "applications": apps, "accessoriesStandard": std_acc, "accessoriesOptional": opt_acc,
        "models": models, "specTables": spec_tables, "specNotes": clean(p["spec_notes"]),
        "images": images, "updated": p["date_modified"][:10],
    })

for a in ACCESSORIES:
    products.append({
        "id": 900000 + len(products), "slug": a["slug"], "oldSlug": "", "name": a["name"], "heading": "",
        "path": ["pneumatics", "pneumatic-accessories"], "summary": a["summary"], "features": a["features"],
        "keyFeatures": [{"heading": "Highlights", "items": [{"type": "ul", "items": a["features"]}]}],
        "description": [{"heading": "", "items": [{"type": "p", "text": a["summary"]}, {"type": "p", "text": "Available in several sizes and ratings — tell us your air flow, pressure and connection size and we will recommend the right part."}]}],
        "applications": [], "accessoriesStandard": [], "accessoriesOptional": [], "models": [], "specTables": [], "specNotes": "",
        "images": a["images"], "updated": "2025-12-01", "accessory": True,
    })

# Plain-English copy (product-copy.md) and spec-table corrections (spec_fixes.py).
# Runs before sorting, categories and redirects, because it can rename a machine or move it.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import copyedit  # noqa: E402
copyedit.apply(products)

products.sort(key=lambda x: x["name"].lower())
for pr in products:
    for slug in pr["path"]:
        by_slug[slug]["products"].append(pr["slug"])

# drop categories with no products (none expected, but keep the data honest)
empty = [c["slug"] for c in cats if not c["products"]]
if empty:
    print("WARNING empty categories:", empty)

# ------------------------------------------------------------------ redirects (old site URLs -> new)
old_cat_url = {}
lines = ["# Old WordPress URLs -> new site", "/shop/*  /products/  301", "/product-category/*  /products/  301",
         "/about-us/  /about/  301", "/contact-us/  /contact/  301", "/pneumatic-accessories/  /products/pneumatics/pneumatic-accessories/  301",
         "/privacy-policy/  /privacy/  301"]
for p in products:
    if p["oldSlug"] and p["oldSlug"] != p["slug"]:
        lines.insert(1, f"/product/{p['oldSlug']}/  /product/{p['slug']}/  301")
cat_redirects = {
    "sheet-metal": "/products/sheet-metal/", "machining": "/products/machining/", "welding": "/products/welding/",
    "pneumatics": "/products/pneumatics/", "general": "/products/",
}
for old, new in cat_redirects.items():
    lines.insert(1, f"/product-category/all-products/{old}/*  {new}  301")
os.makedirs(os.path.dirname(REDIRECTS), exist_ok=True)
open(REDIRECTS, "w").write("\n".join(lines) + "\n")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({"categories": cats, "products": products}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("categories", len(cats), "products", len(products))
for c in cats:
    print("  " * (c["level"] - 1) + f"- {c['name']} ({len(c['products'])})")
