"""Write the source image for each key (laser collage cropped to its machine photo)."""
import sys
from PIL import Image
keys = [l.strip() for l in open(sys.argv[1]) if l.strip()]
raw, out = sys.argv[2], sys.argv[3]
SRC_CROP = {'2025_12_fibre-laser-cutting-machine-a': (14, 14, 736, 550)}
for k in keys:
    im = Image.open(f'{raw}/{k}.jpg').convert('RGB')
    if k in SRC_CROP:
        im = im.crop(SRC_CROP[k])
    im.save(f'{out}/{k}.png')
