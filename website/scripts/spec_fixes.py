"""Per-machine corrections to the specification tables (see copyedit.py).

The old site's tables were pasted from supplier PDFs and lost cells, labels
and headers on the way. Each function below repairs one machine's tables. It
runs on the raw crawled text, before copyedit.tidy_tables() fixes spelling,
units and Title Case, so the text it writes still gets tidied.

Only clear errors are fixed here (a value that sits under the wrong label, a
lost header, a unit that cannot be right, a row copied twice). Values that look
wrong but cannot be proven from the page itself are left as they are and
listed in content-inventory/spec-review.md for the team to check.

Helpers:
  table(text)        build a table from lines like  "H Model | A | B"  (H = header row),
                     cells split on " | ", "text<3>" spans 3 columns, "_" is an empty cell
  edit(p, {...})     replace whole cell texts (every table, or one with ti=)
  relabel(p, {...})  replace row labels (first cell of body rows)
  drop(p, *labels)   remove body rows by label
"""
import re

FIXES = {}


def fix(*slugs):
    def deco(fn):
        for s in slugs:
            FIXES[s] = fn
        return fn
    return deco


def table(text):
    rows = []
    for line in text.strip("\n").splitlines():
        line = line.strip()
        if not line:
            continue
        head = line.startswith("H ")
        if head:
            line = line[2:]
        cells = []
        for i, c in enumerate(line.split(" | ")):
            c = c.strip()
            s = 1
            m = re.match(r"^(.*)<(\d+)>$", c)
            if m:
                c, s = m.group(1).strip(), int(m.group(2))
            if c == "_":
                c = ""
            cells.append({"t": c, "s": s, "th": head or i == 0})
        rows.append({"head": head, "cells": cells})
    return rows


def _tables(p, ti):
    return p["specTables"] if ti is None else [p["specTables"][ti]]


def edit(p, mapping, ti=None):
    for rows in _tables(p, ti):
        for r in rows:
            for c in r["cells"]:
                if c["t"] in mapping:
                    c["t"] = mapping[c["t"]]


def relabel(p, mapping, ti=None):
    """Exact match first, then a match that ignores letter case and spacing."""
    loose = {re.sub(r"\s+", " ", k).strip().lower(): v for k, v in mapping.items()}
    for rows in _tables(p, ti):
        for r in rows:
            if r["head"] or not r["cells"]:
                continue
            t = r["cells"][0]["t"]
            if t in mapping:
                r["cells"][0]["t"] = mapping[t]
            elif re.sub(r"\s+", " ", t).strip().lower() in loose:
                r["cells"][0]["t"] = loose[re.sub(r"\s+", " ", t).strip().lower()]


def drop(p, *labels, ti=None):
    for rows in _tables(p, ti):
        rows[:] = [r for r in rows if r["head"] or not r["cells"] or r["cells"][0]["t"] not in labels]


def drop_empty(p):
    """Remove body rows whose values are all blank or a dash."""
    for rows in p["specTables"]:
        rows[:] = [r for r in rows if r["head"] or len(r["cells"]) < 2
                   or any(c["t"].strip() not in ("", "–", "-") for c in r["cells"][1:])]


def row(p, label, ti=0):
    for r in p["specTables"][ti]:
        if r["cells"] and r["cells"][0]["t"].strip().lower() == label.lower():
            return r
    raise KeyError(f"{p['slug']}: no row {label!r}")


def fix_models(models):
    out = []
    for m in models:
        m = re.sub(r"\s+", " ", m).strip()
        if m and m not in out:
            out.append(m)
    return out


# ------------------------------------------------------------------ tapping machines
TAPPING_LABELS = {
    "Tapping Machine Capacity": "Tapping capacity",
    "Spindle Travel/Table travel (6 mm.)": "Spindle travel / table travel",
    "Spindle Travel/Table travel (6 mm)": "Spindle travel / table travel",
    "Distance Spindle to Column": "Distance from spindle to column",
    "Distance between chuck to base": "Distance from chuck to base",
    "Distance between chuck to work table": "Distance from chuck to work table",
    "Size of base Plate-L x B": "Base plate size (L × B)",
    "Size of base Plate (L x B)": "Base plate size (L × B)",
    "Size of Work Table-L x B": "Work table size (L × B)",
    "Size of Work Table (L x B)": "Work table size (L × B)",
    "V-Belt (Inside)": "V-belt (inside)",
    "V-Belt for Motor (Outside)": "V-belt for motor (outside)",
    "Forwards Speeds Range": "Forward speeds (rpm)",
    "Forward Speeds Range": "Forward speeds (rpm)",
    "Reverse Speeds Range": "Reverse speeds (rpm)",
    "Motor Single phase or three phase": "Motor (single-phase or three-phase)",
    "Motor (Single phase or Three phase)": "Motor (single-phase or three-phase)",
    "Overall front to back": "Overall depth (front to back)",
    "Overall Front to Back": "Overall depth (front to back)",
    "Weight approx": "Approx. weight",
    "Weight Approx": "Approx. weight",
}


@fix("12-mm-tapping-machine", "12mm-extra-distance-tapping-machine", "19mm-tapping-machine",
     "automatic-pitch-control-tapping-machine-19mm", "6-mm-tapping-machine")
def tapping(p):
    rows = p["specTables"][0]
    if rows[0]["cells"][0]["t"] == "Tapping Machine Capacity":  # 6 mm page lost its header row
        rows[0]["head"] = False
        for c in rows[0]["cells"]:
            c["th"] = False
        rows[0]["cells"][0]["th"] = True
        rows.insert(0, table("H Specification | Value")[0])
    relabel(p, TAPPING_LABELS)
    edit(p, {"Inside A-71": "A-71", "Inside B-72": "B-72", "480 / 750 / 1401": "480 / 750 / 1400"})
    for r in rows:
        if r["cells"][0]["t"].endswith("speeds (rpm)"):
            r["cells"][1]["t"] = r["cells"][1]["t"].replace(" ", "").replace("/", " / ")
    drop(p, "Gear Motor H.P. & R.P.M. (Single Phase)")
    drop_empty(p)


# ------------------------------------------------------------------ 0–12
@fix("2-in-1-straightener-feeder")
def straightener_feeder(p):
    edit(p, {"Technical Specifications – UL Series": "UL series (uncoiler + straightener)",
             "Technical Specifications – ULS Series": "ULS series (uncoiler + straightener with feeder)",
             "Speed (M/min)": "Speed (m/min)", "Material ID (mm)": "Coil ID (mm)",
             "Material OD (mm)": "Coil OD (mm)", "Material Weight (kg)": "Coil weight (kg)",
             "Maximum Width (mm)": "Max. width (mm)", "Feed Roller (Φ)": "Feed rollers (Ø mm × number)",
             "Correction Roller (Φ)": "Straightening rollers (Ø mm × number)",
             "Max Material Volume (kg)": "Max. coil weight (kg)", "0.35-2.5 / 0.5-3.2": "0.35–2.5 / 0.5–3.2",
             "Manual/Hydraulic": "Manual / hydraulic"})
    each_cell(p, lambda t: t.replace("/", " / ") if re.fullmatch(r"\d+/\d+", t) and not t.startswith("1/") else t)


@fix("2-in-1-uncoiler-leveler")
def uncoiler_leveller(p):
    p["specTables"] = [table("""
        H Model | UL-200 | UL-300 | UL-400 | UL-500 | UL-600
        H Heavy model | UL-200A | UL-300A | UL-400A | UL-500A | UL-600A
        Material width (mm) | 200 | 300 | 400 | 500 | 600
        Material thickness, UL (mm) | 0.35–2.2<5>
        Material thickness, UL-A (mm) | 0.35–3.2<5>
        Coil ID (mm) | 450–530<5>
        Coil OD (mm) | 1200<5>
        Coil weight, UL (kg) | 1000<3> | 3000<2>
        Coil weight, UL-A (kg) | 2000<3> | –<2>
        Motor, UL (HP) | 1 | 2 | 2 | 3 | 3
        Motor, UL-A (HP) | 2 | 3 | 3 | 5 | 5
        Coil expansion | Manual<5>
    """)]


@fix("af-pneumatic-air-feeder")
def af_feeder(p):
    relabel(p, {"Air Press (kg/cm²)": "Air pressure (kg/cm²)", "Speed max. (次/min)": "Max. speed (strokes/min)",
                "Fixed Stock cl. Force (kg)": "Fixed clamp force (kg)",
                "Movable Stock cl. Force (kg)": "Moving clamp force (kg)",
                "Pulling cl. Force (kg)": "Pulling force (kg)", "Air Consump. L/min": "Air use (litres/min)",
                "Weight (Include Tool) kg": "Weight with tooling (kg)"})


@fix("all-geared-precision-radial-drilling-machine-mag-2")
def mag(p):
    rows = p["specTables"][0]
    del rows[0]  # "Item | Model" row; the model names were left without a label
    rows[0]["cells"].insert(0, {"t": "Model", "s": 1, "th": True})
    relabel(p, {
        "Max. Drilling Capacity in Steel (M.S.)": "Max. drilling capacity in mild steel (mm)",
        "Max. Drilling Capacity in Cast-iron (C.I.)": "Max. drilling capacity in cast iron (mm)",
        "Tapping in Steel": "Tapping capacity in steel (mm)",
        "Spindle Travel": "Spindle travel (mm)",
        "No. of Spindle Speed (Range) RPM": "Spindle speeds (range in rpm)",
        "Auto Power Feed": "Auto power feed (mm/rev)",
        "Optional Feed 6": "Optional feeds, 6 steps (mm/rev)",
        "Column Diameter": "Column diameter (mm)",
        "Max./Mini. Distance Spindle Centre to Column Centre": "Spindle centre to column centre, max. / min. (mm)",
        "Horizontal Movement of Drilling Head": "Horizontal movement of drilling head (mm)",
        "Max. / Min. Distance Spindle Nose to Base Plate": "Spindle nose to base plate, max. / min. (mm)",
        "Vertical Movement of Radial Arm": "Vertical movement of radial arm (mm)",
        "Working Surface of Box-Table": "Box table working surface (mm)",
        "Height of Box Table": "Box table height (mm)",
        "Working Surface of Base Plate": "Base plate working surface (mm)",
        "Height of the Base Plate": "Base plate height (mm)",
        "Drilling Head Motor (H.P. / RPM)": "Drilling head motor (HP / rpm)",
        "Elevating Motor (H.P. / RPM)": "Arm lifting motor (HP / rpm)",
        "Base Plate Dimensions (Length x Width)": "Base plate size, L × W (mm)",
        "Total Height of the Machine (Approx)": "Approx. total height (mm)",
        "Weight (Approx) kg.": "Approx. weight (kg)",
    })


@fix("bandsaw-butt-welding-machine")
def bbw(p):
    relabel(p, {"Nominal Capacity (KVA)": "Rated capacity (kVA)", "Grinder (KVA)": "Grinder (kVA)",
                "Input Volts (V AC)": "Input voltage", "Phases (nos.)": "Phases",
                "Input Max. Current (Amps)": "Max. input current (A)",
                "Mains Supply Cable Size – Copper (mm²)": "Copper supply cable size (mm²)",
                "Machine Duty Cycle": "Duty cycle", "Material to be welded": "Blades it can weld"})
    edit(p, {"Bi-MetalBand Saw Blades": "Bi-Metal Band Saw Blades", "Physical Specifications": "Size and weight",
             "Blade Compatibility": "Blades"})
    # The inch row spans the FBW-2754PN column too, but that model takes 0.9–1.6 mm blades.
    r = row(p, "Blade thickness (inches)")
    r["cells"][-1:] = [{"t": "0.0354″ to 0.0630″", "s": 1, "th": False},
                       {"t": "0.0314″ to 0.0551″", "s": 2, "th": False}]


@fix("bench-lathe-cq6230d")
def cq6230d(p):
    p["specTables"] = [table("""
        H Model | CQ6230D<2> | CQ6230D (variable speed)<2>
        H _ | Metric | Inch | Metric | Inch
        Capacity<5>
        Swing over bed | 300 mm | 12″ | 300 mm | 12″
        Swing over cross slide | 178 mm | 7″ | 178 mm | 7″
        Swing in gap | 430 mm | 17″ | 430 mm | 17″
        Max. workpiece length | 714 / 914 mm | 28″ / 36″ | 914 mm | 36″
        Max. turning length | 560 / 760 mm | 22″ / 30″ | 760 mm | 30″
        Spindle<5>
        Spindle bore | 38 mm | 1-1/2″ | 38 mm | 1-1/2″
        Spindle bore taper | MT5<2> | MT5<2>
        Spindle speeds | 9 steps, 75–1400 rpm<2> | 60–400 rpm or 380–2200 rpm<2>
        Tailstock quill taper | MT3<2> | MT3<2>
        Threads and feeds<5>
        Metric threads (26 kinds) | 0.4–7 mm<2> | 0.4–7 mm<2>
        Inch threads (34 kinds) | 4–56 TPI<2> | 4–56 TPI<2>
        Leadscrew pitch | 3 mm | 8 TPI | 3 mm | 8 TPI
        Longitudinal feeds (32 kinds) | 0.052–1.392 mm/rev | 0.002–0.0548″/rev | 0.052–1.392 mm/rev | 0.002–0.0548″/rev
        Cross feeds (32 kinds) | 0.014–0.38 mm/rev | 0.0007–0.0187″/rev | 0.014–0.38 mm/rev | 0.0007–0.0187″/rev
        Travel<5>
        Max. saddle travel | 600 / 800 mm | 23-1/2″ / 31-1/2″ | 800 mm | 31-1/2″
        Max. cross slide travel | 160 mm | 5-5/16″ | 160 mm | 5-5/16″
        Max. top slide travel | 85 mm | 3-1/4″ | 85 mm | 3-1/4″
        Tailstock quill travel | 95 mm | 3-3/4″ | 95 mm | 3-3/4″
        Motor and size<5>
        Main motor | 1.1 kW (1.5 HP)<2> | 1.1 kW (1.5 HP)<2>
        Motor frequency | 50 Hz or 60 Hz<2> | 50 Hz or 60 Hz<2>
        Motor voltage | 380/415 V, 115/230 V or 110/200 V<2> | 380/415 V, 115/230 V or 110/200 V<2>
        Overall size (L × W × H) | 160 × 73 × 127 cm<2> | 160 × 73 × 127 cm<2>
        Net weight | 480 kg<2> | 480 kg<2>
        Packing size (L × W × H) | 148 (or 168) × 75 × 142 cm<2> | 168 × 75 × 142 cm<2>
    """)]


@fix("bench-lathe-machine-c0632e")
def c0632e(p):
    relabel(p, {"Speeds number": "Number of speeds", "Speeds range": "Speed range",
                "Cutting tool max section": "Max. tool size", "Threads imperial pitches": "Inch threads",
                "Thread metric pitches": "Metric threads", "Longitudinal feeds imperial": "Longitudinal feeds (inch)",
                "Longitudinal feeds metric": "Longitudinal feeds (metric)", "Cross feeds imperial": "Cross feeds (inch)",
                "Cross feeds metric": "Cross feeds (metric)", "Tailstock barrel taper and travel": "Tailstock quill taper and travel",
                "Compoud rest travel": "Top slide travel", "Spindle bore and nose": "Spindle bore",
                "Taper in nose": "Spindle taper", "Net /Gross weight": "Net / gross weight"})
    edit(p, {
        "Φ212 mm (8-1/6″)": "Ø212 mm (8-11/32″)",
        "Φ491mm (9-1/3″)": "Ø491 mm (19-1/3″)",
        "8 or 16 ( pole changeable motor:optional )": "8, or 16 with the optional 2-speed motor",
        "36 Nos. 8-112TPI or (34 Nos. 4-56TPI)": "36 pitches, 8–112 TPI (or 34 pitches, 4–56 TPI)",
        "28 Nos. 0.2-5 mm pitch or (26 Nos. 0.4-7mm)": "28 pitches, 0.2–5 mm (or 26 pitches, 0.4–7 mm)",
        "36Nos. 0.0019-0.0273″ / Rev or (32 Nos. 0.002-0.548″/Rev)": "36 feeds, 0.0019–0.0273″/rev (or 32 feeds, 0.002–0.0548″/rev)",
        "36Nos. 0.050-0.696″ / Rev or (32 Nos. 0.052-0.392″/Rev)": "36 feeds, 0.050–0.696 mm/rev (or 32 feeds, 0.052–1.392 mm/rev)",
        "36Nos.0.0006-0.0094″ / Rev or (32 Nos. 0.007-0.0187″/Rev)": "36 feeds, 0.0006–0.0094″/rev (or 32 feeds, 0.0007–0.0187″/rev)",
        "36Nos. 0.013-0.188″ / Rev or (32 Nos. 0.014-0.380″/Rev)": "36 feeds, 0.013–0.188 mm/rev (or 32 feeds, 0.014–0.380 mm/rev)",
        "Φ38mm(1-1/2″) OR Φ52mm(2″)": "Ø38 mm (1-1/2″) or Ø52 mm (2″)",
        "MT3 100 mm (3-15 / 16″)": "MT3, 100 mm (3-15/16″)",
        "1.5 KW / 3 PH or 1 PH": "1.5 kW, 3-phase or 1-phase",
        "570 / 620 kg 620/670 kg": "570 / 620 kg (750 mm), 620 / 670 kg (1000 mm)",
        "610 / 660 kg 650 / 700 kg": "610 / 660 kg (750 mm), 650 / 700 kg (1000 mm)",
        "1890 / 1940 X 750 X 1510 mm": "1890 (or 1940) × 750 × 1510 mm",
        "750mm (30″)/1000mm(40″)": "750 mm (30″) or 1000 mm (40″)",
    })


def ungroup(p, width, ti=0):
    """Rows that start with a group name (a lost rowspan) get the group as a section row instead."""
    rows = p["specTables"][ti]
    out = []
    for r in rows:
        if not r["head"] and len(r["cells"]) == width + 1 and sum(c["s"] for c in r["cells"]) > width:
            out.append({"head": False, "cells": [{"t": r["cells"][0]["t"], "s": width, "th": True}]})
            r["cells"] = r["cells"][1:]
            r["cells"][0]["th"] = True
        out.append(r)
    rows[:] = out


