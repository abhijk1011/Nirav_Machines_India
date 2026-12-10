"""Gallery re-shoots: one request per gallery photo -> $RESHOOT_DIR/requests.json and uniq.json.

Inputs (in $SCRATCH): gallery.json (gallery-only image keys with their products), assets_raw/products/
(the original downloads) and roll/build_prompts.py (the HINT table of the main-photo rollout, same as ../build_prompts.py).
It reads the site's current cut-outs to pick each aspect ratio, so run it before integrating.
The generated requests.json kept next to this file is the exact set of prompts that was used.
"""
import glob, json, os, sys
import numpy as np
from PIL import Image
W = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')
S = os.environ.get('SCRATCH', 'work')
R = os.environ.get('RESHOOT_DIR', f'{S}/gal')
SITE = f'{W}/public/images/p'
sys.argv = [sys.argv[0]]
g = json.load(open(f'{S}/gallery.json'))
cat = json.load(open(f'{W}/src/data/catalog.json'))
names = {p['slug']: p['name'] for p in cat['products']}
src = open(f'{S}/roll/build_prompts.py').read()
G = 'one thin deep-green (#0F6B3A) stripe'
HINT = eval('{' + src.split('HINT = {')[1].split('\n}\n')[0] + '}')
TAIL = ('No logos, lettering, model numbers, words or brand names anywhere. Seamless light-grey studio backdrop, '
        'soft large key light from upper left, gentle fill, soft realistic contact shadow on the floor, crisp focus, true-to-life materials.')
HINT['hyd'] = (f'Red (#E3222B) on the hydraulic power pack cover and the cylinder cover; {G} running across the front of the upper frame.', 'the upper front of the frame')
HINT['tap'] = (f"Red (#E3222B) on the tapping motor housing; {G} running along the arm.", "the side of the arm's base housing")
HINT['shear'] = (f'Red (#E3222B) on the side frame covers; {G} running along the full length of the upper blade beam.', 'the centre of the upper blade beam')

