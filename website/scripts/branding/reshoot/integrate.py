"""Copy the finished re-shoots into the website and mark them as cut-outs in image-meta.json."""
import json, os, shutil, sys
R = os.environ.get('RESHOOT_DIR', 'work')
PILOT = os.environ.get('PILOT_DIR', f'{R}/pilot')
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')
req = json.load(open(f'{R}/requests.json'))
keys = {o['key'] for o in req}
srcs = [(f'{R}/final', k) for k in keys]
pilot = ['2020_04_nirav-c-type-power-press', '2025_04_CNC-Servo-Electric-Press-brake',
         '2025_09_hydraulic-radial-drill-machine-z3050x16-1-1']
srcs += [(PILOT, k) for k in pilot]
missing = []
n = 0
for d, k in srcs:
    for suf in ('cut', '1000', '600', '360'):
        f = f'{d}/{k}-{suf}.webp'
        if not os.path.exists(f):
            missing.append(f)
            continue
        shutil.copyfile(f, f'{W}/public/images/p/{k}-{suf}.webp')
        n += 1
mp = f'{W}/src/data/image-meta.json'
meta = json.load(open(mp))
changed = 0
for _, k in srcs:
    if meta.get(k) != {'cut': True, 'kind': 'cutout'}:
        meta[k] = {'cut': True, 'kind': 'cutout'}
        changed += 1
json.dump(meta, open(mp, 'w'), indent=1, sort_keys=True)
print('copied', n, 'files for', len(srcs), 'keys; meta changed', changed, '; missing', missing)
