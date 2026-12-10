"""Grade and export the site photography (hero, category and section images).

Usage: python process_site_photos.py <upscaled_dir> <out_dir>
Inputs are the 4x super-resolved PNGs of the photos from the current website.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)


def grade(im, lift=1.0, sat=1.0, cool=0.0, warm_hi=0.0):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    # percentile levels per luminance (keeps colour balance), then blend 70%
    lum = a.mean(axis=2)
    lo, hi = np.percentile(lum, 0.4), np.percentile(lum, 99.6)
    st = np.clip((a - lo) * (255.0 / max(hi - lo, 1)), 0, 255)
    a = a * 0.3 + st * 0.7
    a = np.clip(a * lift, 0, 255)
    if cool:  # pull a blue cast towards neutral graphite
        mean = a.mean(axis=2, keepdims=True)
        b = a[..., 2:3] - mean
        a[..., 2:3] -= np.clip(b, 0, None) * cool
    if warm_hi:  # keep sparks / hot highlights warm
        hl = np.clip((a.mean(axis=2) - 170) / 85, 0, 1)[..., None]
        a += hl * np.array([12, 4, -10]) * warm_hi
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(1.06)
    return im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=35, threshold=2))


def crop_ratio(im, ratio, cx=0.5, cy=0.5):
    w, h = im.size
    if w / h > ratio:
        nw = int(h * ratio); x = int((w - nw) * cx)
        return im.crop((x, 0, x + nw, h))
    nh = int(w / ratio); y = int((h - nh) * cy)
    return im.crop((0, y, w, y + nh))


def export(im, name, widths, q=80):
    for w in widths:
        r = im if im.width <= w else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        r.save(os.path.join(OUT, f"{name}-{w}.webp"), "WEBP", quality=q, method=6)


def load(name):
    return Image.open(os.path.join(SRC, name + ".png")).convert("RGB")


jobs = {
    # name: (source, grade kwargs, outputs[(suffix, ratio, cx, cy, widths)])
    "sheet-metal": ("sheet-metal", dict(lift=1.05, sat=0.9), [("cat-sheet-metal", 1.5, .5, .5, (1600, 960, 480)), ("press-brake-bend", 1.6, .5, .5, (2400, 1600, 960)), ("press-brake-bend-thumb", 1.5, .5, .5, (480,))]),
    "machining": ("machining", dict(lift=1.08, sat=1.0), [("cat-machining", 1.5, .5, .5, (1600, 960, 480)), ("lathe-chuck", 1.6, .5, .5, (2400, 1600, 960)), ("lathe-chuck-thumb", 1.5, .5, .5, (480,))]),
    "welding": ("welding", dict(lift=1.04, sat=1.0, warm_hi=.6), [("cat-welding", 1.5, .5, .5, (1600, 960, 480)), ("welding", 1.6, .5, .45, (2400, 1600, 960)), ("welding-thumb", 1.5, .5, .5, (480,))]),
    "laser": ("laser", dict(lift=1.06, sat=1.0, warm_hi=.6), [("cat-laser", 1.5, .5, .5, (1600, 960, 480)), ("hero-laser", 16 / 9, .5, .55, (2400, 1600, 960))]),
    "pneumatics": ("pneumatics", dict(lift=1.04, sat=.85, cool=.35), [("cat-pneumatics", 1.5, .5, .5, (1600, 960, 480)), ("connect", 16 / 9, .5, .5, (2400, 1600, 960))]),
    "banner-1": ("banner-1", dict(lift=1.12, sat=.9, cool=.2), [("hero-press-brake", 16 / 9, .55, .5, (2400, 1600, 960))]),
    "banner-3": ("banner-3", dict(lift=1.0, sat=.8, cool=.45, warm_hi=1.0), [("hero-automation", 16 / 9, .5, .5, (2400, 1600, 960))]),
}
only = set(sys.argv[3:])
for key, (src, g, outs) in jobs.items():
    if only and key not in only:
        continue
    if not os.path.exists(os.path.join(SRC, src + ".png")):
        print("skip (not ready)", key); continue
    im = grade(load(src), **g)
    for name, ratio, cx, cy, widths in outs:
        c = crop_ratio(im, ratio, cx, cy)
        nm = name.replace("-thumb", "")
        if name.endswith("-thumb"):
            export(c, nm, widths, q=78)
        else:
            export(c, nm, widths)
    print("done", key, im.size)
