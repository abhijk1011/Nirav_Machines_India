"""Edit and optimise the product photos taken from the old website.

For each product photo on a white background:
  * cut the machine out (AI mask from rembg, refined so thin rods and handles survive)
  * remove the white fringe left around the edges
  * auto-level, add a little contrast/colour and sharpen
  * write a transparent cut-out and a consistent "studio" shot
    (soft grey backdrop, centred, with a natural ground shadow)
Technical drawings are kept as clean line art on white; real photos are colour-graded.

Usage (needs numpy, pillow, opencv):
  python process_images.py <raw_dir> <mask_dir> <out_dir> <meta_json> [only_key ...]
"""
import glob
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

RAW, MASKS, OUT, META = sys.argv[1:5]
ONLY = set(sys.argv[5:])
os.makedirs(OUT, exist_ok=True)

STUDIO = 1000
BG_TOP = np.array([246, 246, 244], np.float32)
BG_BOTTOM = np.array([232, 233, 234], np.float32)


def studio_background(size):
    h = w = size
    y = np.linspace(0, 1, h)[:, None, None]
    bg = BG_TOP * (1 - y) + BG_BOTTOM * y
    bg = np.repeat(bg, w, axis=1)
    # soft spotlight behind the product
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w * 0.5) / (w * 0.55)) ** 2 + ((yy - h * 0.42) / (h * 0.5)) ** 2)
    light = np.clip(1 - d, 0, 1)[..., None] ** 1.6 * 9
    return np.clip(bg + light, 0, 255)


BG = studio_background(STUDIO)


def classify(rgb):
    a = rgb.astype(np.int16)
    border = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    white_border = ((border.min(axis=1) > 228) & ((border.max(axis=1) - border.min(axis=1)) < 20)).mean()
    if white_border < 0.75:
        return "photo"
    nonwhite = a.min(axis=2) < 225
    ys, xs = np.where(nonwhite)
    if len(ys) == 0:
        return "photo"
    bbox_area = (ys.max() - ys.min() + 1) * (xs.max() - xs.min() + 1)
    fill = nonwhite.sum() / bbox_area
    sat = (a.max(axis=2) - a.min(axis=2))[nonwhite].mean()
    if fill < 0.16 and sat < 30:
        return "drawing"
    return "cutout"


def refine_alpha(rgb, mask):
    m = mask.astype(np.float32) / 255.0
    a = rgb.astype(np.float32)
    # how far each pixel is from paper-white -> recovers thin dark parts the model softened
    darkness = np.clip((236 - a.min(axis=2)) / 36.0, 0, 1)
    sat = (a.max(axis=2) - a.min(axis=2))
    colourful = np.clip((sat - 18) / 30.0, 0, 1)
    detail = np.maximum(darkness, colourful)
    near = cv2.dilate((m > 0.35).astype(np.uint8), np.ones((15, 15), np.uint8)).astype(np.float32)
    near = cv2.GaussianBlur(near, (0, 0), 3)
    alpha = np.maximum(m, detail * near * 0.95)
    # kill faint floor shadows far below the machine body: they look like smudges on new backgrounds
    alpha[alpha < 0.06] = 0
    alpha = cv2.GaussianBlur(alpha, (0, 0), 0.6)
    return np.clip(alpha, 0, 1)


def decontaminate(rgb, alpha):
    """Remove the white matte from semi-transparent edge pixels."""
    a = alpha[..., None]
    c = rgb.astype(np.float32)
    fg = (c - (1 - a) * 255.0) / np.maximum(a, 0.05)
    fg = np.where(a > 0.98, c, fg)
    return np.clip(fg, 0, 255)


def enhance(rgb, alpha=None, strength=1.0):
    c = rgb.astype(np.float32)
    sel = (alpha > 0.9) if alpha is not None else np.ones(c.shape[:2], bool)
    if sel.sum() > 500:
        lo = np.percentile(c[sel], 0.6, axis=0)
        hi = np.percentile(c[sel], 99.6, axis=0)
        lo = np.minimum(lo, 40)
        hi = np.maximum(hi, 215)
        stretched = (c - lo) / np.maximum(hi - lo, 1) * 255.0
        c = c * (1 - 0.55 * strength) + stretched * 0.55 * strength
    im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    im = ImageEnhance.Contrast(im).enhance(1 + 0.07 * strength)
    im = ImageEnhance.Color(im).enhance(1 + 0.12 * strength)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=int(65 * strength), threshold=2))
    return np.asarray(im).astype(np.float32)