def respan(p, mapping, ti=0):
    """Change column spans, e.g. {3: 2, 2: 1} when a header had one column too many."""
    for r in p["specTables"][ti]:
        for c in r["cells"]:
            c["s"] = mapping.get(c["s"], c["s"])


# ------------------------------------------------------------------ 13–24
@fix("booster-air-compressor-high-pressure-models")
def booster(p):
    head = ("H Model | Motor (HP) | Cylinders | Piston displacement (CFM) | Free air delivery (CFM) | "
            "Max. pressure (PSIG) | Max. pressure (kg/cm²) | Air receiver, horizontal (litres)")
    for ti, title in enumerate(["Multi-stage high-pressure models, air-cooled or water-cooled (inter-cooling optional)",
                                "Duplex models (two compressors)"]):
        rows = p["specTables"][ti]
        rows[0]["cells"][0]["t"] = title
        rows[1:3] = table(head)


@fix("bs-1018-horizontal-band-saw-machine")
def bs1018(p):
    p["specTables"] = [table("""
        H Model | BS-1018 | BS-1018R
        Cutting capacity<3>
        Round bar at 90° | 254 mm (10″) | 254 mm
        Rectangle at 90° | 127 × 457 mm (5″ × 18″) | 160 × 406 mm
        Round bar at 45° | 150 mm (6″) | 170 mm
        Rectangle at 45° | 150 × 190 mm (6″ × 7.5″) | 160 × 190 mm
        Blade<3>
        Blade speeds at 60 Hz (m/min) | 35, 60, 88, 115 | 35, 60, 88, 115
        Blade speeds at 50 Hz (m/min) | 26, 50, 73, 95 | 26, 50, 73, 95
        Blade size (mm) | 27 × 0.9 × 3280 | 27 × 0.9 × 3280
        Motor and size<3>
        Motor | 1.5 kW (2 HP), 3-phase | 1.5 kW (2 HP), 3-phase
        Drive | V-belt | V-belt
        Packing size (cm) | 183 × 83 × 115 | 189 × 84 × 134
        Net / gross weight (kg) | 310 / 385 | 300 / 360
    """)]


@fix("c0636d-metal-bench-lathe-machine")
def c0636d(p):
    relabel(p, {"Swing in length": "Gap length", "Admits between": "Distance between centres",
                "Taper in nose": "Spindle taper", "Speeds number": "Number of speeds", "Speeds range": "Speed range",
                "Compound rest travel": "Top slide travel", "Lead screw thread": "Leadscrew pitch",
                "Cutting tool max section": "Max. tool size", "threads imperial pitches": "Inch threads",
                "threads metric pitches": "Metric threads", "threads diametral pitches": "Diametral pitch threads",
                "threads module pitches": "Module threads", "Longitudinal feeds imperial": "Longitudinal feeds (inch)",
                "Longitudinal feeds metric": "Longitudinal feeds (metric)", "Cross feeds imperial": "Cross feeds (inch)",
                "Cross feeds metric": "Cross feeds (metric)", "Quill diameter": "Tailstock quill diameter",
                "Quill travel": "Tailstock quill travel", "Quill taper": "Tailstock quill taper",
                "NG/GW (kg)": "Net / gross weight (kg)"})
    edit(p, {"NO.5 morse": "MT5", "NO.3 morse": "MT3", "70-2000r/min": "70–2000 rpm",
             "8T.P.I. or 3mm pitch": "8 TPI or 3 mm", "42 Nos. 4-112T.P.I": "42 pitches, 4–112 TPI",
             "44 Nos. 0.1-7mm": "44 pitches, 0.1–7 mm", "25 Nos. 16-112DP": "25 pitches, 16–112 DP",
             "34 Nos. 0.1-1.75MP": "34 pitches, module 0.1–1.75",
             "24 Nos. 0.00168-0.1175″/rev": "24 feeds, 0.00168–0.1175″/rev",
             "24 Nos. 0.046-3.249 mm/rev": "24 feeds, 0.046–3.249 mm/rev",
             "32 Nos. 0.00046-0.03231″/rev": "32 feeds, 0.00046–0.03231″/rev",
             "24 Nos. 0.01-0.703 mm/rev": "24 feeds, 0.01–0.703 mm/rev",
             "1.5KW 2PH": "1.5 kW (2 HP)",
             "168×76×153(750mm) or 193×76×153(1000mm)": "168 × 76 × 153 (750 mm) or 193 × 76 × 153 (1000 mm)",
             "510/630(750mm) or 540/645(1000mm)": "510 / 630 (750 mm) or 540 / 645 (1000 mm)"})


@fix("c1-micro-lathe-variable-speed-6x10-mini-lathe")
def c1(p):
    rows = p["specTables"][0]
    rows[0] = table("H Model | C1 (6″ × 10″)")[0]
    drop(p, "Product Item", "Standard Accessory")  # accessories are listed in their own tab
    relabel(p, {"Hole through Spindle": "Spindle bore", "Range Of Metric Threads": "Metric threads",
                "Range Of Imperial Threads": "Inch threads", "Connecting Voltage": "Supply voltage"})
    edit(p, {"0.5 – 2 mm ( 5 thread pitches )": "0.5–2 mm (5 pitches)",
             "16 – 24 TPI ( 5 thread pitches )": "16–24 TPI (5 pitches)",
             "Single Phase 230V or 110V": "Single-phase, 230 V or 110 V"})


@fix("cg-100-grinding-machine-2")
def cg100(p):
    relabel(p, {"Grinding Capacity (Diameter)": "Grinding diameter range", "Grinding Wheel Motor": "Grinding wheel motor",
                "Regulating Wheel Speed": "Regulating wheel speed (low / medium / high)"})
    edit(p, {"Min. 1 mm – Max. 75 mm": "1–75 mm", "Min. 1800 RPM – Max. 2000 RPM": "1800–2000 rpm",
             "Min. 20 RPM – Med. 40 RPM – Max. 100 RPM": "20 / 40 / 100 rpm",
             "5.5 / 7.5 KW / HP": "5.5 kW (7.5 HP)", "0.75 / 1.0 KW / HP": "0.75 kW (1 HP)",
             "0.12 / 0.16 KW / HP": "0.12 kW (0.16 HP)", "+5° to -2°": "+5° to –2°"})


@fix("ck210-cnc-mini-lathe-machine")
def ck210(p):
    rows = p["specTables"][0]
    rows[0] = table("H Model | CK210")[0]
    acc = [r for r in rows if r["cells"][0]["t"] == "Repetitive positioning accuracy"]
    acc[0]["cells"][1]["t"] = "0.01–0.02 mm"
    rows.remove(acc[1])
    relabel(p, {"Spindle aperture": "Spindle bore", "X-axis stroke": "X-axis travel",
                "X-axis fast moving speed": "X-axis rapid speed", "Z-axis fast moving speed": "Z-axis rapid speed",
                "Minimum setting unit": "Smallest setting step", "Repetitive positioning accuracy": "Repeat positioning accuracy",
                "Accuracy level of screw rod": "Ball screw accuracy grade", "Tail socket diameter": "Tailstock quill diameter",
                "Short stroke of tail seat cover": "Tailstock quill travel", "Tailstock sleeve taper": "Tailstock quill taper",
                "N.W": "Net weight"})
    edit(p, {"1.2kw": "1.2 kW", "2N.m": "2 N·m",
             "1170X700X860mm 1170*700*1300mm+Stand": "1170 × 700 × 860 mm (1170 × 700 × 1300 mm with stand)",
             "200kg 340KG (+ stand)": "200 kg (340 kg with stand)"})


@fix("ck6150e-metal-bed-cnc-lathe")
def ck6150e(p):
    p["specTables"][0][0] = table("H Item | Unit | CK6150E")[0]
    ungroup(p, 3)
    edit(p, {"3 steps/80-1500": "3 steps, 80–1500", "Metric Φ90/MT5": "Metric Ø90 / MT5",
             "NC turret 4 position": "4-position NC turret", "T": "tonne"})
    r = row(p, "Tailstock quill taper")
    r["cells"][1]["t"] = "–"


@fix("cm6241-lathe-machine")
def cm6241(p):
    p["specTables"][0][0] = table("H Model | CM6241 × 1000 | CM6241 × 1500")[0]
    respan(p, {3: 2, 2: 1})
    relabel(p, {"Max.travel of compound rese": "Max. travel of top slide", "Taper of spindle speed": "Spindle bore taper",
                "Range of metric longitudinal feeds range": "Metric longitudinal feeds",
                "Range of inch longitudinal feeds": "Inch longitudinal feeds", "Range of metric cross feeds": "Metric cross feeds",
                "Range of inch cross feeds": "Inch cross feeds", "Range of metric threads": "Metric threads",
                "Range of inch threads": "Inch threads", "Range of Diametrical pitch": "Diametral pitch threads",
                "Range of module pitches": "Module threads", "Dia. of tailstock sleeve": "Tailstock quill diameter",
                "Travel of tailstock sleeve": "Tailstock quill travel", "Morse taper of tailstock sleeve": "Tailstock quill taper",
                "Range of spindle speed": "Spindle speeds", "Power of main motor": "Main motor",
                "Power of coolant pump": "Coolant pump"})
    edit(p, {"210mm(8 1/2″)": "210 mm (8-1/2″)", "140mm(5 1/2″)": "140 mm (5-1/2″)", "120mm(4 3/4″)": "120 mm (4-3/4″)",
             "M.T.#6": "MT6", "M.T.#4": "MT4", "16 changes 25-1800 r/min": "16 speeds, 25–1800 rpm",
             "4 T.P.I.": "4 TPI", "0.05-1.7mm/rev (17 Nos)": "0.05–1.7 mm/rev (17 feeds)",
             "0.002″-0.067″/rev (17 Nos)": "0.002–0.067″/rev (17 feeds)",
             "0.025-0.85mm/rev (17 Nos)": "0.025–0.85 mm/rev (17 feeds)",
             "0.001″-0.0335″/rev (17 Nos)": "0.001–0.0335″/rev (17 feeds)",
             "0.2-14mm (NO. 39)": "0.2–14 mm (39 pitches)", "2-72 T.P.I. (NO. 45)": "2–72 TPI (45 pitches)",
             "8-44 D.P. (21 Nos)": "8–44 DP (21 pitches)", "0.3-3.5 M.P. (18 Nos)": "Module 0.3–3.5 (18 pitches)",
             "2.2/3.3kw (optional 3/5.5kw)": "2.2 / 3.3 kW (optional 3 / 5.5 kW)", "4P, 3PH 90W": "90 W, 3-phase, 4-pole",
             "1940mm×850mm×1320mm": "1940 × 850 × 1320 mm"})


@fix("cnc-centerless-grinding-machine")
def cnc_centreless(p):
    relabel(p, {"Width Infeed (mm)": "Infeed width (mm)", "Speed width VFD": "Grinding wheel speed (with VFD)",
                "Speed RPM-VFD": "Regulating wheel speed with VFD (rpm)",
                "Speed-Servo Drive": "Regulating wheel speed with servo drive (rpm)",
                "Lubrication Pump": "Lubrication pump motor", "Net Weight Approx (Kgs)": "Approx. net weight (kg)"})
    edit(p, {"+6° to -3°": "+6° to –3°", "+5° to -3°": "+5° to –3°"})


@fix("cnc-lathe-ck6130s-ck6136s-ck6140s")
def ck6130s(p):
    relabel(p, {"Max.cutting dia. for disc parts": "Max. turning diameter (disc parts)",
                "Max.cutting dia. for axle parts": "Max. turning diameter (shaft parts)",
                "6-way turret max turning length": "Max. turning length with 6-way turret",
                "6-way turret max turning diameter": "Max. turning diameter with 6-way turret",
                "Taper bore of spindle": "Spindle bore taper", "Steps of spindle speed (manual)": "Spindle speed steps",
                "Range of spindle speed": "Spindle speed range", "Rapid feed for axis X": "X-axis rapid feed",
                "Rapid feed for axis Z": "Z-axis rapid feed", "External diameter of Tailstock Sleeve": "Tailstock quill diameter",
                "Taper bore of tailstock sleeve": "Tailstock quill taper", "Max.traverl of tailstock sleeve": "Max. tailstock quill travel",
                "Min. input": "Smallest setting step"})
    edit(p, {"M.T.NO.5 or 40° tapper": "MT5 or 40° taper", "M.T.NO.5": "MT5", "M.T.NO.6": "MT6",
             "M.T.NO.3": "MT3", "M.T.NO.4": "MT4", "3.7kw(specific 5.5kw)": "3.7 kW (5.5 kW on request)",
             "4-way, 6-way, gang tools": "4-way, 6-way or gang tools"})


@fix("cnc-milling-machine-xk6325-xk6325d-2")
def xk6325d(p):
    p["specTables"] = [table("""
        H Item | Unit | XK6325D
        Table size (L × W) | mm | 1270 × 254 or 1370 × 254
        T-slots (number × width) | mm | 3 × 16
        Max. table load | kg | 280
        X-axis travel (table, left–right) | mm | 850
        Y-axis travel (table, in–out) | mm | 420
        Z-axis travel (quill) | mm | 420
        Rapid feed, X / Y / Z | mm/min | 5000
        Servo motors, X / Y / Z | kW | 1
        Knee vertical travel | mm | 400
        Ram travel | mm | 470
        Spindle nose to table | mm | 0–400
        Milling head<3>
        Spindle speeds, standard (16 steps) | rpm | 60–4500 (50 Hz) / 80–5440 (60 Hz)
        Spindle speeds, optional variable | rpm | 65–4200
        Spindle taper | – | ISO 40
        Main motor | HP | 5
        Head swivel | – | 90°
        Head tilt | – | 45°
        Other<3>
        CNC control | – | GSK980
        Packing size | cm | 190 × 200 × 223
        Gross weight | kg | 1590
    """)]


@fix("cnc-press-brake")
def cnc_press_brake(p):
    rows = p["specTables"][0]
    rows[0]["head"] = True
    rows[0]["cells"][0]["t"] = "Model"
    for c in rows[0]["cells"]:
        c["th"] = True
    # 8–200 mm per minute is far too slow for a press brake: the old page meant mm per second.
    relabel(p, {"Bending force (KN)": "Bending force (kN)", "Between Columns (mm)": "Distance between columns (mm)",
                "Daylight (mm)": "Open height, daylight (mm)", "Slide Stroke (mm)": "Ram stroke (mm)",
                "Down Speed (mm/min)": "Approach speed (mm/s)", "Pressing Speed (mm/min)": "Bending speed (mm/s)",
                "Return Speed (mm/min)": "Return speed (mm/s)", "Back Gauge Stroke (mm)": "Back gauge travel (mm)",
                "Outline Size (L mm)": "Overall length (mm)", "Outline Size (W mm)": "Overall width (mm)",
                "Outline Size (H mm)": "Overall height (mm)"})


def each_cell(p, fn, ti=None):
    for rows in _tables(p, ti):
        for r in rows:
            for c in r["cells"]:
                c["t"] = fn(c["t"])


def make_head(r, label=None):
    r["head"] = True
    for c in r["cells"]:
        c["th"] = True
    if label is not None:
        r["cells"][0]["t"] = label


# ------------------------------------------------------------------ 25–37
@fix("cnc-servo-electric-press-brake")
def servo_press_brake(p):
    each_cell(p, lambda t: t.replace("EURO GENIUS ", ""))
    edit(p, {"Type": "Model", "Bending Capacity (KN)": "Bending force (kN)", "Daylight Opening (mm)": "Open height, daylight (mm)",
             "Stroke (mm)": "Ram stroke (mm)", "Max. Bending Speed (mm/s)": "Bending speed (mm/s)",
             "Motor Power (kw)": "Motor power (kW)", "Length+/- (mm)": "Overall length, approx. (mm)",
             "Width+/- (mm)": "Overall width, approx. (mm)", "Height+/- (mm)": "Overall height, approx. (mm)",
             "Weight+/- (kg)": "Weight, approx. (kg)", "Backgauge stroke (mm)": "Back gauge travel (mm)"})


@fix("cone-pulley-drive-shaping-machines")
def shaper(p):
    each_cell(p, lambda t: re.sub(r"^HS – (\d+)$", r"HS-\1", t))
    edit(p, {"A-CAPACITY": "Capacity", "B-TABLE": "Table", "C-TOOL HEAD": "Tool head",
             "E-SPEEDS & FEEDS": "Speeds and feeds", "F-DRIVE ELECTRICAL EQ UIPMENT": "Drive and electrical",
             "60° L 60° R": "60° left, 60° right", "hand feed": "By hand", "on order": "On request",
             "3.5 AMP": "3.5 A", "5 AMP": "5 A"})
    # The stroke sizes are inches (12″ = 305 mm stroke), not degrees.
    each_cell(p, lambda t: re.sub(r"^(\d+)°$", r"\1″", t))
    relabel(p, {"Capacity": "Capacity (max. stroke)", "Length of Width Ram Bearing": "Ram bearing (length × width)",
                "Max. & Min. Distance From Table of Ram": "Table to ram, max. / min.",
                "Working Surface of Table": "Table working surface",
                "Angular Movement of Table on Either Slides": "Table swivel",
                "Max Vertical Travel of Tool Slide": "Max. vertical travel of tool slide",
                "Dia of Clutch Pulley": "Clutch pulley diameter",
                "Range of Ram Speeds (Stroke Per Minute)": "Ram speeds (strokes per minute)",
                "Dia of Motor Pulley": "Motor pulley diameter", "Range of Table Feed Per Stroke of Ram": "Table feed per ram stroke",
                "Range of Tool Head Feed": "Tool head feed",
                "Automatic Tool Head Feed & Tool Lifting": "Automatic tool head feed and tool lifting",
                "Power Supply": "Motor", "Speed Rpm": "Motor speed",
                "Main Switch Starter (Push Button Type)": "Push-button starter rating"})
    r = row(p, "Table to ram, max. / min.")
    for c in r["cells"][1:]:
        c["t"] = re.sub(r"\s*[x×]\s*", " / ", c["t"])
    r = row(p, "Ram speeds (strokes per minute)")
    for c in r["cells"][1:]:
        c["t"] = re.sub(r"^4: ", "4 speeds: ", c["t"]).replace(",", ", ")


