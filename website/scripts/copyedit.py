"""Edited product copy and spec-table clean-up, applied on top of the crawl.

The crawl of the old WordPress site (content-inventory/site-data.json) keeps the
supplier text exactly as it was: typos, Title Case, copied sales claims, broken
tables. Instead of hand-editing the generated catalog.json, every correction
lives here and in two data files, so a rebuild always gives the same result:

  product-copy.md   plain-English text for every machine (name, summary,
                    overview, key features, accessories, applications, models)
  spec_fixes.py     per-machine corrections to the specification tables

build_data.py calls apply(products) after it has built the product list.

product-copy.md format (one block per machine, keyed by the catalogue slug)::

    # cnc-press-brake
    name: CNC Press Brake
    slug: new-slug              (optional; old URL gets a 301 redirect)
    path: sheet-metal/press-brakes/imported-press-brakes   (optional)
    summary: One or two short sentences (max 155 characters).
    models: A | B | C           (optional; "-" removes the list)
    notes: Shown under the spec table (optional; "-" removes it)

    ## Overview
    Plain paragraphs. A blank line starts a new paragraph.

    ## Key features
    - Lead: One short sentence.

    ## Standard accessories / ## Optional accessories / ## Applications
    - one item per line

    ## Any other heading
    Paragraphs and "- " bullets, shown in the Overview tab.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
COPY_FILE = os.path.join(HERE, "product-copy.md")

SPECIAL = {
    "overview": "intro",
    "key features": "features",
    "applications": "applications",
    "standard accessories": "accessoriesStandard",
    "optional accessories": "accessoriesOptional",
}
FIELDS = ("name", "slug", "path", "summary", "models", "notes")


# ------------------------------------------------------------------ copy file
def _items(lines):
    """Turn raw lines into [{"type": "p"|"ul", ...}] blocks."""
    out, para, bullets = [], [], None

    def flush_para():
        if para:
            out.append({"type": "p", "text": " ".join(para)})
            para.clear()

    def flush_list():
        nonlocal bullets
        if bullets:
            out.append({"type": "ul", "items": bullets})
        bullets = None

    for raw in lines:
        line = raw.rstrip()
        if not line.strip():
            flush_para()
            flush_list()
            continue
        if line.startswith("- "):
            flush_para()
            if bullets is None:
                bullets = []
            bullets.append(line[2:].strip())
        elif line.startswith("  ") and bullets:
            bullets[-1] += " " + line.strip()
        else:
            flush_list()
            para.append(line.strip())
    flush_para()
    flush_list()
    return out


def parse(path=COPY_FILE):
    entries, cur, sec = {}, None, None
    for raw in open(path, encoding="utf-8"):
        line = raw.rstrip("\n")
        if line.startswith("# "):
            key = line[2:].strip()
            if key in entries:
                raise SystemExit(f"product-copy.md: {key} appears twice")
            cur = entries[key] = {"_sections": []}
            sec = None
            continue
        if cur is None:
            continue
        if line.startswith("## "):
            sec = {"heading": line[3:].strip(), "lines": []}
            cur["_sections"].append(sec)
            continue
        if sec is None:
            m = re.match(r"^([a-z]+):\s*(.*)$", line)
            if m and m.group(1) in FIELDS:
                cur[m.group(1)] = m.group(2).strip()
            elif line.strip():
                raise SystemExit(f"product-copy.md: unexpected line in {list(entries)[-1]}: {line}")
            continue
        sec["lines"].append(line)
    return entries


def apply_copy(p, e, warn):
    if "name" in e:
        p["name"] = e["name"]
    if "slug" in e:
        p["slug"] = e["slug"]
    if "path" in e:
        p["path"] = e["path"].split("/")
    if "summary" in e:
        p["summary"] = e["summary"]
        if len(p["summary"]) > 155:
            warn(f"{p['slug']}: summary is {len(p['summary'])} characters (max 155)")
    if "models" in e:
        p["models"] = [] if e["models"] == "-" else [m.strip() for m in e["models"].split("|")]
    if "notes" in e:
        p["specNotes"] = "" if e["notes"] == "-" else e["notes"]

    intro, features, extra = [], [], []
    given = set()
    for s in e["_sections"]:
        kind = SPECIAL.get(s["heading"].lower())
        items = _items(s["lines"])
        if kind == "intro":
            intro = items
        elif kind == "features":
            features = [b for it in items if it["type"] == "ul" for b in it["items"]]
        elif kind:
            given.add(kind)
            p[kind] = [b for it in items if it["type"] == "ul" for b in it["items"]]
        else:
            extra.append({"heading": s["heading"], "items": items})
    for kind in ("applications", "accessoriesStandard", "accessoriesOptional"):
        if kind not in given and p[kind]:
            warn(f"{p['slug']}: old {kind} kept unedited")

    desc = []
    if intro:
        desc.append({"heading": "", "items": intro})
    if features:
        desc.append({"heading": "Key features", "items": [{"type": "ul", "items": features}]})
    desc.extend(extra)
    p["heading"] = ""
    p["features"] = features
    p["keyFeatures"] = []
    p["description"] = desc


# ------------------------------------------------------------------ spec tables
# Whole-word spelling fixes found in the supplier tables (case is kept).
SPEC_WORDS = {
    "aprox": "approx", "backgague": "backgauge", "capicity": "capacity", "carriacge": "carriage",
    "cloumn": "column", "compoud": "compound", "coulant": "coolant", "cullection": "collection",
    "dimentions": "dimensions", "dirve": "drive", "horr": "horizontal", "jistance": "distance",
    "leanth": "length", "lenght": "length", "loger": "longer", "mannual": "manual",
    "mechincal": "mechanical", "mendrel": "mandrel", "motore": "motor", "moudle": "module",
    "perfomance": "performance", "pully": "pulley", "realease": "release", "reliablity": "reliability",
    "scheneider": "Schneider", "slive": "sleeve", "storke": "stroke", "stork": "stroke",
    "sult": "slot", "tabe": "table", "tapper": "taper", "traverl": "travel", "traveras": "travel",
    "weigth": "weight", "chines": "Chinese", "liters": "litres", "liter": "litre",
    "center": "centre", "centers": "centres", "centre's": "centres", "leveling": "levelling",
    "floorto": "floor to", "dutylathe": "duty lathe", "metalband": "metal band",
    "bi-metalband": "bi-metal band", "quillmovel": "quill movement", "movel": "movement",
}
# Words kept as written when labels are put into sentence case.
KEEP_WORDS = {
    "No.", "Morse", "Whitworth", "Siemens", "Fanuc", "GSK", "Yaskawa", "Mitsubishi", "Schneider",
    "Weinview", "Taiwan", "N·m", "(N·m)", "Japan", "China", "India", "English", "Chinese", "Celsius", "Fahrenheit",
    "Brinell", "Rockwell", "Allen", "Vickers", "Rexroth", "Yuken", "Bosch", "ABB", "Fuji", "Delta",
}
UNITS = [
    (r"(?i)(?<![A-Za-z])kgs?\b\.?", "kg"), (r"(?i)(?<![A-Za-z])kgf\b", "kgf"), (r"(?i)(?<![A-Za-z])kw\b", "kW"),
    (r"(?i)(?<![A-Za-z])kva\b", "kVA"), (r"(?i)(?<![A-Za-z])kn\b", "kN"), (r"(?i)(?<![A-Za-z])mpa\b", "MPa"),
    (r"(?i)(?<![A-Za-z])hz\b", "Hz"), (r"(?<![A-Za-z])hp\b", "HP"),
    (r"\bH\.P\b\.?|\bh\.p\b\.?|\bH\.p\b\.?", "HP"), (r"\bR\.P\.M\b\.?|\br\.p\.m\b\.?|\bRPM\b|\bRpm\b", "rpm"),
    (r"\bT\.P\.I\b\.?", "TPI"), (r"\bM\.M\b\.?", "mm"), (r"(?<![A-Za-z])MM\b", "mm"),
]
NUM_UNIT = re.compile(r"(?<=\d)(TPI|DP|mm²|mm/rev|mm/min|mm/s|mm|cm|kgf|kg|kW|kVA|kN|HP|rpm|Hz|MPa|m/min|°C|V|W)(?=$|[\s,;/)(×–-])")


def _case_part(x):
    letters = re.sub(r"[^A-Za-z]", "", x)
    if (not letters or re.search(r"\d", x) or x in KEEP_WORDS or re.sub(r"[^\w.]", "", x) in KEEP_WORDS
            or letters.isupper() or re.search(r"[A-Za-z][^A-Z]*[A-Z]", letters[1:] and letters)):
        return x  # acronym (CNC, X/Y/Z), model code, name, or mixed case such as LxWxH
    return x.lower()


def sentence_case(text):
    """Title Case Label -> Sentence case label (acronyms, model codes and names kept)."""
    out = []
    for w in text.split(" "):
        if w in KEEP_WORDS:
            out.append(w)
            continue
        out.append("".join(_case_part(x) if i % 2 == 0 else x for i, x in enumerate(re.split(r"([-/])", w))))
    s = " ".join(out)
    m = re.match(r"^[^A-Za-z0-9]*([a-z])", s)
    if m:
        s = s[: m.start(1)] + s[m.start(1)].upper() + s[m.start(1) + 1:]
    return s


def _shouting(text):
    letters = re.sub(r"[^A-Za-z]", "", text)
    return len(letters) > 3 and letters.isupper() and text.strip() not in ACRONYMS


ACRONYMS = {"CNC", "NC", "PLC", "HMI", "HP", "TPI", "DRO", "AC", "DC", "ID", "OD", "PSIG", "CFM", "FAD",
            "MS", "CI", "SS", "MT", "ISO", "IS", "PCD", "BSW", "BSP", "VFD", "LED", "kVA", "kW", "MPa"}


def _decap(text):
    """SHOUTING LABEL -> Shouting label, keeping known acronyms."""
    out = []
    for w in text.split(" "):
        core = re.sub(r"[^A-Za-z]", "", w)
        if core.upper() in ACRONYMS or re.search(r"\d", w):
            out.append(w)
        else:
            out.append(w.lower())
    s = " ".join(out)
    m = re.match(r"^[^A-Za-z0-9]*([a-z])", s)
    return s[: m.start(1)] + s[m.start(1)].upper() + s[m.start(1) + 1:] if m else s


def fix_words(text):
    def rep(m):
        w = m.group(0)
        new = SPEC_WORDS.get(w.lower())
        if new is None:
            return w
        if w.isupper() and len(w) > 1:
            return new.upper()
        if w[0].isupper():
            return new[0].upper() + new[1:]
        return new
    return re.sub(r"[A-Za-z][A-Za-z'-]*", rep, text)


def tidy_value(t, dims=True, units=True):
    t = fix_words(t)
    t = re.sub(r"(\d)\s*~\s*(\d)", r"\1–\2", t)
    t = re.sub(r"(\d)\s*[”\"]", r"\1″", t)
    t = re.sub(r"(\d)\s*[’']", r"\1′", t)
    t = re.sub(r"\b(\d{1,2})\.(\d{1,2})/(\d{1,2})(?=\s*″)", r"\1-\2/\3", t)
    t = re.sub(r"(?<=[-( ])(\d{1,2})\s+/\s+(2|4|8|16|32|64)(?=″)", r"\1/\2", t)  # 6-5 / 16″ -> 6-5/16″
    t = re.sub(r"(?<=″)\s?-\s?(?=\d)", "–", t)  # 12″-14″ -> 12″–14″
    t = re.sub(r"(?<=\d) [–-] (?=\d)", "–", t)  # 0 – 135° -> 0–135°
    t = re.sub(r"(?<=\d )(?:Ton|TON|Tons|tons)\b", "ton", t)
    if dims:
        # 0.35-2.5 -> 0.35–2.5 (ranges); 1-1/2″ fractions and codes such as W11-4 are kept
        t = re.sub(r"(?<![A-Za-z\d.])(\d+(?:\.\d+)?) ?- ?(\d+(?:\.\d+)?)(?![\d/.]| ?/ ?\d)", r"\1–\2", t)
        t = re.sub(r"(?<=[\d″)])\s*[xX*×]\s*(?=[\d(ØΦ])", " × ", t)
        t = re.sub(r"(\d\s?(?:mm|cm|m))\s*[xX*×]\s*(?=\d)", r"\1 × ", t)
    t = re.sub(r"[Φϕφø¢]\s?", "Ø", t)
    t = re.sub(r"Ø\s+(?=\d)", "Ø", t)
    for pat, rep in UNITS:
        t = re.sub(pat, rep, t)
    if units:
        t = re.sub(r"(?<=\d)w\b", "W", t)
        t = NUM_UNIT.sub(r" \1", t)
    t = re.sub(r"(?<=\d)/ (?=\d)|(?<=\d) /(?=\d)", " / ", t)
    t = re.sub(r"(?<=[A-Za-z0-9″%])\((?=[\dØ])", " (", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


# Labels that mean the same thing on many pages.
SAME_LABELS = {
    "n.w/g.w": "Net / gross weight", "n.w./g.w.": "Net / gross weight", "nw/gw": "Net / gross weight",
    "n.w": "Net weight", "g.w": "Gross weight", "n.w.": "Net weight", "g.w.": "Gross weight",
}


def tidy_label(t):
    if t.strip().lower() in SAME_LABELS:
        return SAME_LABELS[t.strip().lower()]
    t = fix_words(t)
    t = re.sub(r"(?<![/\w])(Max|Min|max|min|Approx|approx)\b(?![.\-/])", r"\1.", t)
    t = re.sub(r"\b([LWHB])\s*[*xX×]\s*([LWHB])(?:\s*[*xX×]\s*([LWHB]))?\b",
               lambda m: " × ".join(g for g in m.groups() if g), t)  # L*W*H -> L × W × H
    t = re.sub(r"(?i)\b(max|min|dia|approx|no)\.(?=[A-Za-z])", r"\1. ", t)
    t = _decap(t) if _shouting(t) else sentence_case(t)
    for pat, rep in UNITS:
        t = re.sub(pat, rep, t)
    t = re.sub(r"(?<=\d)\s*~\s*(?=\d)", "–", t)
    t = re.sub(r"[Φϕφø¢]\s?", "Ø", t)
    t = NUM_UNIT.sub(r" \1", t)
    t = re.sub(r"(?<=[A-Za-z0-9.])\((?=[A-Za-z0-9Ø±])", " (", t)
    t = re.sub(r"\(\s+", "(", t)
    t = re.sub(r"\s+\)", ")", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def tidy_tables(p):
    for rows in p["specTables"]:
        for r in rows:
            for i, c in enumerate(r["cells"]):
                t = c["t"]
                if not t.strip():
                    if i > 0 and not r["head"] and r["cells"][0]["t"].strip():
                        c["t"] = "–"  # a blank value reads as missing data
                    continue
                if c.pop("keep", False):
                    continue
                edge = i == 0 or r["head"]
                words = re.findall(r"[A-Za-z]{3,}", t)
                if edge and (not re.search(r"\d", t) or (i == 0 and not r["head"] and len(words) >= 2)):
                    c["t"] = tidy_label(t)
                else:
                    code = edge and re.match(r"^[A-Z][A-Z0-9-]*\d[A-Z0-9-]*(\s|$)", t)  # model code such as WM210V-G
                    c["t"] = tidy_value(t, dims=not edge, units=not code)


# ------------------------------------------------------------------ entry point
def apply(products):
    from spec_fixes import FIXES, fix_models
    warnings = []
    warn = warnings.append
    entries = parse()
    by_slug = {p["slug"]: p for p in products}
    for key in entries:
        if key not in by_slug:
            raise SystemExit(f"product-copy.md: no product with slug {key}")
    for key in FIXES:
        if key not in by_slug:
            raise SystemExit(f"spec_fixes.py: no product with slug {key}")
    for p in products:
        if p.get("accessory"):
            continue
        key = p["slug"]
        fix = FIXES.get(key)
        if fix:
            fix(p)
        tidy_tables(p)
        p["models"] = fix_models(p["models"])
        if key in entries:
            apply_copy(p, entries[key], warn)
        else:
            warn(f"{key}: no edited copy in product-copy.md")
    seen = set()
    for p in products:
        if p["slug"] in seen:
            raise SystemExit(f"duplicate slug {p['slug']}")
        seen.add(p["slug"])
    for w in warnings:
        print("copyedit:", w)