def save_webp(img, path, q=82):
    img.save(path, "WEBP", quality=q, method=6)


def trim_rgba(rgba, pad=6):
    a = np.asarray(rgba)[..., 3]
    ys, xs = np.where(a > 10)
    if len(ys) == 0:
        return rgba
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad + 1, rgba.width), min(ys.max() + pad + 1, rgba.height))
    return rgba.crop(box)


def studio_shot(cut):
    """Place a trimmed RGBA cut-out on the studio backdrop with a ground shadow."""
    w, h = cut.size
    max_w, max_h = STUDIO * 0.80, STUDIO * 0.74
    s = min(max_w / w, max_h / h)
    nw, nh = max(int(w * s), 1), max(int(h * s), 1)
    obj = cut.resize((nw, nh), Image.LANCZOS)
    x = (STUDIO - nw) // 2
    base_y = int(STUDIO * 0.86)
    y = base_y - nh
    canvas = Image.fromarray(BG.astype(np.uint8)).convert("RGBA")
    # ground shadow: wide soft ellipse + tight contact shadow from the object's footprint
    sh = Image.new("L", (STUDIO, STUDIO), 0)
    sh_np = np.zeros((STUDIO, STUDIO), np.float32)
    cv2.ellipse(sh_np, (STUDIO // 2, base_y), (int(nw * 0.46), max(int(nw * 0.045), 8)), 0, 0, 360, 1.0, -1)
    sh_np = cv2.GaussianBlur(sh_np, (0, 0), 18) * 0.28
    foot = np.asarray(obj)[..., 3].astype(np.float32) / 255.0
    rows = foot[-max(int(nh * 0.05), 3):].max(axis=0)
    contact = np.zeros_like(sh_np)
    contact[base_y - 3:base_y + 3, x:x + nw] = rows[None, :]
    contact = cv2.GaussianBlur(contact, (0, 0), 6) * 0.35
    sh_np = np.clip(sh_np + contact, 0, 0.6)
    shadow = Image.fromarray((sh_np * 255).astype(np.uint8))
    dark = Image.new("RGBA", (STUDIO, STUDIO), (30, 32, 36, 255))
    canvas = Image.composite(dark, canvas, shadow)
    canvas.alpha_composite(obj, (x, y))
    return canvas.convert("RGB")


def is_detail_crop(alpha):
    """True when the subject is cut off by straight frame edges on two or more sides
    (a close-up crop). Those look wrong as floating cut-outs, so they keep their framing."""
    ys, xs = np.nonzero(alpha > 0.5)
    if len(ys) == 0:
        return False
    b = alpha[ys.min():ys.max() + 1, xs.min():xs.max() + 1] > 0.5
    sides = [b[:4].any(0).mean(), b[-4:].any(0).mean(), b[:, :4].any(1).mean(), b[:, -4:].any(1).mean()]
    return sum(f > 0.75 for f in sides) >= 2


def process_product(path, key, meta):
    rgb = np.asarray(Image.open(path).convert("RGB"))
    kind = classify(rgb)
    out = {}
    if kind == "cutout":
        mpath = os.path.join(MASKS, key + ".png")
        mask = np.asarray(Image.open(mpath).convert("L").resize((rgb.shape[1], rgb.shape[0])))
        alpha = refine_alpha(rgb, mask)
        if alpha.mean() < 0.01 or is_detail_crop(alpha):
            kind = "photo"
    if kind == "cutout":
        fg = decontaminate(rgb, alpha)
        fg = enhance(fg, alpha)
        rgba = np.dstack([np.clip(fg, 0, 255), alpha * 255]).astype(np.uint8)
        cut = trim_rgba(Image.fromarray(rgba, "RGBA"))
        # gentle upscale for small subjects so they stay crisp at card size
        long_side = max(cut.size)
        if long_side < 900:
            s = min(900 / long_side, 1.8)
            cut = cut.resize((int(cut.width * s), int(cut.height * s)), Image.LANCZOS)
            cut = cut.filter(ImageFilter.UnsharpMask(radius=1.2, percent=40, threshold=2))
        c = cut.copy()
        c.thumbnail((1000, 1000), Image.LANCZOS)
        save_webp(c, os.path.join(OUT, f"{key}-cut.webp"), q=84)
        st = studio_shot(cut)
    elif kind == "drawing":
        im = Image.fromarray(rgb)
        a = np.asarray(im.convert("L"))
        ys, xs = np.where(a < 225)
        im = im.crop((max(xs.min() - 20, 0), max(ys.min() - 20, 0), min(xs.max() + 20, im.width), min(ys.max() + 20, im.height)))
        im = ImageEnhance.Contrast(im).enhance(1.15).filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=1))
        st = Image.new("RGB", (STUDIO, STUDIO), (255, 255, 255))
        im.thumbnail((int(STUDIO * 0.88), int(STUDIO * 0.88)), Image.LANCZOS)
        st.paste(im, ((STUDIO - im.width) // 2, (STUDIO - im.height) // 2))
    else:  # photo: colour-grade and fit the whole frame on a matching backdrop
        # drop plain white bands above/below or beside the photo (letterboxing)
        g = rgb.min(axis=2)
        rows = np.where((g > 235).mean(axis=1) < 0.97)[0]
        cols = np.where((g > 235).mean(axis=0) < 0.97)[0]
        if len(rows) and len(cols):
            rgb = rgb[rows.min():rows.max() + 1, cols.min():cols.max() + 1]
        fg = enhance(rgb, None, 0.8)
        im = Image.fromarray(np.clip(fg, 0, 255).astype(np.uint8))
        def light_band(arr, inset):
            a = arr[inset:arr.shape[0] - inset, inset:arr.shape[1] - inset].astype(np.int16)
            band = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
            return (band.min(axis=1) > 215).mean() > 0.6
        light_border = light_band(rgb, 0)
        if not light_border:  # thin dark frame around a white mat: drop the frame
            inset = max(4, int(min(rgb.shape[:2]) * 0.025))
            if light_band(rgb, inset):
                light_border = True
                im = im.crop((inset, inset, im.width - inset, im.height - inset))
        if light_border:
            st = Image.new("RGB", (STUDIO, STUDIO), (255, 255, 255))
            g = np.asarray(im.convert("L"))
            ys, xs = np.where(g < 228)
            if len(ys):  # trim the white margin around the actual photo
                im = im.crop((max(xs.min() - 6, 0), max(ys.min() - 6, 0), min(xs.max() + 7, im.width), min(ys.max() + 7, im.height)))
        else:
            s = min(im.size)
            st = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2)).resize((STUDIO, STUDIO))
            st = ImageEnhance.Brightness(st.filter(ImageFilter.GaussianBlur(40))).enhance(0.55)
        box = int(STUDIO * 0.92)
        k = min(box / im.width, box / im.height, 2.6)  # fit the frame, upscaling small photos
        fit = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
        if k > 1.2:
            fit = fit.filter(ImageFilter.UnsharpMask(radius=1.6, percent=45, threshold=2))
        st.paste(fit, ((STUDIO - fit.width) // 2, (STUDIO - fit.height) // 2))
    save_webp(st, os.path.join(OUT, f"{key}-1000.webp"), q=80)
    for size in (600, 360):
        save_webp(st.resize((size, size), Image.LANCZOS), os.path.join(OUT, f"{key}-{size}.webp"), q=80)
    out["kind"] = kind
    out["cut"] = kind == "cutout"
    meta[key] = out


def main():
    meta = json.load(open(META)) if os.path.exists(META) and ONLY else {}
    files = sorted(glob.glob(os.path.join(RAW, "*")))
    for f in files:
        key = os.path.splitext(os.path.basename(f))[0]
        if key.startswith("2020_07_"):
            continue
        if ONLY and key not in ONLY:
            continue
        try:
            process_product(f, key, meta)
        except Exception as e:  # keep going; report at the end
            print("FAILED", key, e, flush=True)
    json.dump(meta, open(META, "w"), indent=1, sort_keys=True)
    kinds = {}
    for v in meta.values():
        kinds[v["kind"]] = kinds.get(v["kind"], 0) + 1
    print("processed", len(meta), kinds)


if __name__ == "__main__":
    main()
