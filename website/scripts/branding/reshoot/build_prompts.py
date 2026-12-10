"""Build one Nano Banana 3 request per product main photo -> $RESHOOT_DIR/requests.json"""
import json
import os

import numpy as np
from PIL import Image

R = os.environ.get('RESHOOT_DIR', 'work')  # working folder: gen/, mask/, final/, check/
SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'public', 'images', 'p')
uniq = json.load(open(f'{R}/uniq.json'))
DONE = {25, 53, 83}  # pilot

T = {}
def put(t, ids):
    for i in ids:
        T[i] = t
put('lathe', [11, 12, 15, 16, 20, 30, 35, 36, 37, 43, 65, 66, 67, 72, 73, 74, 105, 110, 111, 112, 121])
put('cnc', [18, 19, 22])
put('mill', [23, 75, 103, 113, 114, 115, 117, 118, 124])
put('drill', [0, 1, 2, 6, 9, 90, 91, 122, 96])
put('radial', [8, 31, 54, 98, 99])
put('press', [44, 50, 84, 85, 93, 119])
put('fly', [28, 106, 107])
put('brake', [24, 46, 56, 57, 58, 80])
put('manual', [5, 32, 33, 39, 69, 87, 89, 116, 70])
put('roll', [29, 49, 51, 52, 55, 71, 78, 76])
put('iron', [41, 48, 77, 95])
put('grind', [17, 21, 60, 61, 104, 108, 109])
put('saw', [14, 38, 45, 47])
put('comp', [13, 100, 102])
put('coil', [3, 4, 7, 42, 59, 79, 81, 82, 101, 123])
put('weld', [10, 88, 94, 97, 120])
put('laser', [62, 63, 64])
put('shape', [27, 86])
put('acc', [26, 34, 92, 40, 68])

G = 'one thin deep-green (#0F6B3A) stripe'
HINT = {  # accents, plate location
    'lathe': (f'Red (#E3222B) on the chuck guard and the headstock end gear cover; {G} running along the front of the bed stand or cabinet base.',
              'the front of the stand or cabinet below the headstock (or the headstock front if there is no stand)'),
    'cnc': (f'Red (#E3222B) on the sliding door frame edges or the end covers of the enclosure; {G} running across the front below the doors.',
            'the front of the enclosure base, near the operator side'),
    'mill': (f'Red (#E3222B) on the motor and belt cover of the head (or the overarm end cover); {G} running along the front of the knee or base.',
             'the side of the column facing the camera, at chest height'),
    'drill': (f'Red (#E3222B) on the side covers of the drilling or tapping head; {G} running along the front of the base or around the column foot.',
              'the front of the head below the motor, or the front of the base if the head is crowded'),
    'radial': (f'Red (#E3222B) on the side covers of the drilling head; {G} running along the front face of the radial arm.',
               'the flat front face of the arm housing next to the column'),
    'press': (f'Red (#E3222B) on the flywheel or gear guard; {G} running across the front of the upper frame.',
              'the upper front of the frame'),
    'fly': (f'Red (#E3222B) on the fly arm and its weight balls; {G} running across the front of the base.',
            'the front face of the body'),
    'brake': (f'Red (#E3222B) on the side guard doors or the side frame covers; {G} running along the full length of the ram or upper beam.',
              'the centre of the upper beam'),
    'manual': (f'Red (#E3222B) on the counterweights, end housings or main levers; {G} running along the main front beam.',
               'the centre of the main front beam or frame'),
    'roll': (f'Red (#E3222B) on the gear and drive covers or the side housing; {G} running along the base or housing front.',
             'the side housing or cabinet facing the camera'),
    'iron': (f'Red (#E3222B) on the main tool guards and covers; {G} running along the body.',
             'the main body side panel facing the camera'),
    'grind': (f'Red (#E3222B) on the grinding wheel guard; {G} running along the front of the base.',
              'the front of the base'),
    'saw': (f'Red (#E3222B) on the blade wheel covers of the saw bow; {G} running along the front of the base.',
            'the front of the base'),
    'comp': (f'Red (#E3222B) on the belt guard or motor cowl; {G} running around the tank or along the frame.',
             'the side of the tank or the cabinet front'),
    'coil': (f'Red (#E3222B) on the reel arms, guards or covers; {G} running along the cabinet or frame base.',
             'the front of the main cabinet or frame'),
    'weld': (f'Red (#E3222B) on the side panels or covers of the cabinet; copper arms and electrodes stay copper; {G} running across the cabinet front.',
             'the front of the cabinet'),
    'laser': (f'Red (#E3222B) on the door frames or side panels of the enclosure or cabinet; {G} running along the front of the bed or cabinet.',
              'the front of the bed or cabinet'),
    'shape': (f'Red (#E3222B) on the gear and drive covers; {G} running along the front of the base.',
              'the side of the main body facing the camera'),
}