@fix("double-body-fly-press-machine")
def double_fly_press(p):
    edit(p, {"BF9P-D12": "BFP-D12"})
    # Only the BFP-D3 value is a flywheel size; the others repeat the screw diameters.
    r = row(p, "Diameter of Flywheel (mm)")
    for c in r["cells"][2:]:
        c["t"] = "–"
    drop_empty(p)
    relabel(p, {"Base to Guide (mm)": "Bed to guide (mm)", "Between Frames (mm)": "Distance between frames (mm)",
                "Hole in Ram (Diameter mm)": "Ram hole diameter (mm)", "Hole in Ram (Deep mm)": "Ram hole depth (mm)",
                "Hole in Bed Without Ring (mm)": "Bed hole without ring (mm)", "Hole in Bed with Ring (mm)": "Bed hole with ring (mm)"})


@fix("electric-section-pipe-roll-bending-machine")
def electric_rbm(p):
    del p["specTables"][1:]  # capacity chart lost its row labels (shape of section); offered on request instead
    relabel(p, {"Dia. Of roller(mm)": "Roller shaft diameter (mm)", "Power": "Motor", "Spindle speed": "Roller speed",
                "Packing Size": "Packing size"})
    edit(p, {"9.3r/min": "9.3 rpm", "13r/min": "13 rpm", "2.25kw": "2.25 kW", "1.5kw/2HP": "1.5 kW (2 HP)",
             "2.2kw/3HP": "2.2 kW (3 HP)", "425/495KGS": "425 / 495 kg", "450/582KGS": "450 / 582 kg",
             "730/780KGS": "730 / 780 kg"})


@fix("engine-lathe-machine")
def cwa(p):
    rows = p["specTables"][0]
    make_head(rows[0], "Model")
    for r in rows:
        if r["cells"][0]["t"] == "Carriage":
            make_head(r)
    edit(p, {"8T": "8 tonnes", "1.5m 2m 3m 4m 5m 6m 8m 10m 12m": "1.5, 2, 3, 4, 5, 6, 8, 10 or 12 m",
             "metric 140#": "Metric 140", "metric 80# or M6#": "Metric 80 or MT6",
             "3.15–315 r/min or 2.5–250 r/min; types of rev: forward 21, backward 12":
                 "3.15–315 rpm or 2.5–250 rpm (21 forward and 12 reverse speeds)",
             "31 types, 1/4–24 tooth/hour": "31 types, 1/4–24 TPI",
             "3400 mm/min, 1700 mm/min": "3400 / 1700 mm/min", "Head Stock": "Headstock",
             "Gear Box — Threads & Feeds": "Gearbox – threads and feeds", "Tool-Post": "Tool post"})
    relabel(p, {"Center distance": "Distance between centres", "Spindle hole": "Spindle bore",
                "Metric threads range (kinds)": "Metric threads", "Inch threads range (kinds)": "Inch threads",
                "Module threads range (kinds)": "Module threads", "Diametral threads range (kinds)": "Diametral pitch threads",
                "Longitudinal feeds range (kinds)": "Longitudinal feeds", "Cross feed range (kinds)": "Cross feeds",
                "Rapid feed: Long/Cross": "Rapid feed, longitudinal / cross",
                "Distance between Center & Tool": "Centre height above tool seat", "Compound rest travel": "Top slide travel",
                "Sleeve diameter": "Tailstock quill diameter", "Sleeve taper": "Tailstock quill taper",
                "Sleeve travel": "Tailstock quill travel"})


@fix("fine-feed-cone-pulley-type-radial-drill-machine-40-900-model")
def radial_40_900(p):
    p["specTables"][0][0] = table("H Specification | 40/900")[0]
    drop(p, "Range of Power Feeds")
    relabel(p, {"Drilling (M.S.)": "Drilling in mild steel", "Drilling (C.I.)": "Drilling in cast iron",
                "Tapping (M.S.)": "Tapping in mild steel", "Tapping (C.I.)": "Tapping in cast iron",
                "Spindle Nose": "Spindle taper", "Spindle Slive Diameter": "Spindle sleeve diameter",
                "Number of Spindle Speed": "Number of spindle speeds", "Speed Min./Max.": "Spindle speed range (rpm)",
                "Number of Power Feeds": "Feed", "Elevating Motor For Arm": "Arm lifting motor",
                "Column Diameter": "Column diameter (mm)", "Dist From Spindle To Base Min./Max.": "Spindle to base, min. / max. (mm)",
                "Dist. From Column Face To Spindle Center Min./Max.": "Column face to spindle centre, min. / max. (mm)",
                "Drilling Head Traveras": "Drilling head travel (mm)", "Drilling Radius": "Drilling radius (mm)",
                "Traverse of Arm": "Arm travel (mm)", "Height of Base Plate": "Base plate height (mm)",
                "Working Surface": "Base plate working surface (mm)", "Number of T Slot": "Number of T-slots",
                "Overall Dimensions (L*W*H)": "Overall size, L × W × H (mm)", "Approximate": "Approx. weight"})
    edit(p, {"8 STEP PULLY": "8 (step pulley)", "MANUAL": "Manual", "300 x 910": "300 / 910", "350 x 900": "350 / 900"})


@fix("foot-shearing-machine")
def foot_shear(p):
    edit(p, {"2,0mm": "2.0 mm"})


@fix("gear-drive-wm210v-g-variable-speed-mini-lathe-machine")
def wm210(p):
    edit(p, {"WM210V-G Mini Metal Lathe": "WM210V-G", "0.1-0.20mm": "0.1–0.2 mm/rev", "4": "4-way"}, ti=0)
    relabel(p, {"Number of spindle speeds": "Spindle speed control", "Range of longitudinal feed": "Longitudinal feeds",
                "Max compound slide way": "Max. top slide travel", "Max carriage slide travel": "Max. cross slide travel",
                "Dimension": "Overall size"})


@fix("gh1440a-metal-mechanical-universal-lathe-machine")
def gh1440a(p):
    def mm_first(t):
        m = re.match(r"^([\d.\-]+) \(([^)]+)\) mm$", t)
        return f"{m.group(1)} mm ({m.group(2)})" if m else t
    edit(p, {"0.03-0.688 (0.0011-0.0271”) in/rev mm": "0.03–0.688 mm/rev (0.0011–0.0271″/rev)",
             "0.015-0.220 (0.0003-0.01”) in/re mm": "0.015–0.220 mm/rev (0.0003–0.01″/rev)",
             "0.45-7.5 (22 kinds) mm": "0.45–7.5 mm (22 pitches)", "4-112 (40 kinds) TPI": "4–112 TPI (40 pitches)",
             "4 (8T.P.I)": "4 mm (8 TPI)", "MT#5": "MT5", "MT#3": "MT3", "45-1800 r/min": "45–1800 rpm",
             "1.5/2.4 Kw": "1.5 / 2.4 kW"})
    each_cell(p, mm_first)
    relabel(p, {"Max.Swing.over bed": "Max. swing over bed", "Max.Swing.over cross slide": "Max. swing over cross slide",
                "Max.Swing.over gap": "Max. swing over gap", "Taper of spindle bore": "Spindle bore taper",
                "Diameter of spindle bore": "Spindle bore", "Steps of spindle speeds": "Spindle speed steps",
                "Metric thread range": "Metric threads", "Inch screw thread range": "Inch threads",
                "Range of longitudinal feeds": "Longitudinal feeds", "Range of cross feeds": "Cross feeds",
                "Packing size of lathe (LxWxH)": "Packing size (L × W × H)"})


@fix("gh600-gear-head-hobby-lathe-machine")
def gh600(p):
    rows = p["specTables"][0]
    first = [r for r in rows if r["cells"][0]["t"] == "Spindle holding fixture"][0]
    rows.remove(first)  # "52 mm" under GH600 is the GHT600 quill travel, repeated in the wrong column
    i = next(k for k, r in enumerate(rows) if r["cells"][0]["t"].startswith("Milling capacity"))
    rows.insert(i, table("Milling and drilling head (GHT600 only)<3>")[0])
    relabel(p, {"Model No.": "Model", "Max. swing over middle carriage": "Max. swing over cross slide",
                "Max. cross stroke of toolpost": "Max. cross slide travel", "Max. long stroke of toolpost": "Max. top slide travel",
                "Max. stroke of tailstock sleeve": "Max. tailstock quill travel", "Main spindle speed steps": "Spindle speed steps",
                "Milling capacity and mill cutter (max.)": "Max. milling cutter", "Spindle holding fixture": "Spindle taper",
                "Sleeve travel": "Quill travel", "Spindle speed": "Spindle speed", "Motor": "Motor"})
    edit(p, {"Model No.": "Model", "80-1600r/min": "80–1600 rpm", "1165*580*620mm": "1165 × 580 × 620 mm",
             "1210*580*1700mm": "1210 × 580 × 1700 mm", "—": "–"})


# ------------------------------------------------------------------ 38–50
@fix("ghs4228-automatic-cnc-horizontal-band-sawing-machine", "ghs4228-automatic-cnc-horizontal-band-sawing-machine-copy")
def ghs(p):
    edit(p, {"m²/min": "m/min", "27,45,69": "27, 45, 69",
             "round: 280 square:280 rectangular: 280*280": "Round 280, square 280, rectangle 280 × 280",
             "round: 350 square: 350 rectangular: 350*350": "Round 350, square 350, rectangle 350 × 350",
             "Blade speed": "Blade speeds", "Overall dimension": "Overall size"})


@fix("hand-operated-plate-bending")
def bbr(p):
    p["specTables"][0][0] = table("H Model | Width × max. thickness (mm) | Top roller diameter (mm) | "
                                  "Bottom roller diameter (mm) | Motor (HP)")[0]
    p["specNotes"] = ""


@fix("hand-type-beading-machine")
def hand_beading(p):
    # The ETB rows belong to the motorised beading machine; this page is the hand-operated TB-12.
    rows = p["specTables"][0]
    rows[1:] = [r for r in rows[1:] if r["cells"][0]["t"] == "TB-12"]
    rows[1]["cells"][4]["t"] = "–"
    rows[1]["cells"][5]["t"] = "Hand operated"
    rows[0] = table("H Model | Roller length (mm) | Max. sheet thickness | Throat depth | Roller speed | Drive | Size (cm)")[0]


@fix("heavy-duty-bus-bar")
def jpmx(p):
    rows = p["specTables"][0]
    rows[0:2] = table("H Model | JPMX-303ESK | JPMX-503ESK | JPMX-803ESK")
    for r in rows:
        if r["cells"][0]["s"] == 2:
            r["cells"][0]["s"] = 1
    ungroup(p, 4)
    i = next(k for k, r in enumerate(rows) if r["cells"][0]["t"] == "Out dimension (mm)")
    rows.insert(i, table("General<4>")[0])
    relabel(p, {"Max. punching force (Kn)": "Max. punching force (kN)", "Max. bending force (Kn)": "Max. bending force (kN)",
                "Min. angle (Degree)": "Min. angle", "Out dimension (mm)": "Overall size (mm)", "Power (Kw)": "Motors",
                "Weight (Kg)": "Weight", "Bending precision (Degree)": "Bending accuracy",
                "Repeat bending precision (Degree)": "Repeat bending accuracy", "Punching diameter range (mm)": "Punching diameter (mm)"})
    edit(p, {"Shearing/Cutting": "Shearing / cutting", "±0.3": "±0.3°", "CNC precision": "CNC accuracy"})
    each_cell(p, lambda t: re.sub(r"^¢([\d.]+) ~ ¢(\d+)$", r"Ø\1–\2", t))


@fix("heavy-duty-swing-shear-cut-to-length-line")
def ctl(p):
    # The old table was copied from a marketplace listing (brand, origin, "video inspection", colour).
    p["specTables"] = [table("""
        H Specification | CTL-1700
        Max. material width | 1700 mm (or to order)
        Material thickness | 0.5–4.5 mm (can be changed to order)
        Material | Low-carbon steel, aluminium, stainless steel and more
        Max. coil weight | 20 tonnes (can be changed to order)
        Line speed | Up to 30 m/min (or to order)
        Cutting speed | 1–30 m/min
        Cut length range | 0.2–8.0 m (or to order)
        Levelling accuracy | ±1.5 mm/m
        Shear type | Mechanical or hydraulic
        Control | PLC
        Operation | Operator station and hand control box
        Rated power | 50 kW
        Voltage | To suit your local supply
        Overall size (L × W × H) | 3500 × 12000 × 2500 mm
        Warranty | 2 years
    """)]


@fix("high-precision-lathe-machine-cdc-series")
def cdc(p):
    make_head(p["specTables"][0][0])
    edit(p, {"1–56/rich (66 kinds)": "1–56 TPI (66 kinds)", "8–56D.P (33 kinds)": "8–56 DP (33 kinds)",
             "Morse No. 5": "MT5", "4.0kw or 5.5kw or 7.5kw": "4, 5.5 or 7.5 kW", "38mm / 6mm": "Ø38 mm / 6 mm"})
    relabel(p, {"Center distance": "Distance between centres", "Spindle hole": "Spindle bore",
                "Spindle speeds (Number)": "Spindle speeds", "Metric threads range (Kinds)": "Metric threads",
                "Inch threads range (Kinds)": "Inch threads", "Module threads range (Kinds)": "Module threads",
                "Diametral threads range (Kinds)": "Diametral pitch threads",
                "Longitudinal feeds range (Kinds)": "Longitudinal feeds", "Cross feeds range (Kinds)": "Cross feeds",
                "Rapid travelling speed of carriage": "Carriage rapid speed",
                "Leadscrew size/diameter pitch": "Leadscrew diameter / pitch", "Compound rest travel": "Top slide travel",
                "Cross-section size of toolshank": "Tool shank size", "Taper of tailstock sleeve": "Tailstock quill taper",
                "Diameter of tailstock sleeve": "Tailstock quill diameter", "Travel of tailstock sleeve": "Tailstock quill travel"})


@fix("high-speed-press")
def high_speed_press(p):
    make_head(p["specTables"][0][0])
    edit(p, {"30 TON": "30 ton", "45 TON": "45 ton", "65 TON": "65 ton", ".1420 x 1100 x 2510": "1420 x 1100 x 2510",
             ".1750 x 1300 x 2630": "1750 x 1300 x 2630", "GB(JIS)Iclass": "GB / JIS class I"})
    relabel(p, {"Stroke Per Minute (S.P.M.)": "Strokes per minute", "Mold Motore (HP)": "Die height adjustment motor (HP)",
                "Presses Dimension (mm)": "Overall size (mm)", "Presses Precision": "Accuracy class"})


@fix("horizontal-metal-cutting-band-saw-machine-sh-225")
def sh_bandsaw(p):
    edit(p, {"22-37-57-77": "22, 37, 57, 77"})
    each_cell(p, lambda t: re.sub(r"^([\d.]+) HP/(\d+) RPM$", r"\1 HP, \2 rpm", t))
    relabel(p, {"Blade Speed Mtr/Min": "Blade speeds (m/min)", "Motor Power": "Motor",
                "Coolant Pump Power": "Coolant pump", "Over All Dimensions": "Overall size (m)"})


@fix("hydraulic-cnc-guillotine-shearing-machine")
def cnc_guillotine(p):
    rows = p["specTables"][0]
    rows[0:2] = table("H Model (thickness × width) | Cutting thickness (mm) | Cutting width (mm) | Cutting angle (°) | "
                      "Back gauge travel (mm) | Main motor (kW) | Weight (kg) | Length (mm) | Width (mm) | Height (mm)")
    body = []
    for r in rows[1:]:
        c = r["cells"]
        if c[0]["t"] == "10 x 2500" and c[2]["t"] == "3050":
            continue  # same data as the 10 × 3050 row below it
        if c[0]["t"] == "8 x 2500" and c[1]["t"] == "6":
            c[1]["t"] = "8"  # the 8 × 2500 model cuts 8 mm, as its name says
        c[0]["t"] = f"{c[1]['t']} × {c[2]['t']}"
        body.append(r)
    rows[1:] = body


@fix("hydraulic-control-hacksaw-machine")
def hacksaw(p):
    rows = p["specTables"][0]
    rows[0]["cells"][0]["t"] = "Model (size)"
    edit(p, {"half H.P.": "0.5 HP", "5 “": "5″", "5 ?\"": "5-1/2″"})
    r = row(p, "Weight (in qtl.)")
    for c in r["cells"][1:]:  # quintals -> kg
        c["t"] = str(round(float(c["t"]) * 100))
    relabel(p, {"Stroke": "Stroke length", "No. of Stroke per min": "Strokes per minute",
                "Electric Motor Required": "Motor", "R.P.M.": "Motor speed (rpm)", "Blade Size": "Blade length",
                "Capacity of Round Bar": "Round bar capacity", "Capacity of Square Bar": "Square bar capacity",
                "Weight (in qtl.)": "Weight (kg)", "Breadth": "Width"})


@fix("hydraulic-ironworker-machine")
def ironworker(p):
    edit(p, {"—": "–", "OTHER": "General"})
    relabel(p, {"Punch Capacity (Dia × Thickness)": "Punching capacity (Ø × thickness, mm)",
                "Throat Depth (S / SD)": "Throat depth, S / SD (mm)", "Max Stroke Length(mm)": "Max. stroke (mm)",
                "Cycles/Min (20 mm Stroke)": "Strokes per minute (20 mm stroke)",
                "Working Height up to Die": "Working height (mm)", "Working Height": "Working height (mm)",
                "At 45° Miter": "At 45° (mitre)", "Flat Bar Shear (W×T)": "Flat bar (W × T)",
                "Min Shear": "Min. shear (W × T)", "Blade Length": "Blade length (mm)",
                "Angle Flange Trim": "Angle flange trim (mm)", "Channel (H×B)": "Channel (H × B)",
                "I Beam Shear (H×B)": "I-beam (H × B)", "Rectangular Notcher (W×D×T)": "Rectangular notcher (W × D × T)",
                "V-Notcher(Side×Side×T)": "V-notcher (side × side × T)", "Electric Power (HP)": "Motor (HP)",
                "Net Weight (S / SD) (kg)": "Net weight, S / SD (kg)", "Gross Weight (kg)(S / SD)": "Gross weight, S / SD (kg)",
                "Machine Dimensions (L×W×H) (S / SD)": "Machine size, L × W × H, S / SD (mm)",
                "Packing Dimensions (L×W×H) (S / SD)": "Packing size, L × W × H, S / SD (mm)"})


