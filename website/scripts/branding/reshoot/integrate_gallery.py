"""Copy finished gallery re-shoots into the website and update image-meta.json.

Gallery requests carry a mode: 'front' and 'acc' are studio cut-outs (cut + three sizes),
'detail' close-ups keep their soft background (three sizes only, no cut-out).
"""
import json, os, shutil
R = os.environ.get('RESHOOT_DIR', 'work')
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')
P = f'{W}/public/images/p'
req = json.load(open(f'{R}/requests.json'))
mp = f'{W}/src/data/image-meta.json'
meta = json.load(open(mp))
n = changed = removed = 0
missing = []
for o in req:
    k, detail = o['key'], o['mode'] == 'detail'
    sufs = ('1000', '600', '360') if detail else ('cut', '1000', '600', '360')
    files = [f'{R}/final/{k}-{s}.webp' for s in sufs]
    gone = [f for f in files if not os.path.exists(f)]
    if gone:
        missing += gone
        continue
    for f, s in zip(files, sufs):
        shutil.copyfile(f, f'{P}/{k}-{s}.webp')
        n += 1
    if detail and os.path.exists(f'{P}/{k}-cut.webp'):
        os.remove(f'{P}/{k}-cut.webp')
        removed += 1
    want = {'cut': False, 'kind': 'photo'} if detail else {'cut': True, 'kind': 'cutout'}
    if meta.get(k) != want:
        meta[k] = want
        changed += 1
with open(mp, 'w') as fh:
    json.dump(meta, fh, indent=1, sort_keys=True)
print('copied', n, 'files for', len(req), 'requests; meta changed', changed, '; stale cut-outs removed', removed,
      '; missing', missing)