SUBJ = {  # override subject wording, extra notes, aspect
    3: dict(subj='2-in-1 straightener feeder', note='Show only the machine; ignore the dark poster background and its text.'),
    4: dict(subj='2-in-1 uncoiler leveler'),
    5: dict(subj='3-in-1 combination shear, brake and roll machine'),
    7: dict(subj='pneumatic air feeder for press lines', note='Show only the feeder unit; ignore the caption.'),
    9: dict(subj='automatic pitch control tapping machine'),
    13: dict(subj='high-pressure booster air compressor on a horizontal tank'),
    21: dict(subj='CNC centerless grinding machine with its coolant unit', note='Keep the separate coolant/chiller unit beside it.'),
    24: dict(subj='CNC hydraulic press brake'),
    27: dict(subj='cone pulley drive shaping machine'),
    28: dict(subj='double column hand fly press', note='The reference is small: keep the exact frame shape, screw, fly arm and base.'),
    40: dict(subj='set of six black beading rollers'),
    42: dict(subj='heavy duty swing-shear cut-to-length line (decoiler, leveler, servo feeder, swing shear and stacking table in a row)',
              note='Show the whole line in one shot from a higher three-quarter angle, everything aligned in a row.', aspect='16:9'),
    59: dict(subj='JM3 straightener machine', note='Show only the machine; ignore the poster background and its text.'),
    62: dict(subj='fibre laser sheet cutting machine with its open bed, gantry, enclosure cabinet and controller',
              note='Show only the large cutting machine from the top photo; ignore the inset close-up photos, the factory background and the captions.', aspect='16:9'),
    63: dict(subj='family of three fibre laser marking machines: the desktop model with its PC monitor, the hand-held model and the split model',
              note='Arrange the three models together as one product family, desktop model in front-centre; ignore the captions.', aspect='16:9'),
    64: dict(subj='CNC fibre laser welding machine with its welding head, monitor and work table cabinet',
              note='Show only the main machine; ignore the inset photos and captions.'),
    68: dict(subj='family of four manual pipe benders (two hand benders and two benders on stands)',
              note='Arrange the four benders together; ignore the captions and sizes text.', aspect='16:9'),
    69: dict(subj='manual slip rolling machine on its stand', note='Show only the main machine; ignore the small inset photos.'),
    79: dict(subj='motorized twin decoiler / re-coiler with two reel arms', note='Ignore the captions.'),
    81: dict(subj='NCF servo roll feeder with its separate control cabinet', note='Show the feeder and its cabinet; ignore the poster background.'),
    82: dict(subj='3-in-1 decoiler straightener feeder line', note='Show only the machine line; ignore the poster background and its text.', aspect='16:9'),
    86: dict(subj='vertical slotting machine', note='Show only the machine; ignore the workshop background.'),
    88: dict(subj='pedal operated spot welding machine', note='Ignore the caption text.'),
    91: dict(subj='pitch control tapping machine', note='Show only the machine; ignore the workshop background.'),
    94: dict(subj='pneumatic spot welding machine with its control panel', note='Ignore the caption text.'),
    96: dict(subj='servo electric tapping machine: an articulated tapping arm mounted on a steel work table',
              note='Show the tapping arm on its table only; ignore the screenshot of the controller settings.', aspect='3:4'),
    97: dict(subj='projection welding machine with its separate digital control unit'),
    101: dict(subj='pair of high speed roller feeders (a compact model and a larger model)',
              note='Show both feeders side by side; ignore the captions.', aspect='4:3'),
    102: dict(subj='screw air compressor mounted on a horizontal air receiver tank',
               note='Show only the compressor package; ignore the workshop background.'),
    104: dict(subj='precision universal cylindrical grinding machine', note='Ignore the small inset photos of accessories.', aspect='16:9'),
    120: dict(subj='micro wire butt welding machine', note='Ignore the specification text beside it.', aspect='1:1'),
    123: dict(subj='servo zigzag feeder line (decoiler, straightener and zigzag feeder)',
               note='Show only the machine line; ignore the poster background and its text.', aspect='16:9'),
}

