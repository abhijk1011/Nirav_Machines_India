"""Before/after sheet: current site image vs new. usage: compare.py keys.txt new_dir out.jpg"""
import sys
from PIL import Image, ImageDraw, ImageFont
keys = [l.strip() for l in open(sys.argv[1]) if l.strip()]
new, out = sys.argv[2], sys.argv[3]
OLD = '/home/user/Nirav_Machines_India/website/public/images/p'
NAMES = {
    '2025_04_CNC-Servo-Electric-Press-brake': 'CNC Servo Electric Press Brake',
    '2020_04_nirav-c-type-power-press': 'Nirav C-Type Power Press',
    '2025_04_Hydraulic-cnc-GUilotine-Shearing-Machine': 'Hydraulic CNC Guillotine Shear',
    '2025_12_fibre-laser-cutting-machine-a': 'Fibre Laser Cutting Machine',
    '2025_08_universal-lathe-machine-gh-1860': 'Universal Lathe GH-1860',
    '2025_09_ncf-200-22': 'NCF Servo Roll Feeder',
    '2025_09_screw-air-compressor': 'Screw Air Compressor',
    '2025_04_Hydraulic-Ironworker': 'Hydraulic Ironworker',
    '2025_04_CNC-Press-Brake-2': 'CNC Press Brake',
    '2025_09_hydraulic-radial-drill-machine-z3050x16-1-1': 'Hydraulic Radial Drill Z3050',
}
C, T = 540, 54
F = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', 22)
Fs = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Medium.otf', 17)
rows = (len(keys) + 1) // 2
sh = Image.new('RGB', (C * 4 + 30, rows * (C + T) + 10), (255, 255, 255))
d = ImageDraw.Draw(sh)
for i, k in enumerate(keys):
    r, c = i // 2, i % 2
    x = c * (C * 2 + 30); y = r * (C + T) + 10
    d.text((x + 8, y + 6), f'{i + 1}. {NAMES.get(k, k)}', font=F, fill=(20, 22, 26))
    for j, (lab, path) in enumerate([('Before', f'{OLD}/{k}-1000.webp'), ('After', f'{new}/{k}-1000.webp')]):
        im = Image.open(path).convert('RGB').resize((C - 8, C - 8), Image.LANCZOS)
        sh.paste(im, (x + j * C + 4, y + T - 14))
        col = (120, 124, 130) if j == 0 else (15, 107, 58)
        d.text((x + j * C + 14, y + T - 4), lab.upper(), font=Fs, fill=col)
sh.save(out, quality=86)
print(sh.size)