KEEP = {58, 65, 67, 68}
F = {}  # idx: (type, subject, note, aspect or None)
def f(i, t, subj, note='', asp=None): F[i] = (t, subj, note, asp)
f(0, 'coil', '2-in-1 decoiler and straightener feeder', 'Ignore the small lettering on the base.')
f(1, 'coil', 'zigzag-type pneumatic air feeder on its wheeled stand', 'Ignore the caption.')
f(2, 'coil', 'heavy (strengthened) type pneumatic air feeder on its frame with the air tank below', 'Ignore the caption.')
f(4, 'weld', 'bench-type bandsaw blade butt welding machine', 'Ignore the specification text beside it.')
f(5, 'comp', 'two-stage reciprocating air compressor with its motor and starter panel on a horizontal tank', 'Show only the compressor; ignore the workshop background.')
f(6, 'comp', 'pair of reciprocating air compressors on horizontal tanks, a larger and a smaller one', 'Show the two compressors side by side.', '16:9')
f(12, 'brake', 'CNC hydraulic press brake with its control pendant', 'Ignore all lettering on the machine.', '4:3')
f(14, 'shape', 'cone pulley drive shaping machine')
f(15, 'manual', 'manual box and pan folding machine on its stand', 'Ignore the caption.', '4:3')
f(16, 'manual', 'manual box and pan folding machine on its stand', 'Ignore the caption.', '4:3')
f(17, 'manual', 'manual box and pan folding machine on its stand', 'Ignore the caption.', '4:3')
f(19, 'saw', 'large automatic CNC double-column horizontal band saw with its control panel and roller feed table', 'Show only the machine; ignore the factory background and the lettering.', '16:9')
f(22, 'saw', 'horizontal metal cutting band saw with hydraulic unit and coolant tank')
f(23, 'hyd', 'C-frame hydraulic press with its hydraulic power pack, control box and foot switch', '', '2:3')
f(26, 'radial', 'hydraulic radial drilling machine', 'Show just one machine; ignore the factory background and the other machines.', '4:3')
f(28, 'shear', 'hydraulic swing beam shearing machine with its back gauge and control box', '', '16:9')
f(32, 'laser', 'pair of fibre laser marking machines on desk stands, one fitted with a rotary attachment for marking round parts', 'Ignore the poster header, the captions and the sample photos.', '4:3')
f(33, 'laser', 'fly-marking fibre laser on a conveyor line: laser head on a column above a belt conveyor, with its laser source box', 'Show only the machine; ignore the sample photos, the poster header and captions.', '16:9')
f(34, 'laser', 'mobile fibre laser rust-cleaning machine: a cabinet on castors with a touch screen and a hand-held cleaning head on its cable', 'Ignore the poster header and captions.', '1:1')
f(35, 'laser', 'water-cooled hand-held fibre laser welding machine: the main cabinet with touch screen, a separate wire feeder, and the hand-held welding gun', 'Ignore the poster header and captions.', '4:3')
f(41, 'lathe', 'belt-driven medium duty lathe on two pedestal legs', '', '16:9')
f(42, 'lathe', 'belt-driven medium duty lathe on its stand', "Ignore the maker's badge.", '3:2')
f(43, 'lathe', 'metal bench lathe on its cabinet stand', '', '3:2')
f(44, 'lathe', 'heavy duty metal turning lathe', 'Ignore the lettering.', '16:9')
f(45, 'lathe', 'long-bed heavy duty metal turning lathe', 'Ignore the lettering.', '16:9')
f(46, 'lathe', 'heavy duty metal turning lathe', 'Ignore the lettering.', '16:9')
f(47, 'lathe', 'heavy duty centre lathe', 'Show just one machine; ignore the factory background and the other machines.', '16:9')
f(48, 'mill', 'universal milling machine with its digital readout', '', '4:3')
f(49, 'mill', 'universal milling machine with its digital readout', '', '4:3')
f(50, 'iron', 'hydraulic ironworker with punching, shearing and notching stations', "Ignore the logos and the model lettering.", '3:4')
f(51, 'iron', 'hydraulic ironworker with punching, shearing and notching stations', "Ignore the logos and the model lettering.", '3:4')
f(54, 'roll', 'motorised slip rolling machine with its pedestal foot control', '', '16:9')
f(55, 'coil', 'heavy series motorized twin decoiler with two reel arms on a central column', 'Ignore the captions.', '1:1')
f(56, 'coil', 'servo roll feeder with its separate control cabinet', 'Ignore the lettering.', '4:3')
f(57, 'coil', 'servo roll feeder with its separate control cabinet', 'Ignore the lettering.', '4:3')
f(59, 'shape', 'vertical slotting machine', "Ignore the maker's badge.", '3:4')
f(60, 'manual', 'manual pan and box brake with counterweighted handles on its stand', 'Ignore the caption.', '16:9')
f(61, 'weld', 'pedal operated spot welding machine with long copper arms and a foot pedal', 'Use only the small machine photo; ignore all the specification text.', '3:4')
f(62, 'manual', 'foot-operated pedal shearing machine', "Ignore the maker's badges.", '16:9')
f(63, 'manual', 'foot-operated corner notching shear', "Ignore the maker's badges.", '1:1')
f(64, 'drill', 'pitch control tapping machine', '', '3:4')
f(69, 'weld', 'pneumatic spot welding machine with copper arms and air cylinder', 'Use only the small machine photo; ignore all the specification text.', '3:4')
f(70, 'tap', 'servo electric tapping arm mounted on a steel work table', 'Show only the tapping arm and its table; ignore the screenshot of the controller settings.', '4:3')
f(71, 'tap', 'servo electric tapping arm mounted on a steel work table', 'Show only the tapping arm and its table; ignore the screenshot of the controller settings.', '4:3')
f(72, 'tap', 'servo electric tapping arm with a multi-spindle head, mounted on a steel work table', 'Show only the tapping arm and its table; ignore the header and the screenshot of the controller settings.', '4:3')
f(76, 'press', 'high-speed C-frame power press with its separate control cabinet', 'Ignore the lettering.', '4:3')
f(77, 'comp', 'screw air compressor package with an air dryer, mounted on a horizontal air receiver tank', '', '1:1')
f(78, 'comp', 'pair of screw air compressor packages on horizontal air receiver tanks', '', '16:9')
f(80, 'grind', 'manual surface grinder', '', '1:1')
f(85, 'lathe', 'universal centre lathe', 'Show only the machine; ignore the background and the lettering.', '16:9')
f(86, 'lathe', 'universal centre lathe', 'Show only the machine; ignore the background and the lettering.', '16:9')
f(87, 'lathe', 'universal centre lathe', 'Ignore the lettering.', '16:9')
f(88, 'mill', 'universal tool milling machine', 'Show only the machine; ignore the factory background.', '3:4')
f(89, 'mill', 'universal tool milling machine with its digital readout', '', '1:1')
f(91, 'mill', 'universal swivel head milling machine', 'Show only the machine; ignore the factory background.', '1:1')
f(92, 'mill', 'universal swivel head milling machine with its digital readout', 'Show only the machine; ignore the factory background and the lettering.', '1:1')
f(93, 'mill', 'universal type milling machine', '', '4:3')
f(94, 'mill', 'universal type milling machine', 'The reference shows several machines in a row: show just one.', '4:3')
f(95, 'manual', 'foot-operated V notching shear', '', '3:4')
f(96, 'manual', 'foot-operated V notching shear', "Ignore the maker's badge.", '3:4')
f(97, 'weld', 'wire butt welding machine on its motor base', '', '3:4')
f(101, 'coil', 'servo zigzag feeder line', 'Ignore the lettering.', '16:9')