ACC = {
    26: 'Create a premium, photorealistic studio product photograph of the same set of compressed-air filter housings and replacement cartridges, arranged neatly as a group. Housings in clean off-white with a few red (#E3222B) top caps; cartridges keep their real materials; gauges realistic.',
    34: 'Create a premium, photorealistic studio product photograph of the same pneumatic FRL unit (filter, regulator and lubricator assembly). Keep the clear bowls clear and the gauge realistic; body in clean off-white with the adjusting knob in red (#E3222B).',
    92: 'Create a premium, photorealistic studio product photograph of the same gravity-feed spray gun with its aluminium cup. Keep the polished metal realistic; add a neatly coiled red (#E3222B) air hose beside it.',
    40: 'Create a premium, photorealistic studio product photograph of the same set of six black beading rollers, neatly arranged. Keep their exact shapes, grooves, bores and keyways; deep black oxide finish.',
    68: None,
}

TAIL = ('No logos, lettering, model numbers, words or brand names anywhere. Seamless light-grey studio backdrop, '
        'soft large key light from upper left, gentle fill, soft realistic contact shadow on the floor, crisp focus, true-to-life materials.')


def aspect_for(r):
    k = r['key']
    try:
        a = np.asarray(Image.open(f'{SITE}/{k}-cut.webp'))[..., 3]
        ys, xs = np.where(a > 20)
        ratio = (xs.max() - xs.min()) / (ys.max() - ys.min())
    except Exception:
        ratio = 1.25
    if ratio >= 2.0:
        return '16:9', ratio
    if ratio >= 1.45:
        return '3:2', ratio
    if ratio >= 1.15:
        return '4:3', ratio
    if ratio >= 0.87:
        return '1:1', ratio
    if ratio >= 0.7:
        return '3:4', ratio
    return '2:3', ratio


def prompt_for(r):
    i = r['idx']
    t = T[i]
    s = SUBJ.get(i, {})
    subj = s.get('subj', r['name'].lower())
    note = s.get('note', '')
    if t == 'acc' and ACC.get(i):
        return (f'Use the reference photo as the exact subject. {ACC[i]} {note} No nameplate. {TAIL}'), False
    acc, plate = HINT[t] if t != 'acc' else HINT['manual']
    group = 'family' in subj or 'pair of' in subj or 'set of' in subj
    plate_line = (f'Nameplate placeholder: on {plate}{" of the largest unit only" if group else ""}, one flat rectangle about three times as wide as it is tall, '
                  'sized like a real machine nameplate, rendered as solid flat matte magenta (#FF00FF) with crisp straight edges, flush on the surface, '
                  'no screws, no text. Nothing else in the image is magenta or pink.')
    p = (f'Use the machine in the reference photo as the exact subject: a {subj}. {note} '
         'Create a premium, photorealistic studio product photograph of this same machine for a high-end industrial catalogue. '
         'Keep its real construction identical: overall shape and proportions, every assembly, guard, control panel, handwheel, lever, motor and accessory in the same position. '
         'Camera: clean three-quarter front view about 30 degrees from the front, camera at mid-machine height, level horizon, verticals perfectly vertical, '
         'no low-angle or wide-angle distortion, 70mm lens look, the whole machine in frame with comfortable margin. '
         'Livery: freshly painted and spotless. Painted castings, body panels and covers in clean off-white industrial enamel (RAL 9002). '
         f'{acc} Keep red to roughly a fifth of the painted surface at most. Bare steel, machined slideways, chrome, glass, screens, cables, rubber, '
         'emergency stops and safety pictograms stay realistic. '
         f'{plate_line} {TAIL}')
    return ' '.join(p.split()), True


out = []
for r in uniq:
    if r['idx'] in DONE:
        continue
    asp, ratio = aspect_for(r)
    asp = SUBJ.get(r['idx'], {}).get('aspect', asp)
    p, plate = prompt_for(r)
    out.append(dict(idx=r['idx'], key=r['key'], name=r['name'], url=r['url'], type=T[r['idx']], aspect=asp,
                    ratio=round(float(ratio), 2), plate=plate, prompt=p))
json.dump(out, open(f'{R}/requests.json', 'w'), indent=1)
print(len(out), 'requests;', sum(o['plate'] for o in out), 'with plate')
from collections import Counter
print(Counter(o['aspect'] for o in out))
print(max(len(o['prompt']) for o in out), 'max prompt chars')