@fix("hydraulic-pipe-bending-machine")
def pipe_bender(p):
    rows = p["specTables"][0]
    seen = set()
    keep = []
    for r in rows:
        label = r["cells"][0]["t"].lower()
        if not r["head"] and label in seen:
            continue  # "Lubrication System" and "Overall dimensions" were listed twice
        seen.add(label)
        keep.append(r)
    rows[:] = keep
    edit(p, {"SHSE – 32": "SHSE-32", "Mannual": "Manual", "5000 L X 3500 W X 1850 H mm approx": "Approx. 5000 × 3500 × 1850 mm",
             "Ø32 mm X 2 mm": "Ø32 × 2 mm", "Ø6 mm X 2 mm": "Ø6 × 2 mm", "3 meter": "3 m",
             "0 to 180 degrees": "0° to 180°", "Clock wise": "Clockwise", "3 nos.": "3", "with Servo Motor": "Servo motor",
             "Direct Acting Hydraulic Cylinder": "Direct-acting hydraulic cylinder", "FUZY / Scheneider": "Fuji / Schneider",
             "5 HP Approx": "Approx. 5 HP", "3 Phase AC 415 V ± 6%, 50hz ± 3% 4 wire": "3-phase AC, 415 V ± 6%, 50 Hz ± 3%, 4-wire"})
    relabel(p, {"Overall Dimensions": "Overall size (L × W × H)", "Max Tube Capacity": "Max. tube size (OD × wall)",
                "Min. Tube Capacity": "Min. tube size (OD × wall)", "Max. Centre Line Radius (in Term of D)": "Centre-line radius in terms of D",
                "Length Over Mandrel": "Length over mandrel", "Push/DBB (Y Axis)": "Push / DBB (Y-axis)",
                "Turn/POB (B Axis)": "Turn / POB (B-axis)",
                "Auxiliary Axes – Clamp, Pressure die, Pressure die assist, mendrel and chuck drives":
                    "Auxiliary axes (clamp, pressure die, pressure die assist, mandrel and chuck)",
                "PLC Systems": "PLC"})


# ------------------------------------------------------------------ 51–60
@fix("hydraulic-press-c-type")
def c_press(p):
    make_head(p["specTables"][0][0], "Capacity (ton)")
    relabel(p, {"STROKE LENGHT MAX.": "Max. stroke length", "NO.OF STROKE PER 1 INCH LENGHT": "Strokes per minute (1″ stroke)",
                "BED TO RAM DIST.": "Bed to ram distance", "HOLE IN RAM": "Ram hole diameter", "BED SIZE": "Bed size (mm)",
                "HP(MOTOR)": "Motor", "FLOOR TO BED": "Floor to bed (mm)", "OIL TANK (LITRE)": "Oil tank (litres)",
                "APPROX WEIGHT": "Approx. weight"})
    each_cell(p, lambda t: re.sub(r"^(\d+) APR\.?$", r"\1 (approx.)", t))


@fix("hydraulic-profile-bending-machine")
def profile_bending(p):
    sizes = ["6", "16", "30", "45", "75", "100", "140", "180", "260", "320", "400"]
    models = " | ".join(f"WYQ24-{s}" for s in sizes)
    p["specTables"][0] = table(f"""
        H Model | {models}
        Max. bending section modulus (cm³) | {" | ".join(sizes)}
        Bending speed (m/min) | 6<2> | 5<4> | 4<5>
        Yield strength of material | 250 MPa<11>
    """)
    rows = p["specTables"][1]
    for r in rows:
        if r["cells"] and not r["cells"][0]["t"].strip():
            del r["cells"][0]
    rows.insert(0, table(f"H Bending type | Size | {models}")[0])
    relabel(p, {"Angle Inner Bending": "Angle, leg in", "Angle Outer Bending": "Angle, leg out",
                "Channel Outer Bending": "Channel, flange out", "Channel Inner Bending": "Channel, flange in",
                "Plate Flat Bending": "Flat bar, the easy way", "Plate Vertical Bending": "Flat bar, on edge",
                "Tube Bending": "Round tube", "Rod Bending": "Round bar", "Square Bending": "Square tube"}, ti=1)
    edit(p, {"Max. section Dia.(mm)": "Max. section size (mm)", "Channel size (mm)": "Channel size (No.)"}, ti=1)


@fix("hydraulic-pyramid-3-roller-plate-bending-machine")
def pyramid(p):
    each_cell(p, lambda t: re.sub(r"^(W11H-\d+)\*(\d+)$", r"\1 × \2", t))
    edit(p, {"Max. thick (mm)": "Max. thickness (mm)", "Yield Limit (mpa)": "Yield strength (MPa)",
             "Max. Speed (m/min)": "Rolling speed (m/min)", "Min. Diameter (mm)": "Min. rolling diameter (mm)",
             "Top Roller (mm)": "Top roller diameter (mm)", "Bottom Roller (mm)": "Bottom roller diameter (mm)",
             "Main Motor (Kw)": "Main motor (kW)", "Hydra Motor (Kw)": "Hydraulic motor (kW)"})


@fix("hydraulic-radial-drill-machine-z3050x16-1")
def z3050(p):
    edit(p, {"Z3040x16/1": "Z3040X16/1", "Z3050x16/1": "Z3050X16/1"})
    relabel(p, {"Distance spindle axis to column generating line (mm)": "Spindle axis to column surface (mm)",
                "Spindle speeds range (r/min)": "Spindle speed range (rpm)", "Spindle speeds series": "Number of spindle speeds",
                "Range of Spindle feeds (r/min)": "Spindle feed range (mm/rev)", "Spindle feeds": "Number of spindle feeds",
                "Max. Distance spindle nose to working surface of base (mm)": "Spindle nose to base surface (mm)",
                "Dimension of worktable (mm)": "Box table size (mm)", "Dimension of base (mm)": "Base size (mm)",
                "Power of Main motor (KW)": "Main motor (kW)", "G.W/N.W (kg)": "Gross / net weight (kg)"})


@fix("hydraulic-radial-drill-machine-z3080x25-1")
def z3080(p):
    make_head(p["specTables"][0][0])
    drop(p, "Max. Drilling Diameter (mm)")  # repeats "Max. drilling capacity" above
    edit(p, {"Morse No.5": "MT5", "Morse No.6": "MT6"})
    relabel(p, {"Table Size (L*W*H)": "Box table size, L × W × H (mm)", "Dimensions of Box Table": "Box table working surface (mm)",
                "T-slot (No.)": "Box table T-slots (number)", "T-slot Distance (mm)": "Box table T-slot spacing (mm)",
                "Width of T-slot (mm)": "Box table T-slot width (mm)",
                "T-slot/Width/Distance (mm)": "Base T-slots: number / width / spacing (mm)",
                "Spindle head travel (horizontal) (mm)": "Spindle head horizontal travel (mm)",
                "Quill Travel (mm)": "Spindle travel (mm)", "Speed Range/Steps (rpm)": "Spindle speeds, rpm (steps)",
                "Max. Output Torque of Spindle (N.m)": "Max. spindle torque (N·m)",
                "Spindle Feed/Steps (mm/r/step)": "Spindle feeds, mm/rev (steps)", "Elevating Motor (kW)": "Arm lifting motor (kW)",
                "Clamping Type": "Clamping", "Overall Dimension (L*W*H) (mm)": "Overall size, L × W × H (mm)",
                "Package Dimension (L*W*H) (cm)": "Packing size, L × W × H (cm)"})


@fix("hydraulic-section-pipe-roll-bending-machine")
def hydraulic_rbm(p):
    del p["specTables"][1:]  # capacity chart lost its row labels; offered on request instead
    for r in p["specTables"][0]:
        del r["cells"][4:]  # the last two columns repeated HRBM40HV and HRBM50HV
    relabel(p, {"Dia. Of roller(mm)": "Roller shaft diameter (mm)", "Power": "Motor", "Spindle speed": "Roller speed",
                "Packing Size": "Packing size"})
    edit(p, {"9.3r/min": "9.3 rpm", "13r/min": "13 rpm", "1.5kw/2HP": "1.5 kW (2 HP)", "2.2kw/3HP": "2.2 kW (3 HP)",
             "490/586KGS": "490 / 586 kg", "515/647KGS": "515 / 647 kg", "720/920KGS": "720 / 920 kg"})


@fix("hydraulic-shearing-machine")
def jhvr(p):
    rows = p["specTables"][0]
    rows[0:3] = table("H Model | Cutting length (mm) | M.S. thickness at min. rake (mm) | M.S. thickness at max. rake (mm) | "
                      "S.S. thickness at min. rake (mm) | S.S. thickness at max. rake (mm) | Standard rake angle | "
                      "Variable rake angle | Strokes per minute (min. – max. rake) | Hold-downs | Motor (HP) | "
                      "Overall packing size (mm) | Approx. weight (kg)")
    for r in rows[1:]:
        c = r["cells"]
        if c[0]["t"] == "JHVR-19":  # the 4000 mm length was lost and the row shifted left
            del c[5]
            c.insert(1, {"t": "4000", "s": 1, "th": False})
    edit(p, {"2°’": "2°", "24 x12": "24–12", "20 – 11": "20–11", "4800 x 2350 x02600": "4800 x 2350 x 2600"})


@fix("hydraulic-swing-beam-shearing")
def swing_beam(p):
    rows = p["specTables"][0]
    rows[0:2] = table("H Model (thickness × length) | Cutting thickness (mm) | Cutting length (mm) | Cutting angle | "
                      "Material strength (MPa) | Strokes per minute | Main motor (kW) | Overall size, L × W × H (mm)")
    body, seen = [], set()
    for r in rows[1:]:
        c = r["cells"]
        key = tuple(x["t"] for x in c)
        if key in seen:
            continue  # 12 × 5000 was listed twice
        seen.add(key)
        m = re.match(r"^(\d+)\s*x\s*(\d+)$", c[0]["t"])
        if m and m.group(1) == "20":  # the 20 mm rows repeated "16" and "8000" from the row above
            c[1]["t"], c[2]["t"] = m.group(1), m.group(2)
        if c[0]["t"] == "8 x 2500" and c[1]["t"] == "6":
            pass  # the 6 mm, 2500 mm model was named "8 x 2500" by mistake; the label is rebuilt below
        c[0]["t"] = f"{c[1]['t']} × {c[2]['t']}"
        body.append(r)
    rows[1:] = body
    p["models"] = [r["cells"][0]["t"] for r in body]


@fix("indian-press-brake")
def jhpb(p):
    rows = p["specTables"][0]
    rows[0:3] = table("""
        H Model | Capacity (ton) | Table length (mm) | Bending capacity in mild steel, length × thickness (mm)<2> | Table width (mm) | Clear pass (mm) | Throat depth (mm) | Ram stroke (mm) | Open height (mm) | Motor (HP) | Ram speed (mm/s)<3> | Packing size (mm)<3> | Approx. weight (kg)
        H _ | _ | _ | Full length | Shorter length | _ | _ | _ | _ | _ | _ | Approach | Pressing | Return | Length | Width | Height | _
    """)
    body, seen = [], set()
    for r in rows[2:]:
        del r["cells"][18:]  # the JHPB-26 row also held the rows after it
        name = r["cells"][0]["t"]
        if name in seen:
            continue  # JHPB-30 was listed twice
        seen.add(name)
        body.append(r)
    rows[2:] = body
    edit(p, {"12030×6": "2030×6"})


@fix("jm-3-straightener-machine-series")
def jm3(p):
    each_cell(p, lambda t: t.replace("400W+750W", "400 W + 750 W").replace("400W+1.5KW", "400 W + 1.5 kW"))
    edit(p, {"Roller Diameter (Φ)": "Roller diameter (mm)", "Speed (M/min)": "Speed (m/min)", "Motor Power": "Motors",
             "Material Weight (kg)": "Coil weight (kg)", "Material ID (Φ)": "Coil ID (mm)", "Adjustment Method": "Roller adjustment"})


# ------------------------------------------------------------------ 61–72
@fix("kgs-hydraulic-surface-grinder-machine")
def kgs1224(p):
    p["specTables"] = [table("""
        H Specification | Unit | KGS1224SD | KGS1024SD
        Table working surface | mm | 300 × 600 (12″ × 24″) | 255 × 600 (10″ × 24″)
        Max. table travel | mm | 660 | 660
        Max. cross travel | mm | 340 | 280
        Table surface to spindle centre | mm | 520 | 535
        Max. table load | kg | 420 | 300
        T-slots (number × width) | mm | 1 × 14 | 1 × 14
        Table speed | m/min | 5–25 | 5–25
        Cross feed handwheel, 1 division | mm | 0.02 | 0.02
        Cross feed handwheel, 1 turn | mm | 5 | 5
        Automatic cross feed of saddle | mm | 0.5–12 | 0.5–12
        Power cross feed, 50 Hz | mm/min | 790 | 790
        Power cross feed, 60 Hz | mm/min | 950 | 950
        Grinding wheel size | mm | 355 × 40 × 127 | 200 × 25 × 32 (31.75)
        Spindle speed, 50 Hz | rpm | 1450 | 2850
        Spindle speed, 60 Hz | rpm | 1740 | 3420
        Vertical handwheel, 1 division | mm | 0.001 | 0.001
        Vertical handwheel, 1 turn | mm | 0.5 | 0.1
        Automatic down feed | mm | 0.001–1 | 0.001–1
        Power head feed | mm/min | 210 | 210
        Spindle motor | kW | 4 | 2.2
        Vertical motor | W | 90 | 90
        Hydraulic motor | kW | 1.5 | 1.5
        Dust collection motor | W | 550 | 550
        Coolant motor | W | 90 | 90
        Cross feed motor | W | 90 | 60
        Floor space | mm | 2600 × 2500 | 1900 × 2400
        Packing size | mm | 2150 × 1940 × 2195 | 2090 × 1680 × 2135
        Net weight | kg | 1910 | 1730
        Gross weight | kg | 2210 | 1980
    """)]


@fix("kgs-surface-grinder-machines-kgs620ahr-kgs620ahd")
def kgs620(p):
    p["specTables"] = []  # the old table was for the KGS1640 / KGS1632, not the KGS620 shown on this page


@fix("laser-cutting-machine")
def laser_cutting(p):
    p["specTables"] = [table("""
        H Specification | SLS-3015 / SLS-4020
        Working area | 1500 × 3000 mm (SLS-3015) / 2000 × 4000 mm (SLS-4020)
        Laser power | 500 / 750 / 1000 / 1500 / 3000 W fiber laser source
        Wavelength | 1064 nm
        Control system | CypCut
        Cutting speed | 0–35 m/min (depends on material and thickness)
        Cutting thickness | 0.5–16 mm (depends on material)
        Positioning accuracy | ±0.02 mm
        Repositioning accuracy | ±0.01 mm
        Total power | Up to 32 kW
        Power supply | Single-phase up to 1.5 kW; 3-phase 380 V, 50 Hz
        Cooling | Constant-temperature water chiller
        Servo motors and drives | Yaskawa (Japan) or equivalent
        Positioning aid | Red dot pointer
        File formats | AI, DXF, PLT
        Working temperature | 0–45 °C
    """)]


@fix("laser-marking-machine")
def laser_marking(p):
    edit(p, {"Laser Details": "Model", "Fiber Laser": "Fiber laser", "20 Watt": "20 W", "30 Watt": "30 W", "50 Watt": "50 W",
             "150 × 150 mm 200 × 200 mm 300 × 300 mm (Optional)": "150 × 150 / 200 × 200 / 300 × 300 mm (optional)",
             "Max. 10000 mm/s": "Up to 10000 mm/s", "100 – 300 Characters / Second": "100–300 characters per second",
             "230V (Single Phase)": "230 V, single-phase", "Air Cooling": "Air-cooled", "10 – 100%": "10–100%",
             "0 – 40 °C": "0–40 °C", "0.05 – 0.8 mm": "0.05–0.8 mm", "0.05 – 1.0 mm": "0.05–1.0 mm", "0.05 – 1.5 mm": "0.05–1.5 mm"})
    relabel(p, {"Power Tenability": "Power adjustment range", "Operating Power": "Power supply",
                "Character Marking Speed": "Text marking speed", "Graphic Formats": "File formats"})


@fix("laser-welding-machine")
def laser_welding(p):
    p["specTables"] = [table("""
        H How laser welding compares<3>
        H Point | TIG / MIG welding | Laser welding
        Operator | Needs a skilled welder; higher labour cost | Easy to learn; lower labour cost
        Speed | Slower | 3–5 times faster
        Heat-affected zone (HAZ) | Large | Small
        Distortion | High | Low
        Energy use | High (3-phase supply) | Low (single-phase supply)
        Before and after welding | Anti-spatter spray and K2 paste needed | Neat, clean weld
        Finishing | Grinding needed | No grinding needed
        Maintenance cost | High | Low
        Running cost | High | Low
    """)]


