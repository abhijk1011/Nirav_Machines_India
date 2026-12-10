"""Gallery close-ups ('detail' mode): no cut-out and no nameplate.

Reads $RESHOOT_DIR/gen_d/<idx>.png and writes final/<key>-1000/600/360.webp (centre square crop).
usage: RESHOOT_DIR=work python finish_detail.py idx [idx ...]
"""
import json, os, sys
from PIL import Image
R = os.environ.get('RESHOOT_DIR', 'work')
REQ = {o['idx']: o for o in json.load(open(f'{R}/requests.json'))}
os.makedirs(f'{R}/final', exist_ok=True)
for a in sys.argv[1:]:
    i = int(a)
    o = REQ[i]
    assert o['mode'] == 'detail', f'{i} is not a detail item'
    im = Image.open(f'{R}/gen_d/{i}.png').convert('RGB')
    w, h = im.size
    s = min(w, h)
    im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
    for size, q in ((1000, 82), (600, 80), (360, 80)):
        im.resize((size, size), Image.LANCZOS).save(f"{R}/final/{o['key']}-{size}.webp", 'WEBP', quality=q, method=6)
    print('ok', i, o['key'])
