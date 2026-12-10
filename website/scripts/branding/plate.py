"""Render a photoreal brushed-steel Nirav Machines India nameplate (RGBA).

The plate is drawn large (supersampled) and lit from the top-left:
  * brushed stainless base with streaks and a soft specular band
  * bevelled rounded edge, engraved inner border line
  * the N mark in red/green enamel, slightly raised and glossy
  * NIRAV / MACHINES INDIA in deep-etched charcoal lettering
  * four domed hex-socket screws
render_plate(width, aspect, seed) -> PIL.Image RGBA
"""
import re

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'
FONT_SEMI = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
LOGO_SVG = '/home/user/Nirav_Machines_India/website/public/images/brand/n-mark.svg'

RED_TOP, RED_BOT = np.array([238, 74, 66.]), np.array([206, 28, 36.])
GRN_TOP, GRN_BOT = np.array([44, 150, 78.]), np.array([12, 108, 56.])


def logo_polys():
    svg = open(LOGO_SVG).read()
    paths = re.findall(r'\sd="([^"]+)"', svg)
    polys = []
    for d in paths:
        pts = [(float(x), float(y)) for x, y in re.findall(r'(-?[\d.]+),(-?[\d.]+)', d)]
        polys.append(pts)
    return polys  # [red, green], viewBox 503 x 501


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def rounded_rect_sdf(h, w, r):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = (w - 1) / 2, (h - 1) / 2
    qx = np.abs(xx - cx) - (w / 2 - r)
    qy = np.abs(yy - cy) - (h / 2 - r)
    outside = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2)
    inside = np.minimum(np.maximum(qx, qy), 0)
    return outside + inside - r  # <0 inside


def brushed(h, w, rng, base=200.0):
    n = rng.normal(0, 1, (h, w)).astype(np.float32)
    k = max(int(w * 0.18) | 1, 3)
    streak = cv2.blur(n, (k, 1))
    fine = cv2.blur(rng.normal(0, 1, (h, w)).astype(np.float32), (max(int(w * 0.02) | 1, 3), 1))
    streak = streak / (streak.std() + 1e-6) * 3.2 + fine / (fine.std() + 1e-6) * 2.2
    # very slow row-wise variation, like a real grained sheet
    rows = cv2.GaussianBlur(rng.normal(0, 1, (h, 1)).astype(np.float32), (0, 0), h * 0.01 + 1)
    rows = rows / (rows.std() + 1e-6) * 2.0
    return base + streak + rows


def mask_from_draw(h, w, fn):
    m = Image.new('L', (w, h), 0)
    fn(ImageDraw.Draw(m))
    return np.asarray(m).astype(np.float32) / 255.0


def emboss_shading(mask, radius, light=(-0.6, -0.8)):
    """Height from a blurred mask -> (lit, shadowed) terms for a raised/engraved look."""
    hgt = cv2.GaussianBlur(mask, (0, 0), radius)
    gy, gx = np.gradient(hgt)
    s = -(gx * light[0] + gy * light[1])
    s = s / (np.abs(s).max() + 1e-6)
    return s