@fix("lathe-machine-c0636a")
def c0636a(p):
    p["specTables"] = [table("""
        H Model | C0636A (13″ swing) | C0636A (14″ swing)
        Max. swing over bed | 330 mm (13″) | 360 mm (14″)
        Max. swing in gap | 476 mm (18-3/4″) | 506 mm (19-7/8″)
        Max. swing over cross slide | 185 mm (7-1/4″) | 215 mm (8-1/2″)
        Bed width | 187 mm (7-3/8″)<2>
        Max. workpiece length | 750 mm (30″) or 1000 mm (40″)<2>
        Spindle nose | D1-4<2>
        Spindle bore | Ø38 mm (1-1/2″)<2>
        Spindle bore taper | MT5<2>
        Spindle speed steps | 8<2>
        Spindle speed range | 70–2000 rpm<2>
        Inch threads | 4–56 TPI (32 types)<2>
        Metric threads | 0.4–7 mm (32 types)<2>
        Diametral pitch threads | 8–120 DP (33 types)<2>
        Module threads | 0.2–3.5 (27 types)<2>
        Longitudinal feeds | 0.082–2.71 mm/rev (0.0032–0.1067″/rev)<2>
        Cross feeds | 0.022–0.933 mm/rev (0.00086–0.0367″/rev)<2>
        Max. tailstock quill travel | 95 mm (3-5/8″)<2>
        Tailstock quill taper | MT3<2>
        Motor | 1.5 kW (2 HP); 110 V or 220 V single-phase, or 220 V or 380 V 3-phase<2>
        Net / gross weight (1000 mm bed) | 495 / 595 kg<2>
    """)]


@fix("lathe-machine-gh1440k")
def gh1440k(p):
    rows = p["specTables"][0]
    rows[0] = table("H Item | Unit | GH-1440K")[0]
    for r in rows:
        if r["cells"][0]["s"] == 2:
            r["cells"][0]["s"] = 1
    ungroup(p, 3)
    i = next(k for k, r in enumerate(rows) if r["cells"][0]["t"].startswith("Overall dimensions"))
    rows.insert(i, table("Size and weight<3>")[0])
    edit(p, {"Φ210(8-1/5″)": "Ø210 (8-1/4″)", "260(10-1/5″)": "260 (10-1/4″)", "M.T.No.5": "MT5", "M.T.No.3": "MT3",
             "D 1-4": "D1-4", "Whit-worth threads": "Whitworth (inch) threads",
             "0.4-7.5(37kinds) 0.45-7.5(23kinds)": "0.4–7.5 (37 kinds) or 0.45–7.5 (23 kinds)",
             "4-56(28kinds) 4-112(40kinds)": "4–56 (28 kinds) or 4–112 (40 kinds)",
             "0.043-0.653(0.0012-0.0294″rev)": "0.043–0.653 (0.0012–0.0294″/rev)",
             "0.024-0.359(0.0004-0.0103″rev)": "0.024–0.359 (0.0004–0.0103″/rev)",
             "4mm or 8T.P.I": "4 mm or 8 TPI", "2.4Kw(3HP),3PH,4P,60Hz,230V": "2.4 kW (3 HP), 3-phase, 4-pole, 60 Hz, 230 V",
             "0.04(0.055HP)": "0.04 (0.055 HP)", "1250(2750 lbs)": "1250 (2750 lb)", "1380(3040 lbs)": "1380 (3040 lb)",
             "Threading & Feeding": "Threads and feeds"})
    for label, unit in (("Range of spindle speeds", "rpm"), ("Range of longitudinal feeds", "mm/rev"),
                        ("Range of cross feeds", "mm/rev"), ("Pitch threads of leadscrew", "–"), ("Power of main motor", "–")):
        row(p, label)["cells"][1]["t"] = unit
    relabel(p, {"Max. swing over slide": "Max. swing over cross slide", "Taper of spindle bore": "Spindle bore taper",
                "Diameter of spindle hole": "Spindle bore", "Metric pitch threads": "Metric threads",
                "Range of longitudinal feeds": "Longitudinal feeds", "Range of cross feeds": "Cross feeds",
                "Pitch threads of leadscrew": "Leadscrew pitch", "Taper hole of tailstock quill": "Tailstock quill taper",
                "Power of main motor": "Main motor", "Packing size of lathe (L×W×H)": "Packing size (L × W × H)"})


@fix("light-duty-skl-lathe-machine")
def skl(p):
    p["specTables"][0][0]["cells"][0]["t"] = "Model"
    each_cell(p, lambda t: re.sub(r"\((\d{2,4})\)$", r"(\1 mm)", t))
    # 29″ = 737 mm; the sizes go up in 9″ (229 mm) steps: 737, 965, 1194 mm. The old page said 705.
    each_cell(p, lambda t: t.replace("(705 mm)", "(737 mm)") if t.startswith("29") else t)
    each_cell(p, lambda t: t.replace("’", "′ ").replace("′ ″", "′").replace("′  ", "′ "))
    edit(p, {"Ø 1” x 6 TPI": "Ø1″ × 6 TPI", "M.5 to 6": "0.5–6 mm pitch", "2 TPI to 24 TPI": "2–24 TPI",
             "25 to 730 RPM": "25–730 rpm", "40 to 950 RPM": "40–950 rpm", "3 PH – 1 HP": "1 HP, 3-phase"})
    relabel(p, {"Admit Between Centre": "Distance between centres", "Height Of Centre": "Centre height",
                "threading Range M.M.": "Metric threads", "threading Range Inch": "Inch threads",
                "No. Of Spindle Speed": "Number of spindle speeds", "Range of Spindle Speed": "Spindle speed range",
                "Power Required": "Motor", "Lead Screw": "Leadscrew"})


@fix("manual-pipe-bending-machine")
def manual_pipe_bender(p):
    make_head(p["specTables"][0][0])
    edit(p, {"3/8″ 1″": "3/8″ to 1″", "-x-": "No",
             "Two Dolly Blocks with Pins and three Leg Stand": "Two dolly blocks with pins, and a three-leg stand",
             "Two Dolly Blocks with Pins and on Castor Wheels": "Two dolly blocks with pins, on castor wheels"})
    relabel(p, {"Pressure in Tons": "Pressure (ton)", "Formers of C Class Pipes": "Formers for C-class pipes"})


@fix("manual-slip-rolling-machine")
def slip_roll(p):
    edit(p, {"Max. Width (mm)": "Max. width (mm)", "Dia. of Roll (mm)": "Roller diameter (mm)",
             "Packing Dimension (cm)": "Packing size (cm)", "N.W/G.W (kg)": "Net / gross weight (kg)"})


@fix("mechanical-shearing")
def jus(p):
    each_cell(p, lambda t: re.sub(r"^JUS – (\d+)$", r"JUS-\1", t))
    each_cell(p, lambda t: re.sub(r"^([\d.]+)/([\d.]+)$", r"\1 / \2", t))
    edit(p, {"Cutting Capacity In M.S. (LXT)": "Cutting capacity in mild steel, L × T (mm)", "Front Gauge": "Front gauge (mm)",
             "Rear Gauge": "Back gauge (mm)", "Table (H x W)": "Table, H × W (mm)", "Blade (L x W x T)": "Blade, L × W × T (mm)",
             "Stroke Per Minute": "Strokes per minute", "Hold Down To Knife Edge": "Hold-down to knife edge (mm)",
             "Machine (L x W x H)": "Machine size, L × W × H (mm)", "Main Motor HP/KW": "Main motor (HP / kW)",
             "Approx. Weight Kgs.": "Approx. weight (kg)"})


@fix("mechanical-three-roller-rolling-machine")
def three_roller(p):
    edit(p, {"Max roll Thickness (mm)": "Max. thickness (mm)", "Max roll width (mm)": "Max. width (mm)",
             "Yield strength (Mpa)": "Yield strength (MPa)", "Roll speed (m/min)": "Rolling speed (m/min)",
             "Min roll dia (mm)": "Min. rolling diameter (mm)", "Upper roller dia (mm)": "Top roller diameter (mm)",
             "Down rollers dia (mm)": "Bottom roller diameter (mm)",
             "Bottom rollers distance (mm)": "Distance between bottom rollers (mm)", "Motor (kw)": "Motor (kW)",
             "Dimension (mm)": "Overall size (mm)"})


# ------------------------------------------------------------------ 73–83
@fix("medium-duty-lathe-machine")
def medium_duty(p):
    rows = p["specTables"][0]
    rows[0:2] = table("""
        H Type | Medium duty<3> | Extra heavy duty
        H Model | SKM-1 | SKM-2 | SKM-3 | SKEM-1
    """)
    each_cell(p, lambda t: re.sub(r"\((\d{2,4})\)$", r"(\1 mm)", t))
    each_cell(p, lambda t: t.replace("’.", "′ ").replace("’", "′ ").replace("′ ″", "′").replace("′  ", "′ "))
    edit(p, {"Ø 1” x 4 TPI": "Ø1″ × 4 TPI", "M-1 to 6": "1–6 mm pitch", "2 TPI to 24 TPI": "2–24 TPI",
             "40 to 950 RPM": "40–950 rpm", "3 PH – 1.5 HP": "1.5 HP, 3-phase"})
    relabel(p, {"Admit Between Centre": "Distance between centres", "Height Of Centre": "Centre height",
                "threading Range M.M.": "Metric threads", "threading Range Inch": "Inch threads",
                "No. of Spindle Speed": "Number of spindle speeds", "Range of Spindle Speed": "Spindle speed range",
                "Power Required": "Motor", "Lead Screw": "Leadscrew"})


@fix("metal-bench-lathe-machine")
def metal_bench_lathe(p):
    rows = p["specTables"][0]
    del rows[0:3]  # three title rows repeating a Chinese marketplace heading
    edit(p, {"1000/750": "750 or 1000", "MT No.5": "MT5", "MT No.3": "MT3", "70~2000r/min": "70–2000",
             "20~450or135~3000r.p.m": "20–450 or 135–3000", "34Nos.4-56 T.P.I": "34 pitches, 4–56 TPI",
             "26Nos.0.4-7M.P": "26 pitches, 0.4–7 mm",
             "32Nos.0.052-0.392mm/Rev": "32 feeds, 0.052–1.392 mm/rev",  # 1.392, as on the C0632E and CQ6230D pages
             "32Nos.0.014-0.380mm/Rev": "32 feeds, 0.014–0.380 mm/rev"})
    relabel(p, {"Length in gap(mm)": "Gap length (mm)", "Distance between two centers(mm)": "Distance between centres (mm)",
                "Spindle nose taper": "Spindle bore taper", "Spindle speed regulation steps": "Spindle speed steps",
                "Spindle speed(r/min)": "Spindle speed (rpm)", "Max. section of cutting tool(mm)": "Max. tool size (mm)",
                "thread pitch (Imperial)": "Inch threads", "thread pitch (metric)": "Metric threads",
                "Longitudinal feed (metric)": "Longitudinal feeds", "Cross feed (metric)": "Cross feeds",
                "Quill diameter(mm)": "Tailstock quill diameter (mm)", "Quill travel(mm)": "Tailstock quill travel (mm)",
                "Quill taper": "Tailstock quill taper", "Main motor(kw)": "Main motor (kW)"})


@fix("metal-turning-machine")
def metal_turning(p):
    p["specTables"] = [table("""
        H Model | CS6250 | CS6266 | CQ6280
        Capacity<4>
        Max. swing over bed | Ø500 mm | Ø660 mm | Ø800 mm
        Max. swing over cross slide | Ø300 mm | Ø420 mm | Ø560 mm
        Distance between centres | 1000 / 1500 / 2000 / 3000 / 4000 mm<3>
        Max. swing over gap | Ø710 mm (28″) | Ø870 mm (34″) | Ø1010 mm (40″)
        Effective gap length | 230 mm (9″)<3>
        Bed width | 405 mm<3>
        Headstock<4>
        Spindle bore | Ø105 mm (or Ø80 mm)<3>
        Spindle nose | D6<3>
        Spindle taper | Ø113 mm, 1:20<3>
        Spindle speeds | 12 steps, 36–1600 rpm, or 12 steps, 30–1400 rpm<3>
        Threads and feeds<4>
        Metric threads | 1–14 mm (22 kinds)<3>
        Inch threads | 2–28 TPI (25 kinds)<3>
        Module threads | 0.5–7 mm (18 kinds)<3>
        Diametral pitch threads | 4–56 DP (24 kinds)<3>
        Longitudinal feeds | 0.063–2.52 mm/rev<3>
        Cross feeds | 0.027–1.07 mm/rev<3>
        Leadscrew | Ø40 mm, pitch 12 mm or 2 TPI<3>
        Carriage<4>
        Cross slide travel | 360 mm (14-3/16″)<3>
        Top slide travel | 145 mm (5-3/4″)<3>
        Tool shank size | 25 × 25 mm (1″ × 1″)<3>
        Tailstock<4>
        Tailstock quill taper | MT5<3>
        Tailstock quill diameter | Ø75 mm (2-61/64″)<3>
        Tailstock quill travel | 150 mm (5-29/32″)<3>
        Motor<4>
        Main motor | 5.5 kW or 7.5 kW<3>
        Packing size (L × W × H) for each centre distance<4>
        1000 mm | 2700 × 1150 × 1800 mm<3>
        1500 mm | 3200 × 1150 × 1800 mm<3>
        2000 mm | 3700 × 1150 × 1800 mm<3>
        3000 mm | 4700 × 1150 × 1800 mm<3>
        4000 mm | 5700 × 1150 × 1800 mm<3>
        Weight<4>
        Net weight, shortest to longest bed (kg) | 2100 / 2300 / 2500 / 2900 | 2200 / 2400 / 2600 / 3000 / 3500 | 2400 / 2600 / 2800 / 3200 / 3700
    """)]


@fix("milling-machine-x6436w-and-x6436")
def x6436(p):
    edit(p, {"7:24 ISO50 (H) 7:24 ISO50 (V)": "7:24 ISO 50 (horizontal and vertical)", "r.p.m": "rpm", "Kw": "kW",
             "N.m": "N·m", "30~750/20~500/15~375": "30–750 / 20–500 / 15–375",
             "12 steps 60-1750 (V) 12 steps 60-1800 (H)": "Vertical: 12 steps, 60–1750; horizontal: 12 steps, 60–1800",
             "5.5 (H) 4 (V)": "5.5 (horizontal), 4 (vertical)", "750/320/460": "750 / 320 / 460",
             "1300/320/450": "1300 / 320 / 450", "3/18/80": "3 / 18 / 80"})
    relabel(p, {"Table feed(X/Y/Z)": "Table feed (X / Y / Z)", "Table travel (X/Y/Z)": "Table travel (X / Y / Z)",
                "Distance between spindle nose and table surface": "Vertical spindle nose to table",
                "Distance between horizontal nose and table surface": "Horizontal spindle axis to table",
                "Distance between spindle axis and arm surface": "Horizontal spindle axis to arm",
                "T-slots(NO./width/pitch)": "T-slots (number / width / spacing)",
                "3 to feed Ac servo motor torque": "Feed servo motor torque (each of 3 axes)"})


@fix("motorised-beading-machine")
def motorised_beading(p):
    # The old table was the slip rolling machine's (ESR models); these are the motorised beading models.
    p["specTables"] = [table("""
        H Model | Roller length (mm) | Max. sheet thickness | Throat depth | Roller speed | Motor | Size (cm)
        ETB-12 | 140 | 1.2 mm | 200 mm | 32 rpm | 0.75 kW | 100 × 45 × 135
        ETB-25 | 280 | 2.5 mm | 280 mm | 20 rpm | 1.5 kW | 147 × 58 × 132
        ETB-40 | 300 | 4 mm | 300 mm | 15.3 rpm | 2.2 kW | 155 × 51 × 118
    """)]


@fix("motorised-ironworker-machine")
def rmt(p):
    for r in p["specTables"][0]:
        c = r["cells"]
        c[2], c[3] = c[3], c[2]  # smallest to largest: 8B, 10B, 12B
    each_cell(p, lambda t: re.sub(r"^RMT – (\d+B)$", r"RMT-\1", t))
    edit(p, {"Model No.": "Model", "30 Strokes / Min.": "30 per minute", "2.2 Kw, 440V, 50Hz": "2.2 kW, 440 V, 50 Hz",
             "4 Kw, 440V, 50Hz": "4 kW, 440 V, 50 Hz", "3 Kw, 440V, 50Hz": "3 kW, 440 V, 50 Hz",
             "L900 x W600 x H1100 mm": "900 × 600 × 1100 mm", "L1200 x W750 x H1600 mm": "1200 × 750 × 1600 mm",
             "L1000 x W600 x H1200 mm": "1000 × 600 × 1200 mm"})
    relabel(p, {"Cutter Travel": "Cutter stroke", "Cutter Speed": "Cutter strokes", "Motor Power": "Motor",
                "Machine Dimension": "Machine size (L × W × H)"})


@fix("motorised-slip-rolling-machine")
def esr(p):
    r = next(r for r in p["specTables"][0] if r["cells"][0]["t"] == "ESR-2020×3.5")
    r["cells"][4]["t"] = "–"  # "40 kW" cannot be right for this size (the others use 1.5–3 kW)
    edit(p, {"Max. Thickness (mm)": "Max. thickness (mm)", "Max. Width (mm)": "Max. width (mm)",
             "Dia. of roll (mm)": "Roller diameter (mm)", "Motor Power (kW)": "Motor (kW)",
             "Packing Size (cm)": "Packing size (cm)", "N.W/G.W (kg)": "Net / gross weight (kg)"})


@fix("motorized-twin-decoiler-re-coiler")
def twin_decoiler(p):
    edit(p, {"Light Series PC 500 MTD": "Light series – PC 500 MTD", "Heavy Series PC 1000 MTD": "Heavy series – PC 1000 MTD",
             "500 x 2 Kgs.": "500 kg × 2", "1000 x 2 Kgs.": "1000 kg × 2",
             "12 – 15 Meter / Min. (As per requirement)": "12–15 m/min (or as needed)",
             "VIA Low Voltage Antenna sensor / Limit arm type sensor": "Low-voltage antenna sensor or limit-arm sensor",
             "150-400 / 250-500 mm": "150–400 or 250–500 mm", "330-460 / 380-510 mm": "330–460 or 380–510 mm",
             "800 / 1200 mm": "800 or 1200 mm"})
    relabel(p, {"Coil Outer Diameter": "Max. coil OD", "Speed of line": "Line speed"})


