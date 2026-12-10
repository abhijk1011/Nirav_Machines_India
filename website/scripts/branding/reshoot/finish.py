"""Finish AI re-shoots: find the magenta nameplate placeholder, fit the NMI plate, cut out, site sizes.

usage: finish.py idx [idx ...]
Reads  $RESHOOT_DIR/gen/<idx>.png, mask/<idx>.png, requests.json (and quad_override.json if present)
Writes $RESHOOT_DIR/final/<key>-cut.webp, -1000/600/360.webp, check/<idx>-plate.jpg, check/<idx>-info.json
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from pymatting import estimate_foreground_ml

R = os.environ.get('RESHOOT_DIR', 'work')  # working folder: gen/, mask/, final/, check/
sys.argv = sys.argv[:1] + ['/dev/null', f'{R}/final'] + sys.argv[1:]  # compose.py reads its folders from argv
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from compose import guided, place_plate, studio_shot  # noqa: E402

IDS = [int(x) for x in sys.argv[3:]]
REQ = {o['idx']: o for o in json.load(open(f'{R}/requests.json'))}
OVERRIDE = json.load(open(f'{R}/quad_override.json')) if os.path.exists(f'{R}/quad_override.json') else {}
os.makedirs(f'{R}/final', exist_ok=True)
os.makedirs(f'{R}/check', exist_ok=True)


def grade(c):
    u8 = np.clip(c, 0, 255).astype(np.uint8)
    lab = cv2.cvtColor(u8, cv2.COLOR_RGB2LAB)
    clahe = cv2.createCLAHE(clipLimit=1.4, tileGridSize=(8, 8))
    L = lab[..., 0]
    lab[..., 0] = np.clip(L * 0.8 + clahe.apply(L) * 0.2, 0, 255).astype(np.uint8)
    im = Image.fromarray(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB))
    im = ImageEnhance.Contrast(im).enhance(1.03)
    im = ImageEnhance.Color(im).enhance(1.04)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=45, threshold=2))
    return np.asarray(im).astype(np.float32)


def magenta(img):
    r, g, b = img[..., 0].astype(np.int16), img[..., 1].astype(np.int16), img[..., 2].astype(np.int16)
    strong = (r - g > 70) & (b - g > 60) & (np.abs(r - b) < 110)
    soft = (r - g > 28) & (b - g > 22) & (np.abs(r - b) < 120)
    return strong, soft


def order(pts):
    pts = np.float32(pts)
    c = pts.mean(0)
    ang = np.arctan2(pts[:, 1] - c[1], pts[:, 0] - c[0])
    pts = pts[np.argsort(ang)]  # clockwise from left-ish in image coords
    # rotate so the first is top-left (smallest x+y)
    k = np.argmin(pts.sum(1))
    pts = np.roll(pts, -k, axis=0)
    # ensure order TL, TR, BR, BL
    if pts[1][0] < pts[3][0]:
        pts = pts[[0, 3, 2, 1]]
    return pts


def find_plate(img):
    strong, soft = magenta(img)
    m = strong.astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    if n <= 1:
        return None, strong, soft, 0, None
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    area = int(st[i, cv2.CC_STAT_AREA])
    comp = (lab == i).astype(np.uint8) * 255
    cnts, _ = cv2.findContours(comp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    hull = cv2.convexHull(max(cnts, key=cv2.contourArea))
    quad = None
    peri = cv2.arcLength(hull, True)
    for eps in np.linspace(0.01, 0.08, 15):
        ap = cv2.approxPolyDP(hull, eps * peri, True)
        if len(ap) == 4:
            quad = ap.reshape(4, 2)
            break
    if quad is None:
        quad = cv2.boxPoints(cv2.minAreaRect(hull))
    others = int(strong.sum() - area)
    hm = np.zeros(strong.shape, np.uint8)
    cv2.fillConvexPoly(hm, hull.reshape(-1, 2).astype(np.int32), 1)
    return order(quad), strong, soft, others, hm.astype(bool)


def fit(q, min_aspect=1.9, grow=0.06, max_aspect=3.4):
    """Grow the quad a little to hide fringes; widen it if it came out too square."""
    q = np.float32(q)
    c = q.mean(0)
    top, bot = (q[0] + q[1]) / 2, (q[3] + q[2]) / 2
    left, right = (q[0] + q[3]) / 2, (q[1] + q[2]) / 2
    w = np.linalg.norm(right - left)
    h = np.linalg.norm(bot - top)
    sx = 1 + grow * 0.6
    sy = 1 + grow
    if w * sx < h * sy * min_aspect:
        # widen a little at most, then make it shorter: never spill far past the marker
        sx = min(h * sy * min_aspect / w, 1.25)
        sy = w * sx / (min_aspect * h)
    elif w * sx > h * sy * max_aspect:
        # a long thin strip reads as a label, not a nameplate: centre a normal plate on it
        sx = h * sy * max_aspect / w
    ux = (right - left) / max(w, 1e-3)
    uy = (bot - top) / max(h, 1e-3)
    # the marker's edges are rarely at right angles in the photo (the panel is seen at a slant),
    # so express each corner in the skewed (ux, uy) basis instead of projecting onto it
    B = np.stack([ux, uy], axis=1)
    out = []
    for p in q:
        a, b = np.linalg.solve(B, p - c)
        out.append(c + ux * a * sx + uy * b * sy)
    return np.float32(out), float(w / max(h, 1e-3))


def process(idx):
    o = REQ[idx]
    key = o['key']
    src = np.asarray(Image.open(f'{R}/gen/{idx}.png').convert('RGB')).astype(np.float32)
    m = np.asarray(Image.open(f'{R}/mask/{idx}.png').convert('L')).astype(np.float32) / 255.0
    H, W = m.shape
    sc = 1500 / max(H, W)
    if sc < 1:  # the site never shows more than 1400 px; work a bit above that
        W, H = int(W * sc), int(H * sc)
        src = cv2.resize(src, (W, H), interpolation=cv2.INTER_AREA)
        m = cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA)
    info = dict(idx=idx, key=key)
    quad = None
    if o['plate']:
        quad, strong, soft, others, hull = find_plate(src.astype(np.uint8))
        info['magenta_px'] = int(strong.sum())
        info['magenta_elsewhere'] = others
        if hull is not None:
            # things standing in front of the marker (lamps, levers, cables) stay in front of the plate
            occl = hull & ~cv2.dilate(soft.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
            info['fill'] = round(float(1 - occl.sum() / max(hull.sum(), 1)), 3)
        ov = OVERRIDE.get(str(idx))
        if ov is not None and quad is not None:
            # marker sat behind a part: put the plate on a clear spot picked by hand (generation pixels)
            quad = np.float32(ov) * (sc if sc < 1 else 1)
            occl = np.zeros(strong.shape, bool)
            info['override'] = True
    g = cv2.cvtColor(src.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    gm = np.clip(guided(g, m, 3, 2e-3), 0, 1)
    alpha = np.where(m > 0.96, 1.0, np.where(m < 0.04, 0.0, gm))
    alpha = np.clip((alpha - 0.04) / 0.92, 0, 1)
    alpha[alpha < 0.03] = 0
    work = src.copy()
    if quad is not None:
        # paint out every magenta pixel (with its pink fringe) before anything else
        sm = cv2.dilate(soft.astype(np.uint8) * 255, np.ones((7, 7), np.uint8))
        work = cv2.inpaint(work.astype(np.uint8), sm, 9, cv2.INPAINT_TELEA).astype(np.float32)
        alpha = np.maximum(alpha, cv2.GaussianBlur((strong * 1.0).astype(np.float32), (0, 0), 1.0) * 0)  # keep mask
    fg = estimate_foreground_ml(work / 255.0, alpha.astype(np.float64)) * 255.0
    fg = grade(fg.astype(np.float32))
    box = None
    if quad is not None:
        q2, asp = fit(quad)
        info['quad'] = quad.round(1).tolist()
        info['aspect'] = round(asp, 2)
        before = fg.copy()
        box = place_plate(fg, alpha, q2, seed=11 + idx)
        if occl.any():
            k = cv2.GaussianBlur(occl.astype(np.float32), (0, 0), 0.8)[..., None]
            fg = fg * (1 - k) + before * k
    rgba = np.dstack([np.clip(fg, 0, 255), alpha * 255]).astype(np.uint8)
    cut = Image.fromarray(rgba, 'RGBA')
    ys, xs = np.where(alpha > 0.04)
    pad = 6
    cut = cut.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0),
                    min(xs.max() + pad + 1, W), min(ys.max() + pad + 1, H)))
    big = cut.copy()
    big.thumbnail((1400, 1400), Image.LANCZOS)
    big.save(f'{R}/final/{key}-cut.webp', 'WEBP', quality=86, method=6)
    st = studio_shot(cut)
    st.save(f'{R}/final/{key}-1000.webp', 'WEBP', quality=82, method=6)
    for size in (600, 360):
        st.resize((size, size), Image.LANCZOS).save(f'{R}/final/{key}-{size}.webp', 'WEBP', quality=80, method=6)
    if box:
        x0, y0, x1, y1 = box
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        hw = max(x1 - x0, (y1 - y0) * 2) * 1.3
        crop = (int(max(cx - hw, 0)), int(max(cy - hw * 0.5, 0)), int(min(cx + hw, W)), int(min(cy + hw * 0.5, H)))
        bg = Image.new('RGBA', (W, H), (240, 240, 238, 255))
        bg.alpha_composite(Image.fromarray(rgba, 'RGBA'))
        z = bg.convert('RGB').crop(crop)
        z.thumbnail((700, 700))
        z.save(f'{R}/check/{idx}-plate.jpg', quality=88)
    info['cut'] = list(big.size)
    json.dump(info, open(f'{R}/check/{idx}-info.json', 'w'))
    print(json.dumps(info), flush=True)


for i in IDS:
    try:
        process(i)
    except Exception as e:  # keep going; report
        print(json.dumps(dict(idx=i, error=repr(e))), flush=True)