ACC = {
 3: 'the pneumatic solenoid valve set from the reference: the valve block with its fittings and the orange air tubes neatly coiled, combined into one product shot. Ignore the captions.',
 13: 'the same three replacement air filter elements (pleated paper and mesh cartridges), neatly grouped. Real materials; end caps in black or red (#E3222B).',
 18: 'the same filter-regulator-lubricator (FRL) unit with its gauge. Clear bowls stay clear; body off-white with the adjusting knob in red (#E3222B).',
 20: 'the same roller head of a hand beading machine with its two grooved forming rollers and the crank handle side. Cast body in off-white, rollers bright steel.',
 21: 'the same steel support frame unit from a cut-to-length line, painted off-white with red (#E3222B) end caps.',
 29: 'a still life of laser-cut steel sample parts like those in the reference: decorative cut-outs, brackets, gears and pattern panels with clean edges, neatly arranged. Ignore the poster header and labels.',
 30: 'a still life of laser-cut steel sample parts (decorative flower and pattern panels, a bent bracket) together with a short section of black cable drag chain. Ignore the poster header and labels.',
 31: 'a still life of laser-marked sample parts like those in the reference: a stainless bolt, a brass nozzle, a steel nozzle, an IC chip and an LED bulb, each with fine engraved marks made of simple geometric patterns and dot grids, no readable words. Ignore the poster header.',
 36: 'a still life of stainless-steel sample parts joined by laser welding, like those in the reference: tubes, pipe fittings, a cup and a T-joint, each showing a fine clean weld seam. Ignore the poster header.',
 66: 'the same air blow gun with its blue spiral air hose and quick couplers. Gun body in red (#E3222B), hose in a neat coil, brass couplers realistic.',
 73: 'the same servo tapping kit parts: the servo drive unit, the servo motor with its gearbox, and the two gas springs, neatly arranged. Drive unit in black with a plain front, metal parts realistic.',
 79: 'the standard milling machine accessories from the reference: drill chuck with key, wedge shifter, milling chuck, reduction sleeves, spindle arbor, draw bar and horizontal milling arbor, neatly laid out. Real steel finishes; no labels or arrows.',
 84: 'the same one-shot oil lubricator pump with its reservoir and copper outlet pipe. Reservoir body off-white and plain, metal parts realistic.',
}
DET = {
 7: 'close-up of the carriage, compound slide and four-way tool post of a centre lathe, with the red chuck guard behind',
 8: 'close-up of the steady rest mounted on the bed of a centre lathe',
 9: 'close-up of the tailstock of a centre lathe on its bed',
 10: 'close-up inside the enclosure of a CNC lathe: the three-jaw chuck and the four-station tool turret on its slide',
 11: 'close-up of the four-station tool turret of a CNC lathe with its clamping bolts',
 24: 'close-up of the drilling head of a hydraulic radial drill: the feed handwheel, the three-spoke handle and the spindle',
 25: 'close-up of the drilling head of a hydraulic radial drill: the spindle, the control buttons and the gearbox cover',
 27: 'close-up of the control panel of a hydraulic section bending machine: a digital counter display, a red emergency stop and green push buttons on a box',
 37: 'close-up of the carriage handwheel and graduated dial of a centre lathe, with the red chip tray below',
 38: 'close-up of the three-jaw chuck of a centre lathe',
 39: 'close-up of the four-way tool post and compound slide of a centre lathe, with the coolant nozzle',
 40: 'close-up of the hardened and ground bed ways of a centre lathe with the carriage',
 52: 'close-up of the roll housing of a slip rolling machine: the three rolls, the adjusting handwheels and the side housing',
 53: 'close-up of the electrical control box of a motorised slip rolling machine with its push buttons, emergency stop and main switch',
 74: 'close-up of the box-type work table of a radial drilling machine on its T-slotted base, with the drill above',
 75: 'close-up of the drilling head of a radial drilling machine: the push-button control panel, the feed handwheel and the gearbox cover',
 81: 'close-up of the base, saddle and work table of a manual surface grinder with the cross-feed handwheel',
 82: 'close-up of the grinding wheel, its guard and the magnetic chuck of a surface grinder',
 83: 'close-up of the chrome table-traverse handwheel of a surface grinder',
 90: 'close-up of the vertical head and work table of a universal tool milling machine',
 98: 'close-up of the copper clamping jaws of a wire butt welding machine joining two 3 mm steel wires, with a small bright glowing weld at the joint',
 99: 'close-up of the gear head of a drilling machine: the control buttons, the feed handles and the spindle with its chuck guard',
 100: 'close-up of the spindle area of a gear head drilling machine: the clear chuck guard, the feed handle and the depth stop',
}
assert not (set(F) & set(ACC)) and not (set(F) & set(DET)) and not (set(ACC) & set(DET))
assert set(F) | set(ACC) | set(DET) | KEEP == set(range(len(g))), sorted(set(range(len(g))) - (set(F) | set(ACC) | set(DET) | KEEP))

