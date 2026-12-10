"""Zoomed view of part of a source image with a labelled pixel grid.
usage: grid.py src.png x0 y0 x1 y1 zoom step out.jpg"""
import sys
from PIL import Image, ImageDraw
src = sys.argv[1]; x0, y0, x1, y1, z, step = map(int, sys.argv[2:8]); out = sys.argv[8]
im = Image.open(src).convert('RGB').crop((x0, y0, x1, y1))
im = im.resize((im.width * z, im.height * z), Image.LANCZOS)
d = ImageDraw.Draw(im)
for x in range((x0 // step + 1) * step, x1, step):
    X = (x - x0) * z
    d.line([(X, 0), (X, im.height)], fill=(255, 0, 255), width=1)
    d.text((X + 2, 2), str(x), fill=(255, 0, 255))
for y in range((y0 // step + 1) * step, y1, step):
    Y = (y - y0) * z
    d.line([(0, Y), (im.width, Y)], fill=(0, 160, 255), width=1)
    d.text((2, Y + 2), str(y), fill=(0, 160, 255))
im.save(out, quality=88)
