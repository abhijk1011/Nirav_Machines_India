"""Refine a product photo and fit an NMI nameplate.

usage: compose.py brand_dir out_dir key [key ...]
Reads  brand_dir/src/<key>.png      source photo (already cropped for collages)
       brand_dir/mask/<key>.png     BiRefNet alpha
       brand_dir/up/<key>.png       EDSR x4 of the machine crop (falls back to Lanczos)
       brand_dir/crop/<key>.box     crop box of that upscale in source pixels
Writes out_dir/<key>-cut.webp (RGBA, long side <= 1400) and the studio shots
       <key>-1000/600/360.webp, plus <key>-plate.jpg (close-up for review).
"""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from pymatting import estimate_foreground_ml

sys.path.insert(0, os.path.dirname(__file__))
from plate import render_plate  # noqa: E402

B, OUT = sys.argv[1], sys.argv[2]
KEYS = sys.argv[3:]
os.makedirs(OUT, exist_ok=True)
SC = 2.0  # working scale relative to the source photo
UPDIR = os.environ.get('UPDIR', 'up')

# Quads are TL, TR, BR, BL in source-photo pixels. erase = rectangles to inpaint first.
CFG = {
    '2025_04_CNC-Servo-Electric-Press-brake': dict(plates=[[(321, 304), (461, 304), (461, 356), (321, 356)]]),
    '2020_04_nirav-c-type-power-press': dict(plates=[[(416.0, 107.4), (480.5, 121.6), (479.0, 145.6), (414.5, 131.4)]],
                                              erase=[(414, 110, 481, 146)]),
    '2025_04_Hydraulic-cnc-GUilotine-Shearing-Machine': dict(plates=[[(224, 345), (310, 347), (310, 379), (224, 377)]],
                                                              erase=[(232, 348, 304, 374)]),
    '2025_12_fibre-laser-cutting-machine-a': dict(plates=[[(577, 239.8), (688, 231.4), (688, 270.1), (577, 280.9)]]),
    '2025_08_universal-lathe-machine-gh-1860': dict(plates=[[(140, 569), (240, 571), (240, 606), (140, 604)]]),
    '2025_09_ncf-200-22': dict(plates=[[(497, 404), (609, 404), (609, 446), (497, 446)]], erase=[(528, 408, 572, 452)]),
    '2025_09_screw-air-compressor': dict(plates=[[(262, 420), (368, 420), (368, 460), (262, 460)]]),
    '2025_04_Hydraulic-Ironworker': dict(plates=[[(388, 268), (492, 268), (492, 308), (388, 308)]], erase=[(386, 266, 494, 310), (332, 281, 368, 294)]),
    '2025_04_CNC-Press-Brake-2': dict(plates=[[(345, 314), (485, 314), (485, 366), (345, 366)]]),
    '2025_09_hydraulic-radial-drill-machine-z3050x16-1-1': dict(plates=[[(318, 415), (410, 415), (410, 449), (318, 449)]]),
}

# --- studio backdrop (same look as the rest of the site) --------------------------------
STUDIO = 1000
BG_TOP = np.array([246, 246, 244], np.float32)
BG_BOTTOM = np.array([232, 233, 234], np.float32)


def studio_background(size):
    h = w = size
    y = np.linspace(0, 1, h)[:, None, None]
    bg = BG_TOP * (1 - y) + BG_BOTTOM * y
    bg = np.repeat(bg, w, axis=1)
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w * 0.5) / (w * 0.55)) ** 2 + ((yy - h * 0.42) / (h * 0.5)) ** 2)
    light = np.clip(1 - d, 0, 1)[..., None] ** 1.6 * 9
    return np.clip(bg + light, 0, 255)


BG = studio_background(STUDIO)