def ratio_of(k):
    try:
        a = np.asarray(Image.open(f'{SITE}/{k}-cut.webp'))[..., 3]
        ys, xs = np.where(a > 20)
        r = (xs.max() - xs.min()) / (ys.max() - ys.min())
    except Exception:
        r = 1.25
    for lim, asp in ((2.0, '16:9'), (1.45, '3:2'), (1.15, '4:3'), (0.87, '1:1'), (0.7, '3:4')):
        if r >= lim:
            return asp
    return '2:3'

out, uniq = [], []
for i, o in enumerate(g):
    k = o['key']; y, m = k[:4], k[5:7]; rest = k[8:]
    raw = glob.glob(f'{S}/assets_raw/products/{k}.*')
    ext = os.path.splitext(raw[0])[1] if raw else '.jpg'
    url = f'https://temp.niravmachinesindia.com/wp-content/uploads/{y}/{m}/{rest}{ext}'
    name = names[o['products'][0]]
    uniq.append(dict(idx=i, key=k, name=name, raw=raw[0] if raw else f'{SITE}/{k}-600.webp', url=url))
    if i in KEEP:
        continue
    if i in F:
        t, subj, note, asp = F[i]
        acc, plate = HINT[t]
        group = subj.startswith('pair of')
        p = (f'Use the machine in the reference photo as the exact subject: a {subj}. {note} '
             'Create a premium, photorealistic studio product photograph of this same machine for a high-end industrial catalogue. '
             'Keep its real construction identical: overall shape and proportions, every assembly, guard, control panel, handwheel, lever, motor and accessory in the same position. '
             'Camera: front view, the camera facing the front of the machine almost square-on, turned only about 10 degrees so a little of one side shows, '
             'at mid-machine height, level horizon, verticals perfectly vertical, no low-angle or wide-angle distortion, 85mm lens look, the whole machine in frame with comfortable margin. '
             'Livery: freshly painted and spotless. Painted castings, body panels and covers in clean off-white industrial enamel (RAL 9002). '
             f'{acc} Keep red to roughly a fifth of the painted surface at most. Bare steel, machined slideways, chrome, glass, screens, cables, rubber, '
             'emergency stops and safety pictograms stay realistic. '
             f'Nameplate placeholder: on {plate}{" of the larger unit only" if group else ""}, one flat rectangle about three times as wide as it is tall, '
             'sized like a real machine nameplate, rendered as solid flat matte magenta (#FF00FF) with crisp straight edges, flush on the surface, '
             f'no screws, no text. Nothing else in the image is magenta or pink. {TAIL}')
        out.append(dict(idx=i, key=k, name=name, url=url, mode='front', type=t, aspect=asp or ratio_of(k), plate=True, prompt=' '.join(p.split())))
    elif i in ACC:
        p = f'Use the reference photo as the subject. Create a premium, photorealistic studio product photograph of {ACC[i]} No nameplate. {TAIL}'
        out.append(dict(idx=i, key=k, name=name, url=url, mode='acc', type='acc', aspect='4:3' if i in (29, 30, 31, 36, 79, 3) else ratio_of(k), plate=False, prompt=' '.join(p.split())))
    else:
        p = (f'Use the reference photo as the exact subject: a {DET[i]}. Create a premium, photorealistic close-up detail photograph for a high-end industrial machine catalogue. '
             'Keep the parts and their construction identical to the reference and keep a similar close framing. '
             'Livery: painted castings and covers in clean off-white industrial enamel (RAL 9002); guards and covers that are red stay red (#E3222B); '
             'bare steel, ground surfaces, chrome, rubber and plastics stay realistic; everything clean and spotless. '
             'Soft studio lighting, the subject in crisp focus with a gently blurred light-grey background. '
             'No logos, lettering, model numbers, words or brand names anywhere; dials and scales show only plain graduation marks.')
        out.append(dict(idx=i, key=k, name=name, url=url, mode='detail', type='detail', aspect='1:1', plate=False, prompt=' '.join(p.split())))
json.dump(out, open(f'{R}/requests.json', 'w'), indent=1)
json.dump(uniq, open(f'{R}/uniq.json', 'w'), indent=1)
from collections import Counter
print(len(out), Counter(o['mode'] for o in out), Counter(o['aspect'] for o in out), max(len(o['prompt']) for o in out))
