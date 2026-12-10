"""review.py out.jpg idx... -> rows: original | finished studio shot | plate close-up"""
import json, sys, os
from PIL import Image, ImageDraw, ImageFont
R = os.environ.get('RESHOOT_DIR', 'work')  # working folder: gen/, mask/, final/, check/
U = {r['idx']: r for r in json.load(open(f'{R}/uniq.json'))}
F = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf', 18)
out, ids = sys.argv[1], [int(x) for x in sys.argv[2:]]
T = 420; P = 300
rows = []
for i in ids:
    u = U[i]
    a = Image.open(u['raw']).convert('RGB'); a.thumbnail((T, T))
    fp = f'{R}/final/{u["key"]}-1000.webp'
    b = Image.open(fp).convert('RGB') if os.path.exists(fp) else Image.new('RGB', (T, T), (255, 200, 200))
    b = b.resize((T, T))
    cp = f'{R}/check/{i}-plate.jpg'
    c = Image.open(cp).convert('RGB') if os.path.exists(cp) else Image.new('RGB', (P, 150), (235, 235, 235))
    c.thumbnail((P * 1.6, T))
    info = json.load(open(f'{R}/check/{i}-info.json')) if os.path.exists(f'{R}/check/{i}-info.json') else {}
    row = Image.new('RGB', (T * 2 + int(P * 1.6) + 40, T + 30), 'white')
    d = ImageDraw.Draw(row)
    d.text((6, 4), f"{i}  {u['name'][:60]}   asp={info.get('aspect')} fill={info.get('fill')} other={info.get('magenta_elsewhere')}", font=F, fill=(200, 0, 0))
    row.paste(a, (0 + (T - a.width) // 2, 30)); row.paste(b, (T + 20, 30)); row.paste(c, (2 * T + 40, 30))
    rows.append(row)
S = Image.new('RGB', (rows[0].width, sum(r.height for r in rows)), 'white')
y = 0
for r in rows:
    S.paste(r, (0, y)); y += r.height
S.save(out, quality=82)
print(out, S.size)