def studio_shot(cut):
    w, h = cut.size
    s = min(STUDIO * 0.80 / w, STUDIO * 0.74 / h)
    nw, nh = max(int(w * s), 1), max(int(h * s), 1)
    obj = cut.resize((nw, nh), Image.LANCZOS)
    x = (STUDIO - nw) // 2
    base_y = int(STUDIO * 0.86)
    y = base_y - nh
    canvas = Image.fromarray(BG.astype(np.uint8)).convert('RGBA')
    sh = np.zeros((STUDIO, STUDIO), np.float32)
    cv2.ellipse(sh, (STUDIO // 2, base_y), (int(nw * 0.46), max(int(nw * 0.045), 8)), 0, 0, 360, 1.0, -1)
    sh = cv2.GaussianBlur(sh, (0, 0), 18) * 0.28
    foot = np.asarray(obj)[..., 3].astype(np.float32) / 255.0
    rows = foot[-max(int(nh * 0.05), 3):].max(axis=0)
    contact = np.zeros_like(sh)
    contact[base_y - 3:base_y + 3, x:x + nw] = rows[None, :]
    contact = cv2.GaussianBlur(contact, (0, 0), 6) * 0.35
    sh = np.clip(sh + contact, 0, 0.6)
    dark = Image.new('RGBA', (STUDIO, STUDIO), (30, 32, 36, 255))
    canvas = Image.composite(dark, canvas, Image.fromarray((sh * 255).astype(np.uint8)))
    canvas.alpha_composite(obj, (x, y))
    return canvas.convert('RGB')


# --- helpers ----------------------------------------------------------------------------
def box(x, r):
    return cv2.boxFilter(x, -1, (2 * r + 1, 2 * r + 1))


def guided(I, p, r, eps):
    mI, mp = box(I, r), box(p, r)
    a = (box(I * p, r) - mI * mp) / (box(I * I, r) - mI * mI + eps)
    b = mp - a * mI
    return box(a, r) * I + box(b, r)


def enhance(c, alpha, sharp=1.0):
    """Levels, local contrast, colour and crispness on the machine pixels only."""
    sel = alpha > 0.9
    lo = np.percentile(c[sel], 0.5, axis=0)
    hi = np.percentile(c[sel], 99.6, axis=0)
    lo = np.minimum(lo, 38)
    hi = np.maximum(hi, 218)
    stretched = (c - lo) / np.maximum(hi - lo, 1) * 255.0
    c = c * 0.45 + stretched * 0.55
    u8 = np.clip(c, 0, 255).astype(np.uint8)
    lab = cv2.cvtColor(u8, cv2.COLOR_RGB2LAB)
    clahe = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(8, 8))
    L = lab[..., 0]
    lab[..., 0] = np.clip(L * 0.55 + clahe.apply(L) * 0.45, 0, 255).astype(np.uint8)
    u8 = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
    im = Image.fromarray(u8)
    im = ImageEnhance.Contrast(im).enhance(1.05)
    im = ImageEnhance.Color(im).enhance(1.10)
    im = im.filter(ImageFilter.UnsharpMask(radius=2.2, percent=int(70 * sharp), threshold=2))
    if sharp >= 1:
        im = im.filter(ImageFilter.UnsharpMask(radius=0.8, percent=35, threshold=1))
    return np.asarray(im).astype(np.float32)


def place_plate(img, alpha, quad, seed):
    """Warp a rendered plate onto quad (working pixels) with matched light and a soft shadow."""
    q = np.float32(quad)
    wt, wb = np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3])
    hl, hr = np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1])
    aspect = (wt + wb) / (hl + hr)
    plate = np.asarray(render_plate(2000, aspect, seed)).astype(np.float32)
    ph, pw = plate.shape[:2]
    # premultiply, warp at 3x, then area-downsample: clean edges and no moire in the brushing
    pa = plate[..., 3:4] / 255.0
    prem = np.dstack([plate[..., :3] * pa, pa * 255])
    hq = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2
    m = int(hq * 0.5) + 8
    x0, y0 = np.floor(q.min(0)).astype(int) - m
    x1, y1 = np.ceil(q.max(0)).astype(int) + m
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, img.shape[1]), min(y1, img.shape[0])
    S3 = 3
    dst = (q - [x0, y0]) * S3
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [pw, 0], [pw, ph], [0, ph]]), np.float32(dst))
    big = cv2.warpPerspective(prem, M, ((x1 - x0) * S3, (y1 - y0) * S3), flags=cv2.INTER_LINEAR, borderValue=0)
    small = cv2.resize(big, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    a = small[..., 3] / 255.0
    rgb = small[..., :3] / np.maximum(a[..., None], 1e-4)
    region = img[y0:y1, x0:x1]
    under = a > 0.5
    ref = np.median(region[under], axis=0)
    ref_l = float(ref.mean())
    k = float(np.clip(0.84 + 0.20 * ref_l / 235.0, 0.86, 1.03))
    tint = ref / max(ref_l, 1)
    rgb = rgb * k
    rgb = rgb * 0.92 + rgb * tint * 0.08
    rgb = cv2.GaussianBlur(rgb, (0, 0), 0.45)
    rgb += np.random.default_rng(seed).normal(0, 1.6, rgb.shape)
    # soft drop shadow, light from the upper left/front
    hpx = (hl + hr) / 2
    sh = np.zeros_like(a)
    dx, dy = hpx * 0.025, hpx * 0.05
    Mt = np.float32([[1, 0, dx], [0, 1, dy]])
    sh = cv2.warpAffine(a, Mt, (a.shape[1], a.shape[0]))
    sh = cv2.GaussianBlur(sh, (0, 0), max(hpx * 0.045, 0.8))
    region = region * (1 - 0.36 * sh * (1 - a))[..., None]
    region = region * (1 - a[..., None]) + rgb * a[..., None]
    img[y0:y1, x0:x1] = region
    alpha[y0:y1, x0:x1] = np.maximum(alpha[y0:y1, x0:x1], a)
    return (x0, y0, x1, y1)


def process(key):
    cfg = CFG[key]
    src = np.asarray(Image.open(f'{B}/src/{key}.png').convert('RGB'))
    mask = np.asarray(Image.open(f'{B}/mask/{key}.png').convert('L')).astype(np.float32) / 255.0
    if os.path.exists(f'{B}/crop/{key}.box') and os.path.exists(f'{B}/{UPDIR}/{key}.png'):
        cx0, cy0, cx1, cy1 = map(int, open(f'{B}/crop/{key}.box').read().split())
        up = cv2.cvtColor(cv2.imread(f'{B}/{UPDIR}/{key}.png'), cv2.COLOR_BGR2RGB)
        W, H = int((cx1 - cx0) * SC), int((cy1 - cy0) * SC)
        img = cv2.resize(up, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)
        how = UPDIR
        if UPDIR == 'up2':
            # Real-ESRGAN can look a little painted on bare metal: keep some of the real texture
            base = cv2.fastNlMeansDenoisingColored(np.ascontiguousarray(src[cy0:cy1, cx0:cx1]), None, 3, 3, 7, 21)
            base = cv2.resize(base, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
            img = img * 0.78 + base * 0.22
    else:
        ys, xs = np.where(mask > 0.16)
        cx0, cy0 = max(xs.min() - 24, 0), max(ys.min() - 24, 0)
        cx1, cy1 = min(xs.max() + 25, src.shape[1]), min(ys.max() + 25, src.shape[0])
        W, H = int((cx1 - cx0) * SC), int((cy1 - cy0) * SC)
        img = np.asarray(Image.fromarray(src[cy0:cy1, cx0:cx1]).resize((W, H), Image.LANCZOS)).astype(np.float32)
        how = 'lanczos'
    m = cv2.resize(mask[cy0:cy1, cx0:cx1], (W, H), interpolation=cv2.INTER_CUBIC)
    m = np.clip(m, 0, 1)
    # snap the soft mask to real edges, keep the model's confident core
    g = cv2.cvtColor(img.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    gm = np.clip(guided(g, m, 3, 2e-3), 0, 1)
    alpha = np.where(m > 0.96, 1.0, np.where(m < 0.04, 0.0, gm))
    alpha = np.clip((alpha - 0.04) / 0.92, 0, 1)
    alpha[alpha < 0.03] = 0
    # recover clean edge colours whatever the original background was
    fg = estimate_foreground_ml(img / 255.0, alpha.astype(np.float64)) * 255.0
    fg = enhance(fg.astype(np.float32), alpha, 0.5 if how == 'up2' else 1.0)

    def to_work(p):
        return ((p[0] - cx0) * SC, (p[1] - cy0) * SC)

    for (ex0, ey0, ex1, ey1) in cfg.get('erase', []):
        em = np.zeros((H, W), np.uint8)
        a0, b0 = to_work((ex0, ey0)); a1, b1 = to_work((ex1, ey1))
        em[int(b0):int(b1), int(a0):int(a1)] = 255
        fg = cv2.inpaint(np.clip(fg, 0, 255).astype(np.uint8), em, 7, cv2.INPAINT_TELEA).astype(np.float32)
    plate_boxes = []
    for i, quad in enumerate(cfg['plates']):
        plate_boxes.append(place_plate(fg, alpha, [to_work(p) for p in quad], seed=11 + i))

    rgba = np.dstack([np.clip(fg, 0, 255), alpha * 255]).astype(np.uint8)
    cut = Image.fromarray(rgba, 'RGBA')
    ys, xs = np.where(alpha > 0.04)
    pad = 6
    bx = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad + 1, W), min(ys.max() + pad + 1, H))
    cut = cut.crop(bx)
    big = cut.copy()
    if max(big.size) > 1400:
        big.thumbnail((1400, 1400), Image.LANCZOS)
    big.save(f'{OUT}/{key}-cut.webp', 'WEBP', quality=86, method=6)
    st = studio_shot(cut)
    st.save(f'{OUT}/{key}-1000.webp', 'WEBP', quality=82, method=6)
    for size in (600, 360):
        st.resize((size, size), Image.LANCZOS).save(f'{OUT}/{key}-{size}.webp', 'WEBP', quality=80, method=6)
    # review close-up of the plate on a neutral backdrop
    x0, y0, x1, y1 = plate_boxes[0]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    hw = max(x1 - x0, (y1 - y0) * 2) * 1.6
    crop = (int(max(cx - hw, 0)), int(max(cy - hw * 0.55, 0)), int(min(cx + hw, W)), int(min(cy + hw * 0.55, H)))
    bg = Image.new('RGBA', (W, H), (240, 240, 238, 255))
    bg.alpha_composite(Image.fromarray(rgba, 'RGBA'))
    z = bg.convert('RGB').crop(crop)
    z = z.resize((z.width * 2, z.height * 2), Image.LANCZOS)
    z.save(f'{OUT}/{key}-plate.jpg', quality=90)
    print(key, how, (W, H), 'cut', big.size, flush=True)


if __name__ == '__main__':
    for k in KEYS:
        process(k)