@fix("nc-press-brake")
def nc_press_brake(p):
    edit(p, {"160/6000": "160T/6000", "Model(AC/MB7)": "Model"})
    relabel(p, {"Bending Capacity (KN)": "Bending force (kN)", "Between Columns (mm)": "Distance between columns (mm)",
                "Slide Stroke (mm)": "Ram stroke (mm)", "SPM (min⁻¹)": "Strokes per minute",
                "Outline Size (L×W×H)(mm)": "Overall size, L × W × H (mm)", "Outline Size (L×W×H, mm)": "Overall size, L × W × H (mm)"})


@fix("ncf-servo-roll-feeder")
def ncf(p):
    # The old tables had one row per series plus a block of shared data whose labels had slipped one row.
    p["specTables"] = [table("""
        H Series | Material thickness (mm) | Models (number = max. width in mm)
        A | 0.2–2.2 | NCF-100A, 200A, 300A, 400A, 500A, 600A, 700A, 800A, 1000A, 1300A, 1500A, 1600A
        B | 0.2–3.2 | NCF-100B, 200B, 300B, 400B, 500B, 600B, 700B, 800B, 1000B, 1300B, 1500B, 1600B
        C | 0.3–4.5 | NCF-200C, 300C, 400C, 500C, 600C, 700C, 800C, 1000C, 1300C, 1500C, 1600C
        D | 1.0–6.0 | NCF-200D, 300D, 400D, 500D, 600D, 700D, 800D, 1000D, 1300D, 1500D, 1600D
    """), table("""
        H Specification | All models
        Max. feed length | 9999 mm
        Max. feed speed | 20 m/min
        Roller release | Mechanical or pneumatic
        Servo motor | Yaskawa (Japan)
        PLC | Mitsubishi
        Low-voltage electrical parts | Schneider
        Touch screen (HMI) | Weinview (Taiwan)
        Screen language | Chinese or English (your local language on request)
        Power supply | 3-phase 380 V, 50 Hz (or to suit your local supply)
    """)]


@fix("nchw2a-3-in-1-decoiler-straightener-feeder")
def nchw2a(p):
    edit(p, {"上5/下4 / Upper5/Lower4 上6/下5 / Upper6/Lower5": "Upper 5 / lower 4, or upper 6 / lower 5",
             "AC5.0": "5.0", "AC7.0": "7.0", "AC7.0/AC11.0": "7.0 / 11.0", "AC11.0": "11.0",
             "380V/50HZ /3Phase380V/50HZ/As customer request": "3-phase 380 V, 50 Hz (or to suit your supply)",
             "Electric Adjustment": "Electric", "Straightener Performance": "Max. strip width (mm) for each thickness",
             "Model & Material Thickness (mm)": "Thickness (mm)", "0~9999.9": "0–9999.9",
             "Coil O.D (mm)": "Coil OD (mm)", "Coil I.D (mm)": "Coil ID (mm)", "508/610": "508 or 610"})
    relabel(p, {"Coil Weight MAX (kg)": "Max. coil weight (kg)", "Straightening Roller": "Straightening rollers",
                "Straightening Diameter (mm)": "Straightening roller diameter (mm)", "Feed Roller": "Feed roller pairs",
                "Main Motor": "Main servo motor (kW, AC)", "Feeding line height adjust method": "Feed line height adjustment"})


# ------------------------------------------------------------------ 84–98
@fix("nirav-c-type-power-press", "nirav-pillar-type-power-press", "nirav-ungeared-power-press")
def nirav_press(p):
    # Rows for the "A" and "P" versions lost their shared label; the "A/P" column is folded into the label.
    rows = p["specTables"][0]
    groups = {"BED SIZE IN INCHES": "Bed size (in)", "WEIGHT": "Weight"}
    out, group = [], None
    for r in rows:
        c = r["cells"]
        t0 = c[0]["t"].strip()
        if t0 == "WITHOUT MOTOR STAND":
            continue  # shown as a note under the table
        if t0 == "P" and group:
            c[0]["t"] = f"{group} – P"
        else:
            group = groups.get(t0)
            if group and not any(x["t"].strip() for x in c[2:]):
                continue  # the pillar page has no "A" sizes
            del c[1]
            if group:
                c[0]["t"] = f"{group} – A"
        out.append(r)
    rows[:] = out
    rows[0]["cells"][0]["t"] = "Model"
    has_a = any(r["cells"][0]["t"].endswith("– A") for r in rows)
    for r in rows:  # the pillar page lists only "P" sizes, so P = pillar type
        t = r["cells"][0]["t"]
        if t.endswith("– P"):
            r["cells"][0]["t"] = t.replace(" – P", " – P (pillar type)") if has_a else t.replace(" – P", "")
    edit(p, {"3′": "3″", "34′": "34″", "44′": "44″"})
    relabel(p, {"CAPACITY IN TONNAGE": "Capacity", "BED TO RAM": "Bed to ram", "MAIN SHAFT": "Main shaft diameter",
                "WHEEL": "Flywheel diameter", "PUNCH BORE": "Punch bore", "TOTAL HEIGHT": "Total height"})


@fix("olympic-brand-slotting-machine")
def olympic(p):
    edit(p, {"SPECIFICATION OF MACHINE": "Model", "MODEL-1": "Model 1", "MODEL-2": "Model 2", "MODEL-3": "Model 3",
             "10 TO 150 MM": "10–150 mm", "10 TO 250 MM": "10–250 mm", "10 TO 300 MM": "10–300 mm",
             "3 SPEED": "3 speeds", "LONGITUDINAL MOVEMENT": "Longitudinal travel", "CROSS MOVEMENT": "Cross travel",
             "SPEED ADJUSTMENT": "Speeds", "ELECTRIC MOTOR": "Motor"})


@fix("pan-box-brake-machine")
def pan_box(p):
    each_cell(p, lambda t: re.sub(r"^(W[\d.]+) x (\d+A?)$", r"\1 × \2", t))
    relabel(p, {"Packing Dimension": "Packing size"})


SPOT_LABELS = {
    "Rating @ 50% Duty Cycle (KVA)": "Rating at 50% duty cycle (kVA)",
    "Max. Available Short Circuit Current (KA)": "Max. short-circuit current (kA)",
    "Nominal Electrode Force – Approx. (kgf)": "Electrode force, approx. (kgf)",
    "Electrode Stroke Max. (mm)": "Max. electrode stroke (mm)", "Phases (nos.)": "Phases",
    "Mains Supply Cable Size (Copper mm²)": "Copper supply cable size (mm²)",
    "Mains Disconnection Switch (A)": "Mains isolator switch (A)", "Delayed Action Fuse (A)": "Delayed-action fuse (A)",
    "Water at Max. Temperature of 30°C (Liters/min)": "Cooling water at up to 30 °C (litres/min)",
}


@fix("pedal-operated-spot-machine", "pneumatic-spot-welding-machine")
def spot_welders(p):
    rows = p["specTables"][0]
    names = [c["t"] for c in rows[1]["cells"]]
    r = row(p, "Rating @ 50% Duty Cycle (KVA)")
    for i, n in enumerate(names):  # SP-40 and SP-50 were listed as 30 kVA; the model number is the rating
        m = re.match(r"^SP-(40|50)P?$", n)
        if m:
            r["cells"][i]["t"] = m.group(1)
    relabel(p, SPOT_LABELS)
    edit(p, {"Table of Sheet Metal Spot Welding Application": "Spot welding of sheet metal", "100-75": "75–100",
             "By means of 3–6 Position Off-Load Tap Switch or Through Controller Phase Shift Method":
                 "3–6 position off-load tap switch, or phase-shift control"})


@fix("pedal-shearing")
def pedal_shear(p):
    del p["specTables"][1:]  # the 6″ × 6″ × 9.5″ row is the V-notching machine, which has its own page
    p["specTables"][0][0] = table("H Cutting length | Bed length | Bed width | Max. thickness (mild steel) | "
                                  "Blade size (mm) | Floor to top of bed | Weight")[0]
    edit(p, {"1181mm 44″": "1118mm 44″"})  # 44″ = 1118 mm; the old page swapped two digits
    each_cell(p, lambda t: re.sub(r"^(\d+)mm (\d+″)$", r"\1 mm (\2)", t))


@fix("pillar-drilling-machine")
def pillar_drill(p):
    edit(p, {"40-355": "40/355", "25/250HD": "25/250 HD", "25/250MD": "25/250 MD", "25/230LD": "25/230 LD",
             "370 Round": "Ø370 (round)"})
    each_cell(p, lambda t: re.sub(r"^(\d+) to (\d+)$", r"\1–\2", t))
    each_cell(p, lambda t: re.sub(r"^([\d.]+) HP / (\d+) RPM$", r"\1 HP, \2 rpm", t))
    relabel(p, {"Drilling (C.I.)": "Drilling in cast iron (mm)", "Drilling (M.S.)": "Drilling in mild steel (mm)",
                "Tapping Capacity": "Tapping capacity (mm)", "Taper Spindle": "Spindle taper",
                "Quill Movement (mm)": "Quill travel (mm)", "No. Range of Spindle": "Number of spindle speeds",
                "Spindle Speed Min/Max (RPM)": "Spindle speed range (rpm)",
                "Distance Spindle Centre to Column Face (mm)": "Spindle centre to column face (mm)",
                "Max Distance Spindle to Base Plate (mm)": "Max. spindle to base plate (mm)",
                "Max Distance Spindle to Work Table (mm)": "Max. spindle to work table (mm)",
                "Table Diameter (mm)": "Table size (mm)", "Base Plate (mm)": "Base plate size (mm)",
                "No. of ‘T’ Slots": "Number of T-slots", "Drilling Motor": "Motor", "Approx. Weight (kgs)": "Approx. weight (kg)"})


@fix("pitch-control-tapping-machines-dm-series")
def dm_tapping(p):
    rows = p["specTables"][0]
    for i, r in enumerate(rows):
        if r["cells"][0]["t"] == "Spindle Speed Range – ( I Speed )":
            extra = rows[i + 1]["cells"]
            for j, c in enumerate(extra[1:], 1):
                if c["t"].strip():  # a second speed range for one model sat on its own unlabelled row
                    r["cells"][j]["t"] += " or " + c["t"]
            del rows[i + 1]
            break
    drop_empty(p)
    each_cell(p, lambda t: re.sub(r"^(\d+)-(\d+)-(\d+)-(\d+)$", r"\1, \2, \3, \4", t))
    each_cell(p, lambda t: re.sub(r"^(\d+)-(\d+)-(\d+)-(\d+) or (\d+)-(\d+)-(\d+)-(\d+)$",
                                  r"\1, \2, \3, \4 or \5, \6, \7, \8", t))
    each_cell(p, lambda t: re.sub(r"M (\d+)", r"M\1", t))
    edit(p, {"JT-1(Male)": "JT1 (male)", "MT-1 (Female)": "MT1 (female)", "0.37/ 0.5": "0.37 / 0.5",
             "1000 (Rev.)": "1000 (reversible)", "415V,3Ph,50Hz": "415 V, 3-phase, 50 Hz",
             "220V,1Ph,50Hz": "220 V, 1-phase, 50 Hz", "Lead Screw": "Leadscrew", "V Belt": "V-belt"})
    relabel(p, {"Model No.": "Model",
                "Drilling Capacity(steel( 60kg./sq.mm)/cast Iron)": "Drilling capacity, steel (60 kg/mm²) / cast iron (mm)",
                "Tapping capacity(steel(60kg./sq.mm)/cast Iron)": "Tapping capacity, steel (60 kg/mm²) / cast iron",
                "Minimum size of Drilling – Tapping Operation": "Smallest tap size",
                "Spindle Nose Taper (normal) ( T )": "Spindle nose taper", "Spindle Stroke ( S )": "Spindle stroke (mm)",
                "Spindle Speeds": "Number of spindle speeds", "Spindle Speed Range – ( I Speed )": "Spindle speeds (rpm)",
                "Spindle Axis to column Face ( throat ) ( A )": "Throat, spindle axis to column face (mm)",
                "Spindle Axis to column Axis": "Spindle axis to column axis (mm)",
                "Spindle Nose to Base Plate (min./ max) ( C )": "Spindle nose to base plate, min. / max. (mm)",
                "Cloumn Diameter (O.D.) ( D )": "Column diameter (mm)",
                "Clamping Area on Base Plate ( Q x R )": "Clamping area on base plate (mm)",
                "T Slots on Base Plate (Size / Pitch / Nos.)": "Base plate T-slots: size / spacing / number",
                "Motor( 3 Ph ) (KW / HP)": "Motor, 3-phase (kW / HP)", "Motor RPM": "Motor speed (rpm)",
                "Overall size of Base Plate ( W x L1 x H1 )": "Base plate size, W × L × H (mm)",
                "Overall size of Machine ( W x L x H )": "Machine size, W × L × H (mm)",
                "Machine Weight in Kgs.": "Machine weight (kg)"})


@fix("pneumatic-cross-shaft")
def cross_shaft(p):
    rows = p["specTables"][0]
    models = rows[1]["cells"]
    out = [{"head": True, "cells": [{"t": "Model", "s": 2, "th": True}] + [dict(c, th=True) for c in models]}]
    group, unit = "", ""
    for r in rows[2:]:
        c = r["cells"]
        total = sum(x["s"] for x in c)
        if c[0]["t"] == "Optional":
            out.append(table("Optional pneumatic die cushion<21>")[0])
            continue
        if total == 22 and c[0]["s"] == 3:  # Type
            c[0]["s"] = 2
        elif total == 22 and c[0]["s"] == 2:  # label spans the sub-label column
            c[0]["s"] = 1
            group, unit = "", c[1]["t"]
        elif total == 22:  # group | sub-label | unit
            group, unit = c[0]["t"], c[2]["t"]
            c[1]["t"] = f"{group} – {c[1]['t']}"
            del c[0]
        elif total == 21:  # sub-label | unit (group cell lost)
            unit = c[1]["t"]
            c[0]["t"] = f"{group} – {c[0]['t']}"
        elif total == 20:  # sub-label only (group and unit lost)
            c[0]["t"] = f"{group} – {c[0]['t']}"
            c.insert(1, {"t": unit, "s": 1, "th": False})
        c[0]["th"] = True
        out.append(r)
    rows[:] = out
    each_cell(p, lambda t: re.sub(r"\s*\((?:[A-Z]{1,2})(?:X[A-Z]{1,2})*\)>?$", "", t))  # drawing letters
    each_cell(p, lambda t: re.sub(r"^(\d+) ?Tons$", r"\1", t).replace(">", ""))  # unit column says "ton"
    edit(p, {"tf": "ton", "SPM": "per min", "HPXP": "HP × poles",
             "Stork length – Fixed(K)": "Stroke length, fixed", "Stork length – Variable(K)": "Stroke length, variable",
             "Speed – Fixed": "Strokes per minute, fixed speed", "Speed – Variable": "Strokes per minute, variable speed",
             "Main Motor – Fixed": "Main motor, fixed speed", "Main Motor – Variable": "Main motor, variable speed",
             "Floorto Bolster": "Floor to bolster", "Upright Distance": "Distance between uprights",
             "Overall Space": "Overall size", "Bolster Area": "Bolster area", "Slide Area": "Slide area",
             "Pneumatic Die Cushion – Tonnage": "Die cushion capacity", "Pneumatic Die Cushion – Stroke": "Die cushion stroke",
             "Pneumatic Die Cushion – Pad Area": "Die cushion pad area"})


@fix("heavy-duty-bus-bar-copy")
def portable_busbar(p):
    make_head(p["specTables"][0][0])
    edit(p, {"35Ton": "35 ton", "20Ton": "20 ton", "200mm Width, Cu / AL thickness 3–12mm": "Up to 200 mm wide; copper or aluminium, 3–12 mm thick",
             "7 / 9 / 10.5 / 13.8 / 17 / 20.5mm": "Ø7, 9, 10.5, 13.8, 17 and 20.5 mm", "100cm × 78cm × 133cm": "100 × 78 × 133 cm",
             "220V/380V": "220 V / 380 V"})
    relabel(p, {"Item No.": "Model", "Input voltage/control voltage": "Input voltage / control voltage",
                "Rating working oil pressure": "Rated oil pressure", "Output Cutting Force": "Cutting force",
                "Output Punching Force": "Punching force", "Output Bending Force": "Bending force",
                "Cutting Max": "Max. cutting size", "Punching Max": "Max. punching size", "Bending Max": "Max. bending size",
                "throat Depth Of Punching": "Punching throat depth", "Punching Dies": "Punching dies", "Package size": "Packing size"})


@fix("pr-servo-electric-tapping-machine-t1-t2")
def pr_servo(p):
    for ti, title in enumerate(["T1 series (PR-E201 to PR-E701)", "T2 series, 600 W (PR-E201S to PR-E701S)",
                                "T2 series, 1200 W (PR-E201S to PR-E701S)", "T2 extra heavy duty (PR-E201B to PR-E601B)"]):
        cell = p["specTables"][ti][0]["cells"][0]
        cell["t"] = title
        cell["s"] = len(p["specTables"][ti][1]["cells"])  # span the real number of columns
    edit(p, {"Technical Data": "Model"})
    relabel(p, {"Tap holes size": "Tap size range", "Speed max per min": "Max. speed (rpm)",
                "Quick change chuck No.": "Quick-change chuck size", "Reducer No.": "Gear reducer ratio",
                "Weight approx.": "Approx. weight", "Motor power": "Motor"})