def render_plate(width=2400, aspect=3.0, seed=7, tone=1.0):
    rng = np.random.default_rng(seed)
    W = int(width)
    H = int(round(W / aspect))
    r = H * 0.075
    sdf = rounded_rect_sdf(H, W, r)
    aa = 1.5
    alpha = np.clip(0.5 - sdf / aa, 0, 1)

    # --- base metal -----------------------------------------------------------
    metal = brushed(H, W, rng, 196.0 * tone)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # broad vertical falloff (top brighter) + a soft diagonal specular sheen
    metal += (0.5 - yy / H) * 16
    diag = (xx / W) * 0.85 + (yy / H) * 0.55
    metal += np.exp(-((diag - 0.48) / 0.16) ** 2) * 22
    metal += np.exp(-((diag - 0.92) / 0.05) ** 2) * 7

    # --- bevelled edge ----------------------------------------------------------
    bevel_w = H * 0.045
    d_in = np.clip(-sdf, 0, None)
    bev = 1 - smoothstep(0, bevel_w, d_in)  # 1 at the rim, 0 inside
    # edge normal direction from the sdf gradient
    gy, gx = np.gradient(sdf)
    nlen = np.sqrt(gx ** 2 + gy ** 2) + 1e-6
    nx, ny = gx / nlen, gy / nlen
    lightdot = -(nx * -0.55 + ny * -0.83)  # light from top-left
    metal += bev * lightdot * 46
    metal += bev * 6
    # thin dark outer lip
    metal -= (1 - smoothstep(0, 2.5, d_in)) * 40

    # --- engraved border line -----------------------------------------------------
    inset = H * 0.165
    lw = max(H * 0.011, 2)
    line = (np.abs(sdf + inset) < lw / 2).astype(np.float32)
    line = cv2.GaussianBlur(line, (0, 0), 0.8)
    ls = emboss_shading(line, 1.6)
    metal -= line * 58
    metal += np.clip(-ls, 0, 1) * 30 * smoothstep(-inset - lw * 2, -inset + lw * 2, sdf) * 0  # (kept subtle)
    metal += np.clip(ls, 0, None) * 0

    rgb = np.repeat(metal[..., None], 3, axis=2)
    rgb *= np.array([0.985, 1.0, 1.02], np.float32)  # faint cool cast of stainless

    # --- layout -----------------------------------------------------------------
    pad = inset + H * 0.085
    logo_h = H - 2 * pad
    logo_w = logo_h * 503 / 501
    ly0 = pad
    # centre logo + lettering as one group inside the border line
    gap_lt = H * 0.15
    avail0 = (W - 2 * inset - H * 0.26) - logo_w - gap_lt
    big0 = ImageFont.truetype(FONT_BOLD, 100)
    fb0 = min(avail0 / (big0.getlength('NIRAV') + 0.06 * 100 * 4) * 100, logo_h * 0.78)
    wb0 = ImageFont.truetype(FONT_BOLD, int(fb0)).getlength('NIRAV') + 0.06 * fb0 * 4
    lx0 = (W - (logo_w + gap_lt + wb0)) / 2
    # screws sit in the corners outside the border line? -> inside corners
    screw_r = H * 0.044
    screw_pos = [(inset + H * 0.09 + screw_r * 0.2, inset + H * 0.09 + screw_r * 0.2)]

    # --- N mark (enamel) ----------------------------------------------------------
    polys = logo_polys()
    s = logo_h / 501.0

    def poly_mask(pts):
        return mask_from_draw(H, W, lambda d: d.polygon([(lx0 + x * s, ly0 + y * s) for x, y in pts], fill=255))

    red_m = cv2.GaussianBlur(poly_mask(polys[0]), (0, 0), 0.7)
    grn_m = cv2.GaussianBlur(poly_mask(polys[1]), (0, 0), 0.7)
    t = np.clip((yy - ly0) / logo_h, 0, 1)[..., None]
    red_c = RED_TOP * (1 - t) + RED_BOT * t
    grn_c = GRN_TOP * (1 - t) + GRN_BOT * t
    enamel_m = np.clip(red_m + grn_m, 0, 1)
    es = emboss_shading(enamel_m, H * 0.006)
    # recessed cavity edge (dark ring) then glossy enamel
    ring = np.clip(cv2.GaussianBlur(enamel_m, (0, 0), H * 0.006) - enamel_m * 0.0, 0, 1)
    rgb = rgb * (1 - 0.22 * np.clip(ring - enamel_m, 0, 1)[..., None])
    enamel = red_c * red_m[..., None] + grn_c * grn_m[..., None]
    gloss = np.exp(-((diag - 0.40) / 0.10) ** 2)[..., None] * 38
    enamel = enamel + gloss + es[..., None] * 30
    rgb = rgb * (1 - enamel_m[..., None]) + enamel * enamel_m[..., None]

    # --- lettering (deep etched, charcoal fill) ---------------------------------------
    tx0 = lx0 + logo_w + gap_lt
    tx1 = tx0 + wb0 + 2
    avail = tx1 - tx0
    big = ImageFont.truetype(FONT_BOLD, 100)
    small = ImageFont.truetype(FONT_SEMI, 100)

    def text_w(font, txt, tracking):
        return font.getlength(txt) + tracking * 100 * (len(txt) - 1)

    tr_big, tr_small = 0.06, 0.16
    fb = avail / text_w(big, 'NIRAV', tr_big) * 100
    fs = avail / text_w(small, 'MACHINES INDIA', tr_small) * 100
    fb = min(fb, logo_h * 0.78)
    fs = min(fs, fb * 0.36)
    big = ImageFont.truetype(FONT_BOLD, int(fb))
    small = ImageFont.truetype(FONT_SEMI, int(fs))
    # justify the small line to the width of NIRAV, then centre the block
    wb = big.getlength('NIRAV') + tr_big * fb * 4
    sl = 'MACHINES INDIA'
    tr_small = (wb - small.getlength(sl)) / (fs * (len(sl) - 1))
    if tr_small < 0.08:
        tr_small = 0.08
        fs = fs * wb / (small.getlength(sl) + tr_small * fs * (len(sl) - 1))
        small = ImageFont.truetype(FONT_SEMI, int(fs))
        tr_small = max((wb - small.getlength(sl)) / (fs * (len(sl) - 1)), 0.0)
    tx0 = tx0 + max(avail - wb, 0) / 2
    cap_b = big.getbbox('N')
    cap_s = small.getbbox('M')
    hb = cap_b[3] - cap_b[1]
    hs = cap_s[3] - cap_s[1]
    gap = hb * 0.34
    total = hb + gap + hs
    ty = ly0 + (logo_h - total) / 2

    def draw_tracked(d, x, y, txt, font, tracking, size):
        for ch in txt:
            d.text((x, y), ch, font=font, fill=255)
            x += font.getlength(ch) + tracking * size

    def text_mask(txt, font, tracking, size, y, cap):
        return mask_from_draw(H, W, lambda d: draw_tracked(d, tx0, y - cap[1], txt, font, tracking, size))

    tm = np.clip(text_mask('NIRAV', big, tr_big, fb, ty, cap_b) + text_mask('MACHINES INDIA', small, tr_small, fs, ty + hb + gap, cap_s), 0, 1)
    tm = cv2.GaussianBlur(tm, (0, 0), 0.6)
    ts = emboss_shading(tm, H * 0.004)
    ink = np.array([34, 37, 41], np.float32)
    # engraved: light catches the lower-right wall, upper-left wall is in shade
    rgb = rgb + (np.clip(-ts, 0, 1) * 26)[..., None] * (1 - tm[..., None])
    rgb = rgb * (1 - tm[..., None]) + (ink + np.clip(ts, -1, 1)[..., None] * 8) * tm[..., None]
    # a red accent under the first letters, like the logo's red initials
    accent = mask_from_draw(H, W, lambda d: d.rectangle([tx0, ty + hb + gap * 0.42, tx0 + avail * 0.11, ty + hb + gap * 0.58], fill=255))
    accent = cv2.GaussianBlur(accent, (0, 0), 0.7)
    rgb = rgb * (1 - accent[..., None]) + (RED_BOT + 12) * accent[..., None]

    # --- screws ------------------------------------------------------------------------
    sr = screw_r
    off = H * 0.088 - sr * 0.9
    for cx, cy in [(off + sr * 0.9, off + sr * 0.9), (W - off - sr * 0.9, off + sr * 0.9), (off + sr * 0.9, H - off - sr * 0.9), (W - off - sr * 0.9, H - off - sr * 0.9)]:
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        head = np.clip(sr - d + 0.75, 0, 1)
        # contact shadow down-right
        ds = np.sqrt((xx - cx - sr * 0.18) ** 2 + (yy - cy - sr * 0.22) ** 2)
        shadow = np.clip(1 - (ds - sr * 0.9) / (sr * 0.45), 0, 1) * (1 - head)
        rgb *= (1 - 0.35 * shadow)[..., None]
        nx_ = (xx - cx) / sr
        ny_ = (yy - cy) / sr
        nz = np.sqrt(np.clip(1 - nx_ ** 2 - ny_ ** 2, 0, 1))
        lam = np.clip(-0.45 * nx_ - 0.6 * ny_ + 0.66 * nz, 0, 1)
        spec = np.clip(lam, 0, 1) ** 18
        col = 120 + lam * 110 + spec * 70
        # hex socket
        ang = np.arctan2(yy - cy, xx - cx)
        hexr = sr * 0.42 / np.cos(((ang + np.pi / 6) % (np.pi / 3)) - np.pi / 6)
        sock = np.clip(hexr - d + 0.75, 0, 1)
        col = col * (1 - sock) + (52 + 30 * np.clip(-(nx_ + ny_), 0, 1)) * sock
        rgb = rgb * (1 - head[..., None]) + np.repeat(col[..., None], 3, 2) * head[..., None]

    rgb = np.clip(rgb, 0, 255)
    out = np.dstack([rgb, alpha * 255]).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


if __name__ == '__main__':
    import sys
    im = render_plate(2400, float(sys.argv[2]) if len(sys.argv) > 2 else 3.0)
    bg = Image.new('RGBA', im.size, (90, 96, 104, 255))
    bg.alpha_composite(im)
    bg.convert('RGB').save(sys.argv[1], quality=92)
