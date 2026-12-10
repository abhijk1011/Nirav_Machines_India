"""Contact sheet of studio shots. usage: sheet.py keys.txt dir out.jpg [cols]"""
import sys
from PIL import Image, ImageDraw
keys = [l.strip() for l in open(sys.argv[1]) if l.strip()]
d, out = sys.argv[2], sys.argv[3]
cols = int(sys.argv[4]) if len(sys.argv) > 4 else 5
W = 480
rows = (len(keys) + cols - 1) // cols
sh = Image.new('RGB', (W * cols, W * rows), 'white'); dr = ImageDraw.Draw(sh)
for i, k in enumerate(keys):
    try:
        im = Image.open(f'{d}/{k}-1000.webp').convert('RGB').resize((W, W), Image.LANCZOS)
    except FileNotFoundError:
        continue
    sh.paste(im, ((i % cols) * W, (i // cols) * W)); dr.text(((i % cols) * W + 6, (i // cols) * W + 6), str(i), fill='red')
sh.save(out, quality=86)