@fix("projection-welding-machine")
def projection_welding(p):
    rows = p["specTables"][0]
    out, block = [], ""
    for r in rows:
        c = r["cells"]
        t0 = c[0]["t"]
        if r["head"] and t0 == "Model" and any(x["cells"][0]["t"] == "Model" for x in out if x["head"]):
            continue  # the model row was repeated above each block
        if len(c) == 1 and not r["head"]:
            continue  # "(bar)" row with no values
        if t0.startswith("Welding Range (Thickness)"):
            block = "inches" if "inches" in t0 else "mm"
            out.append(table(f"Welding range – sheet thickness ({block})<12>")[0])
            del c[0]
            t0 = c[0]["t"]
        if t0.startswith("Mild Steel Sheet") or t0.startswith("Stainless Steel Sheet"):
            metal = "Mild steel" if t0.startswith("Mild") else "Stainless steel"
            del c[0]
            c[0]["t"] = f"{metal}, max. (2 × {block})"
        elif t0 == "Mln.2xmm":
            prev = out[-1]["cells"][0]["t"]
            c[0]["t"] = prev.replace("max.", "min.")
        if c[0]["s"] == 3:  # the label spanned 3 columns; values keep their spans
            c[0]["s"] = 1
        for x in c:
            if x["s"] == 14:
                x["s"] = 12
        c[0]["th"] = True
        out.append(r)
    rows[:] = out
    each_cell(p, lambda t: re.sub(r"(\d)\s?·\s?(\d)", r"\1–\2", t))
    each_cell(p, lambda t: re.sub(r"^(\d) (\d+)/(\d+)\"$", r"\1-\2/\3″", t))
    cyl = row(p, "Pneumatic Air Cylinder Size Diameter (inches)")["cells"]
    cyl[8]["t"], cyl[9]["t"] = "3.94″", "3.94″"  # 100 mm; the old page repeated the 88 mm value
    cyl[11]["t"] = "5.91″"  # 150 mm
    row(p, "Pneumatic Air Cylinder Size Diameter (fraction Inches)")["cells"][11]["t"] = "5-29/32″"
    edit(p, {"Table – Sheet Metal Spot / Projection Welding Application": "Spot and projection welding of sheet metal",
             "By means of 3-6 Position Off-Load Tap Switch or Through Controller Phase Shift Method":
                 "3–6 position off-load tap switch, or phase-shift control"})
    relabel(p, {"Rating @ 50% Duty Cycle (KVA)": "Rating at 50% duty cycle (kVA)",
                "Welding Range: S.S.lM.S. Weld Nuts and Weld Bolts (M) Welded on Sheet With Thickness Range: 1mm-4mm":
                    "Weld nuts and bolts, stainless or mild steel (on 1–4 mm sheet)",
                "Max. Available Short Circuit Current (Amps)": "Max. short-circuit current (A)",
                "Cooling for Arms & Electrodes": "Cooling of arms and electrodes",
                "Pneumatic Air Cylinder size Diameter (mm)": "Air cylinder diameter (mm)",
                "Pneumatic Air Cylinder Size Diameter (inches)": "Air cylinder diameter (in)",
                "Pneumatic Air Cylinder Size Diameter (fraction Inches)": "Air cylinder diameter (in, fraction)",
                "Electrode Stroke Max. (mm)": "Max. electrode stroke (mm)",
                "Compressed Air Line Pressure Approximate – (kg/cm2)": "Air line pressure, approx. (kg/cm²)",
                "Compressed Air Line Pressure Approximate· (psi)": "Air line pressure, approx. (psi)",
                "Resultant Nominal Electrode Force· Approximate – (kgf)": "Electrode force, approx. (kgf)",
                "Resultant Nominal Electrode Force· Approximate – (Ibf)": "Electrode force, approx. (lbf)",
                "Resultant Nominal Electrode Force· Approximate· (daN)": "Electrode force, approx. (daN)",
                "Mains Supply Cable Size (Copper mm²)": "Copper supply cable size (mm²)",
                "Mains Disconnection Switch (A)": "Mains isolator switch (A)",
                "Water at Max. Temp. 30°C (Liters / min)": "Cooling water at up to 30 °C (litres/min)"})


# ------------------------------------------------------------------ 99–114
@fix("radial-drill-machine-zq3040x10-1")
def zq3040(p):
    rows = p["specTables"][0]
    rows[0] = table("H Model | Z3032X8/1 | Z3040X8/1 | ZQ3040X10/1")[0]
    cap = row(p, "Max. Drilling capacity (mm)")  # one cell had covered both 8/1 models
    cap["cells"][1:] = [{"t": "32", "s": 1, "th": False}, {"t": "40", "s": 1, "th": False}, {"t": "40", "s": 1, "th": False}]
    relabel(p, {"Max. Drilling capacity (mm)": "Max. drilling capacity (mm)",
                "Distance spindle axis to column generating line (mm)": "Spindle axis to column surface (mm)",
                "Diameter of column (mm)": "Column diameter (mm)", "Spindle speeds range (r/min)": "Spindle speed range (rpm)",
                "Spindle speeds series": "Number of spindle speeds", "Range of Spindle feeds (r/min)": "Spindle feed range (mm/rev)",
                "MSpindle Spindle feeds": "Number of spindle feeds",
                "Max. Distance spindle nose to working surface of base (mm)": "Spindle nose to base surface (mm)",
                "Dimension of worktable (mm)": "Work table size (mm)", "Dimension of base (mm)": "Base size (mm)",
                "Power of Main motor (kW)": "Main motor (kW)", "G.W/N.W (kg)": "Gross / net weight (kg)",
                "Packing dimension (cm)": "Packing size (cm)"})
    edit(p, {"1425/1200": "1425 / 1200", "1425/1230": "1425 / 1230"})


@fix("radial-drilling-machine")
def radial_drilling(p):
    rows = p["specTables"][0]
    rows[0] = table("H Model | 25/650 | 40/900")[0]
    out = []
    for r in rows:
        t = r["cells"][0]["t"]
        if t == "Weight (Kgs.)":
            continue
        if t == "Approximate":
            r["cells"][0]["t"] = "Approx. weight"
        out.append(r)
    rows[:] = out
    relabel(p, {"Machine Capacity": "Capacity (mm)", "Drilling Head": "Drilling head", "Working Range": "Working range (mm)",
                "Base Plate": "Base plate (mm)",
                "Drilling (M.S.)": "Drilling in mild steel", "Drilling (C.I.)": "Drilling in cast iron",
                "Tapping (M.S.)": "Tapping in mild steel", "Tapping (C.I.)": "Tapping in cast iron",
                "Spindle Nose": "Spindle taper", "Spindle Nose Outside Diameter": "Spindle nose outside diameter (mm)",
                "Spindle Sleeve Diameter": "Spindle sleeve diameter (mm)", "Travel of Spindle": "Spindle travel (mm)",
                "No. of Spindle Speed Min./Max.": "Spindle speeds", "Number of Power Feeds": "Number of power feeds",
                "Range of Power Feeds": "Feed", "Drilling Head Motor": "Drilling head motor",
                "Elevating Motor for Arm": "Arm lifting motor", "Column Diameter": "Column diameter",
                "Dist. from Spindle to Base Min./Max.": "Spindle to base, min.–max.",
                "Dist. from Column to Center Min./Max.": "Column to spindle centre, min.–max.",
                "Drilling Head Traverse": "Drilling head travel", "Drilling Radius": "Drilling radius",
                "Traverse of Arm": "Arm travel", "Height of Base Plate": "Base plate height",
                "Working Surface": "Working surface", "Number of T Slots": "Number of T-slots",
                "Width of Cast Side": "Width of cast side", "Overall Dimensions (L x W x H)": "Overall size (L × W × H)"})
    edit(p, {"8 STEP PULLY, 130-2600": "8 speeds (step pulley), 130–2600 rpm",
             "8 STEP PULLY, 70-2000": "8 speeds (step pulley), 70–2000 rpm",
             "150 x 850": "150–850", "300 x 910": "300–910", "380 x 650": "380–650", "350 x 900": "350–900",
             "500 kg.": "500 kg", "800 kg.": "800 kg", "—": "–"})


@fix("reciprocating-air-compressor")
def reciprocating(p):
    rows = p["specTables"][0]
    rows[0] = table("H Model | Motor (HP) | Cylinders | Piston displacement (CFM) | Max. pressure (PSIG) | "
                    "Max. pressure (kg/cm²) | Air receiver (litres)")[0]
    each_cell(p, lambda t: t.replace("/", " / ") if re.fullmatch(r"\d+(/\d+)+", t) else t)


@fix("rfs-high-speed-roller-feeder")
def rfs(p):
    rows = p["specTables"][0]
    body = [r for r in rows if not r["head"] and r["cells"][0]["t"].startswith("RFS")]
    head = table("H Model | Roll width (mm) | Feed length (mm) | Coil thickness (mm) | Sheet line height (mm) | "
                 "Press capacity (ton) | Weight (kg)")
    for r in body:  # the A–H columns are sizes from a drawing that is not on the site
        r["cells"] = r["cells"][:6] + r["cells"][-1:]
    rows[:] = head + body


@fix("screw-air-compressor")
def screw(p):
    rows = p["specTables"][0]
    rows[0] = table("H Model | Air delivery at 7 bar (CFM) | Air delivery at 8 bar (CFM) | Air delivery at 10 bar (CFM) | "
                    "Air delivery at 12 bar (CFM) | Motor (HP) | Size (mm) | Weight (kg) | Air connection | "
                    "Noise level (dB(A)) | Speed (rpm) | Power supply")[0]
    edit(p, {"60-70+2": "60–70 (±2)", "415V 50Hz 3ph": "415 V, 50 Hz, 3-phase"})


@fix("series-milling-and-drilling-machine-zx7550")
def zx7550(p):
    edit(p, {"Milling and Drilling Machine": "Model",
             "M16 (Vertical)": "M16 (vertical)",
             "230-1825 (Vertical) / 60-1350 (Horizontal)": "Vertical: 230–1825; horizontal: 60–1350",
             "(Vertical)115-1750 / (Horizontal)60-1350": "Vertical: 115–1750; horizontal: 60–1350",
             "0.85/1.5": "0.85 / 1.5", "0.85/1.5 (Vertical) / 1.1 (Horizontal)": "Vertical: 0.85 / 1.5; horizontal: 1.1",
             "(Vertical)0.85/1.5 / (Horizontal)2.2": "Vertical: 0.85 / 1.5; horizontal: 2.2",
             "800/900": "800 / 900", "850/1000": "850 / 1000"})
    relabel(p, {"Max. drilling dia (mm)": "Max. drilling diameter (mm)",
                "Max. horizontal milling dia (mm)": "Max. horizontal milling diameter (mm)",
                "Max. vertical milling dia (mm)": "Max. vertical milling diameter (mm)",
                "Max. boring dia (mm)": "Max. boring diameter (mm)", "Max. tapping dia": "Max. tapping size",
                "Distance spindle to table surface (mm)": "Spindle to table surface (mm)",
                "Spindle speeds range (r.p.m)": "Spindle speed range (rpm)", "Spindle travel": "Spindle travel (mm)",
                "Motor (Kw)": "Motor (kW)", "N.W/G.W (Kg)": "Net / gross weight (kg)"})


@fix("sgi-1500mm-precision-universal-cylindrical-grinding-machine")
def sgi(p):
    p["specTables"] = [table("""
H Specification | Value
Table swivel (degrees) | 6 + 3
Centre height | 250 mm
Swing over table | 490 mm
Work head<2>
Speed | Variable, with AC drive
Spindle taper | MT5
Swivel | 45° + 45°
Spindle bore | 18 mm
Table<2>
Table drive | Stepless, hydraulic or servo
Wheel head<2>
Rapid approach | 50 mm
Travel with handwheel | 250 mm
Handwheel increment | 0.005 mm
Swivel | 45° + 45°
Standard wheel size (OD × bore × width) | 500 × 254 × 50 mm
Motors<2>
Work head | 1.5 HP geared motor
Wheel head | 5 HP
Table feed | 2 HP induction motor or 1.5 kW servo motor
Cross feed | 1.5 kW servo motor (servo models)
Coolant pump | 0.5 HP
Internal grinding attachment | 1.5 HP
Lubrication pump | 90 W
""")]


@fix("shimoga-lathe-machines")
def shimoga(p):
    p["specTables"][0][0]["cells"][0]["t"] = "Model"
    relabel(p, {"Length of bed": "Bed length", "Width of bed": "Bed width", "Height of centre": "Centre height",
                "Admit between centre": "Distance between centres", "Lead screw": "Leadscrew",
                "No. of speed / range": "Spindle speeds", "V-Belt / Flat belt": "Belts", "V-belt / flat belt": "Belts",
                "Power required": "Motor", "Approx. weight": "Approx. weight"})
    def fmt(t):
        t = re.sub(r"\((\d{2,4})\)$", r"(\1 mm)", t)
        t = re.sub(r"^8\s*/\s*25\s*[-–]\s*450$", "8 speeds, 25–450 rpm", t)
        t = re.sub(r"^C\s*[-–]\s*72\S*\s*/\s*2\S*\s*[xX×]\s*78\S*$", "V-belt C-72; flat belt 2″ × 78″", t)
        t = re.sub(r"^Ø\.?\s*1\.5\S*\s*[xX×]\s*4\s*TPI$", "Ø1.5″ × 4 TPI", t)
        t = re.sub(r"^3\s*PH\s*[-–]\s*2\s*HP\s*\(1440\s*RPM\)$", "2 HP, 3-phase, 1440 rpm", t, flags=re.I)
        return t
    each_cell(p, fmt)


@fix("single-body-fly-press-machine")
def single_fly(p):
    relabel(p, {"Diameter of screw (mm)": "Screw diameter (mm)", "Height of the body (mm)": "Body height (mm)",
                "Size of the bed, left to right (mm)": "Bed size, left to right (mm)",
                "Size of the bed, Left to right (mm)": "Bed size, left to right (mm)",
                "Size of bed, front to back (mm)": "Bed size, front to back (mm)",
                "Size of Bed, front to back (mm)": "Bed size, front to back (mm)",
                "Hole in ram (dia mm)": "Hole in ram, diameter (mm)", "Hole in ram (deep mm)": "Hole in ram, depth (mm)",
                "Length of screw (mm)": "Screw length (mm)", "Diameter of flywheel (mm)": "Flywheel diameter (mm)"})


@fix("steel-body-fly-press-machine")
def steel_fly(p):
    rows = p["specTables"][0]
    rows[0] = table("H Model | STL-8 | STL-10")[0]
    relabel(p, {"Fly wheel diameter": "Flywheel diameter", "Fly Wheel Diameter": "Flywheel diameter"})


KGS_LABELS = {
    "Working Surface of Table": "Table working surface", "Max.Table Travel": "Max. table travel",
    "Max.Cross Travel": "Max. cross travel", "Max.Table Load": "Max. table load",
    "Distance Between Table Surface and Spindle Center": "Table surface to spindle centre",
    "T-Sult (NumberxWidth)": "T-slots (number × width)", "Automatic Cross feed of Saddle": "Automatic cross feed of saddle",
    "Grinding Wheel Dimensions": "Grinding wheel size (OD × width × bore)", "Automatic down feed rate": "Automatic down feed",
    "Power head increment": "Power head feed (vertical)", "Dust collection motor": "Dust collector motor",
    "Crossfeed motor": "Cross feed motor", "Packing dimensions": "Packing size",
}


@fix("surface-grinder-machine-kgs1224-ahd-ahr-and-kgs1024-ahd-ahr",
     "surface-grinder-machine-kgs1640-ahd-ahr-and-kgs1632-ahd-ahr")
def kgs_ahd(p):
    """Rows with sub-rows (per graduation / per revolution, 50 / 60 Hz) lost their cells; rebuild as one row each."""
    rows = p["specTables"][0]
    m1, m2 = (c["t"].replace("KSG", "KGS") for c in rows[0]["cells"][-2:])
    out = table(f"H Specification | Unit | {m1} | {m2}")
    group = unit = ""
    subs = {"1 gard": "per graduation", "1 rev": "per revolution"}
    for r in rows[1:]:
        c = [x["t"] for x in r["cells"]]
        if r["cells"][0]["s"] == 2:
            label, unit, vals = c[0], c[1], c[2:4]
        elif len(c) >= 5 and c[0]:  # group | sub-label | unit | values (one row also swallowed the rows after it)
            group, unit, vals = c[0], c[2], c[3:5]
            label = c[1]
        else:
            c = [x for x in c if x]
            label, vals = c[0], c[1:3]
        if label in subs:
            label = f"{group}, {subs[label]}"
        elif re.fullmatch(r"\d0 ?HZ", label, re.I):
            label = f"{group} at {label[:2]} Hz"
        vals = [re.sub(r"/[—-]+$", "", v) for v in vals]
        out.append({"head": False, "cells": [{"t": label, "s": 1, "th": True}, {"t": unit, "s": 1, "th": False}]
                    + [{"t": v, "s": 1, "th": False} for v in vals]})
    rows[:] = out
    relabel(p, KGS_LABELS)
    edit(p, {"w": "W", "kgs": "kg", "200x25x32/31.75": "200 × 25 × 32 (or 31.75)"})


@fix("surface-grinders")
def surface_grinders(p):
    for rows in p["specTables"]:
        t = rows[0]["cells"][0]["t"]
        m = re.search(r"(\d+) x (\d+)", t)
        rows[0]["cells"][0]["t"] = f"Surface grinder, {m.group(1)} × {m.group(2)} mm"
    relabel(p, {"Working surface of table": "Table working surface",
                "Maximum height (table to grinding wheel)": "Max. height, table to grinding wheel",
                "Size of grinding wheel": "Grinding wheel size", "Magnetic chuck": "Magnetic chuck size",
                "Electric motor (recommended)": "Motor (recommended)", "Net weight (approx.)": "Approx. net weight",
                "Net Weight (Approx)": "Approx. net weight"})
    edit(p, {"One": "1", "0.5 Carat": "0.5 carat"})


@fix("universal-lathe-machine")
def gh16(p):
    rows = p["specTables"][0]
    if not rows[0]["head"]:
        del rows[0]  # a stray title row naming other models
    i = next(k for k, r in enumerate(rows) if r["cells"][0]["t"].startswith("Capacities"))
    # Every value in this block sat one row too high: the bed swing (400 / 460) was on the section row.
    vals = [[c["t"] for c in rows[k]["cells"][1:]] for k in range(i, i + 4)]
    labels = ["Swing over bed (mm)", "Swing over cross slide (mm)", "Swing in gap (mm)", "Length of gap (mm)"]
    rows[i:i + 4] = [{"head": False, "cells": [{"t": "Capacities", "s": 5, "th": True}]}] + [
        {"head": False, "cells": [{"t": l, "s": 1, "th": True}, {"t": v[0], "s": 2, "th": False},
                                  {"t": v[1], "s": 2, "th": False}]} for l, v in zip(labels, vals)]
    for r in rows:
        t = r["cells"][0]["t"]
        if t.endswith(":"):
            r["cells"] = [{"t": t.rstrip(":").strip(), "s": 5, "th": True}]
    seen = False
    for r in rows:  # the second "longitudinal" row is the cross feed range
        if r["cells"][0]["t"].lower().startswith("range of longitudinal feeds"):
            if seen:
                r["cells"][0]["t"] = "Range of cross feeds (mm/rev)"
            seen = True
    relabel(p, {"Width of bed": "Bed width", "Hole through spindle (mm)": "Spindle bore (mm)",
                "Taper in spindle nose": "Spindle bore taper", "Leadscrew (mm)": "Leadscrew", "Lead screw (mm)": "Leadscrew",
                "Head Stock": "Headstock", "Diameter of tailstock spindle": "Tailstock spindle diameter",
                "Taper in tailstock spindle": "Tailstock spindle taper", "Net weight (approx.)": "Approx. net weight",
                "Net weight (approx)": "Approx. net weight"})
    each_cell(p, lambda t: "Ø36 mm, 6 mm pitch" if re.fullmatch(r"36\s*[xX×*]\s*6", t) else t)
    each_cell(p, lambda t: re.sub(r"^(\d+)/(\d+) ?kg$", r"\1 / \2 kg", t, flags=re.I))


LATHE_LABELS = {"Width of bed": "Bed width", "Taper of spindle bore": "Spindle bore taper",
                "Range of spindle speeds": "Spindle speed range", "Taper of tailstock": "Tailstock taper",
                "Metric threads can be cut": "Metric threads", "Inch threads can be cut": "Inch threads",
                "Range of longitudinal feeds": "Longitudinal feeds", "Range of cross feeds": "Cross feeds",
                "Motor power": "Motor", "Max. travel of cross slide": "Cross slide travel",
                "Max. travel of top slide": "Top slide travel", "Max. travel of tailstock quill": "Tailstock quill travel"}


@fix("universal-mechanical-precision-lathe-c0632c1000", "engine-lathe-machine-copy")
def small_lathes(p):
    rows = p["specTables"][0]
    if "C0632C" in rows[0]["cells"][-1]["t"]:
        rows[0] = table("H Model | C0632C × 1000")[0]
    relabel(p, LATHE_LABELS)
    each_cell(p, lambda t: re.sub(r"^M\.T\.#?(\d)$", r"MT\1", t))
    edit(p, {"1.1KW.3PH / 1.5KW.1PH": "1.1 kW (3-phase) or 1.5 kW (1-phase)",
             "750mm / 910mm / 1000mm": "750, 910 or 1000 mm"})


# ------------------------------------------------------------------ 115–126
@fix("universal-milling-machine-uwf-3")
def uwf3(p):
    rows = p["specTables"][0]
    rows[0]["cells"][0]["t"] = "Specification"
    out = []
    for r in rows:
        t = r["cells"][0]["t"]
        if t == "Package dimension":
            out.append(table("H Size and weight<3>")[0])
            r["cells"][0]["t"] = "Packing size, 1 machine per case"
            r["cells"][2]["t"] = r["cells"][2]["t"].replace(" (one set/case)", "")
        elif t == "cm" and len(r["cells"]) == 2:  # lost its label cell
            r["cells"] = [{"t": "Packing size, 2 machines per case", "s": 1, "th": True},
                          {"t": "cm", "s": 1, "th": False},
                          {"t": r["cells"][1]["t"].replace(" (two sets/cases)", ""), "s": 1, "th": False}]
        out.append(r)
    rows[:] = out
    edit(p, {"Maching Rang": "Travel", "202× 171 ×200": "202 × 171 × 200", "45–1660 / 11 steps": "45–1660 (11 steps)",
             "38–1310 / 12 steps": "38–1310 (12 steps)", "20–360 / 8 steps": "20–360 (8 steps)",
             "422 / 1 step": "422", "0.55 (X/Y), 0.75 (Z)": "0.55 (X / Y), 0.75 (Z)", "no": "–", "degree": "–"})
    relabel(p, {"T slot": "Number of T-slots", "Size (Width)": "T-slot width", "Centre distance": "T-slot spacing",
                "Max. load of Table": "Max. table load", "Table Longitudinal travel (manual/auto)": "Longitudinal travel",
                "Table Cross travel (manual/auto)": "Cross travel", "Table Vertical travel (manual/auto)": "Vertical travel",
                "Spindle speed / step – Vertical": "Vertical spindle speeds",
                "Spindle speed / step – Horizontal": "Horizontal spindle speeds",
                "Max. vertical milling Dia.": "Max. vertical milling diameter", "Swivel angle of swivel head": "Milling head swivel",
                "Longitudinal/Cross feed": "Longitudinal / cross feed", "Vertical feed / step": "Vertical feed",
                "Longitudinal/Cross rapid speed": "Longitudinal / cross rapid traverse",
                "Rapid Traverse vertical": "Vertical rapid traverse", "(X/Y/Z) Feed motor": "Feed motors",
                "Overall dimension": "Overall size", "Net/Gross Weight": "Net / gross weight"})


@fix("universal-swivel-head-milling-machine-lm1450a")
def lm1450a(p):
    p["specTables"][0][0]["cells"][0]["t"] = "Specification"
    relabel(p, {"T slot no./width/distance": "T-slots (number / width / spacing)", "Max. load of table": "Max. table load",
                "Swivel angle of table": "Table swivel", "Table longitudinal travel (manual/auto)": "Longitudinal travel",
                "Table cross travel (manual/auto)": "Cross travel", "Table vertical travel (manual/auto)": "Vertical travel",
                "Swivel angle of milling head": "Milling head swivel", "Spindle speed /step – vertical": "Vertical spindle speeds",
                "Spindle speed – horizontal": "Horizontal spindle speeds",
                "Distance from vertical spindle axis to column surface": "Vertical spindle axis to column surface",
                "Distance from vertical spindle nose to table surface": "Vertical spindle nose to table surface",
                "Distance from horizontal spindle axis to table surface": "Horizontal spindle axis to table surface",
                "Distance from horizontal spindle axis to ram bottom": "Horizontal spindle axis to ram bottom",
                "Longitudinal/cross feed": "Longitudinal / cross feed (X, Y)", "Vertical feed /step": "Vertical feed (Z)",
                "Longitudinal/cross rapid speed": "Rapid traverse (X, Y)", "Rapid traverse vertical": "Rapid traverse (Z)",
                "Pack measure": "Packing size"})
    def fmt(t):
        t = re.sub(r"^(\d+[–-]\d+) \((?:X,Y|Z)\)$", r"\1", t)
        t = re.sub(r"^(\d+) \((?:XY|Z)\)$", r"\1", t)
        return t
    each_cell(p, fmt)
    edit(p, {"5/18/80": "5 / 18 / 80", "2650/2850": "2650 / 2850", "no": "mm", "degree": "–"})


@fix("universal-type-milling-machine-x6132")
def x6132(p):
    make_head(p["specTables"][0][0], "Model")
    edit(p, {"X6132 (Extended)": "X6132 (extended table)", "30/350mm": "30–350 mm", "18 steps": "18"})
    each_cell(p, lambda t: re.sub(r"^(\d+)/(\d+) ?mm$", r"\1 / \2 mm", t))
    each_cell(p, lambda t: re.sub(r"^(\d+)/(\d+) ?kg$", r"\1 / \2", t))
    relabel(p, {"Max Longitudinal travel (manual/auto)": "Longitudinal travel (manual / auto)",
                "Max transverse travel (manual/auto)": "Cross travel (manual / auto)",
                "Max vertical travel (manual/auto)": "Vertical travel (manual / auto)",
                "Max rotary angle": "Table swivel", "Distance between spindle axis & table": "Spindle axis to table",
                "N.W/G.W": "Net / gross weight (kg)",
                "Spindle Speed Steps": "Number of spindle speeds", "Feed Range of Table Travel": "Number of table feeds",
                "Main Motor Power": "Main motor", "Feed Motor Power": "Feed motor"})


@fix("v-notching-pedal-shearing")
def v_notch(p):
    p["specTables"] = [table("""
H Specification | Value
Model | JTSM-V Notch
Size of machine | 6″ × 6″ × 9.5″
Bed length | 635 mm (25″)
Bed width | 330 mm (13″)
Max. thickness, mild steel | 1 mm
Blade size | 6″ × 6″ × 11″
Floor to top of bed | 902 mm (35.5″)
Machine size (L × W × H) | 750 × 700 × 1100 mm
Weight | 265 kg
""")]


@fix("vertical-knee-type-milling-machines-x5032-x5040")
def x5032(p):
    r = row(p, "Vertical Travel (Manual/Auto)") if any(
        x["cells"][0]["t"] == "Vertical Travel (Manual/Auto)" for x in p["specTables"][0]) else row(p, "Vertical travel (manual/auto)")
    # The B models are the same machines with a longer table (same height), so the blank cells repeat their neighbours.
    vals = [c["t"] for c in r["cells"][2:]]
    if len(vals) == 4 and vals[1].strip() in ("", "-", "–") and vals[3].strip() in ("", "-", "–"):
        r["cells"][3]["t"], r["cells"][5]["t"] = vals[0], vals[2]
    relabel(p, {"T-slots(NO./Width/Pitch)": "T-slots (number / width / spacing)",
                "Max.swivel angle of vertical milling head": "Milling head swivel",
                "Longitudinal travel (manual/auto)": "Longitudinal travel (manual / auto)",
                "Cross travel (manual/auto)": "Cross travel (manual / auto)",
                "Vertical travel (manual/auto)": "Vertical travel (manual / auto)",
                "Rapid feed speed X/Y/Z": "Rapid traverse (X / Y / Z)", "Spindle speed step": "Number of spindle speeds",
                "Stroke of spindle quill": "Quill stroke",
                "Max. swivel angle of vertical milling head": "Milling head swivel",
                "Distance between spindle nose and table surface": "Spindle nose to table surface",
                "Distance between spindle axis and column guideway": "Spindle axis to column guideway",
                "Net weight": "Net / gross weight", "Feed motor power": "Feed motor", "Main motor power": "Main motor"})
    edit(p, {"18 steps": "18", "steps": "–", "r/min": "rpm"})
    each_cell(p, lambda t: " / ".join(t.split("/")) if re.fullmatch(r"\d+(/\d+)+", t) else t)


@fix("vertical-milling-machine")
def vertical_milling(p):
    rows = p["specTables"][0]
    rows[0] = table("H Model | No. 0 | No. 1L | No. 1 | No. 1½ | No. 2 | No. 3")[0]
    rows[:] = [r for r in rows if not (r["head"] and r["cells"][0]["t"].lower().startswith("feed travel"))]
    relabel(p, {"Face of Body": "Face of body", "No. of T-Slots": "Number of T-slots", "Size of T-Slots": "T-slot size",
                "Swivel of Table": "Table swivel", "Cross (Z)": "Cross travel", "Vertical (Y)": "Vertical travel",
                "Longitude (X)": "Longitudinal travel", "Arbour Size": "Arbor size", "Taper of Spindle": "Spindle taper",
                "Diameter of Spindle": "Spindle diameter", "No. of Speeds of Spindle": "Number of spindle speeds",
                "No. of X-Axis Speeds": "Number of X-axis (longitudinal) speeds", "Coolant Tank": "Coolant tank",
                "Weight (In Kg approx)": "Approx. weight (kg)", "Tabe Size": "Table size"})
    edit(p, {"ISO-30": "ISO 30", "N.A.": "Not included", "In Built": "Built-in"})


@fix("vinay-mechanical-power-press")
def vinay(p):
    rows = p["specTables"][0]
    for r in rows:
        del r["cells"][1]  # an empty column (a few cells held a stray "A")
    rows[0]["cells"][0]["t"] = "Model"
    relabel(p, {"CAPACITY IN TONNAGE": "Capacity (ton)", "BED SIZE IN INCHE in MM": "Bed size (mm)",
                "BED TO RAM in MM": "Bed to ram (mm)", "STROKE LENGTH in MM": "Stroke length (mm)",
                "MAIN SHAFT in MM": "Main shaft diameter (mm)", "WEIGHT": "Weight (kg)", "PUNCH BORE": "Punch bore (mm)"})
    each_cell(p, lambda t: re.sub(r"^(\d+) ?(TON|KG|kG|MM|mm)$", r"\1", t))


@fix("wire-butt-machine")
def wire_butt(p):
    relabel(p, {"Welding Range Diameter (mm) – Solid Wire": "Welding range, solid wire (mm)",
                "Welding Range Diameter (inches) – Solid Wire": "Welding range, solid wire (inches)",
                # the areas match round wire of the sizes above (0.3 mm wire = 0.07 mm²), so these rows are wire, not flat
                "Cross Sectional Area (mm²) – Solid Flat": "Cross-section of wire (mm²)",
                "Welding Range (AWG / MCM) – Solid Flat": "Wire gauge range (AWG)",
                "Welding Range (SWG / MCM) – Solid Flat": "Wire gauge range (SWG)",
                "Input Volts": "Input voltage", "Output Current Selector Steps": "Current selector steps",
                "Shearing Attachment Range Diameter (mm)": "Wire cutter range, diameter (mm)",
                "Material to be Welded": "Materials it can weld"})
    each_cell(p, lambda t: re.sub(r"^(\d*\.\d+″) – (\d*\.\d+″)$", r"\1–\2", t))
    edit(p, {"Hi-Carbon": "High-carbon steel", "Hi-Carbon Steel": "High-carbon steel"})
    each_cell(p, lambda t: t.replace("Hi-Carbon Steel", "High-carbon steel").replace("Hi-Carbon,", "High-carbon steel,"))


@fix("wm250v-lathe-machine")
def wm250v(p):
    p["specTables"][0][0]["cells"][0]["t"] = "Model"
    relabel(p, dict(LATHE_LABELS, **{"Number of spindle speeds": "Spindle speed control",
                                     "Range of spindle speed": "Spindle speed range",
                                     "Taper of tailstock quill": "Tailstock quill taper",
                                     "Range of inch threads": "Inch threads", "Range of metric threads": "Metric threads"}))
    edit(p, {"Variable": "Variable (stepless)", "550/750 mm": "550 / 750 mm", "127/140 kg": "127 / 140 kg",
             "1250/1500x560x570 mm": "(1250 / 1500) × 560 × 570 mm"})
    each_cell(p, lambda t: re.sub(r"mm/r$", "mm/rev", t))
    each_cell(p, lambda t: re.sub(r"^550 ?W ?/ ?750 ?W ?\(DC\)$", "550 W / 750 W (DC)", t, flags=re.I))
    each_cell(p, lambda t: re.sub(r"^0\.75 ?/ ?1\.1 ?kW ?\(DC\)$", "0.75 / 1.1 kW (DC)", t, flags=re.I))


@fix("z5030-gear-head-drilling-machine")
def z5030(p):
    rows = p["specTables"][0]
    rows.insert(0, table("H Model | Z5030")[0])
    if p.get("specNotes", "").strip().upper() == "TECHNICAL SPECIFICATIONS":  # a heading, not a note
        p["specNotes"] = ""
    relabel(p, {"Drilling capacity max.": "Max. drilling capacity", "Morse taper": "Spindle taper",
                "Distance spindle to column": "Spindle to column", "Distance spindle to table max.": "Max. spindle to table",
                "Distance spindle to base": "Spindle to base", "Working surface of base": "Base working surface",
                "Motor power output (S1 100%)": "Motor output (S1, 100% duty)",
                "Motor power input (S6 40%)": "Motor input (S6, 40% duty)", "Weight approx.": "Approx. weight"})
    each_cell(p, lambda t: re.sub(r"^\((\d+)\) ?(\d+) ?[–-] ?(\d+) ?rpm$", r"\1 speeds, \2–\3 rpm", t))
    each_cell(p, lambda t: re.sub(r"^1 ?[–-] ?16 ?mm ?/ ?B ?16$", "1–16 mm (B16 taper)", t))
    edit(p, {"MT 4": "MT4"})


@fix("zncf-servo-zigzag-feeder")
def zncf(p):
    each_cell(p, lambda t: t.replace("目", "").strip())
    each_cell(p, lambda t: "–" if t.strip() == "/" else t)
    relabel(p, {"Feed roller diameter (Φ)": "Feed roller diameter (mm)", "From the pressing method": "Pressing method",
                "Maximum offset (mm)": "Max. zigzag offset (mm)"})
    edit(p, {"90/120": "90 / 120", "Worm and Gear": "Worm and gear"})


@fix("zx40hs-drill-cum-milling-machine")
def zx40hs(p):
    edit(p, {"Iron(40) / Steel(32)": "40 (cast iron), 32 (steel)", "3MM – 14MM": "3 × 14", "530 mm": "530",
             "1.1KW / 1.5": "1.1 / 1.5", "mm/r": "mm/rev", "kgs": "kg", "sets": "–", "°": "–", "90": "±90°"})
    for r in p["specTables"][0]:
        if r["cells"][0]["t"].startswith("Spindle motor"):
            r["cells"][1]["t"] = "kW"
    relabel(p, {"Max drilling capacity": "Max. drilling capacity", "Worktable size (Standard/Optional)": "Work table size",
                "Worktable travel": "Table travel", "Dimension of base": "Base size", "Diameter of column": "Column diameter",
                "T slot size": "T-slots (number × width)", "Max distance from spindle face to table": "Max. spindle face to table",
                "Max distance from spindle face to base": "Max. spindle face to base",
                "Distance between spindle and column": "Spindle to column", "Head tilt left and right": "Head tilt, left and right",
                "Spindle motor (standard)": "Spindle motor", "NG / WG": "Net / gross weight", "Packing dimension": "Packing size",
                "20ft container loading": "Machines per 20 ft container"})
