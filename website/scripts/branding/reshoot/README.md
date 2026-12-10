# AI re-shoots of the main product photos

Every product's main photo was re-shot with an image model in NMI livery (RAL 9002 off-white body,
red accents on a few parts, one thin green stripe), from a three-quarter catalogue angle, then
finished here with the real NMI nameplate. Gallery photos are still the originals.

Flow (working folder = `$RESHOOT_DIR`, default `work/`):

1. `build_prompts.py` – one request per unique main photo (`uniq.json`) → `requests.json`.
   The prompt asks for a flat magenta (#FF00FF) rectangle where the nameplate belongs.
2. `mkbatch.py idx...` – prints the generation requests for a batch (2K, image reference = old photo).
3. Generated PNGs go to `gen/<idx>.png`; `worker2.sh` (run two at once, one with `rev`) mattes each
   with `../biref.py` and runs `finish.py`.
4. `finish.py` – finds the magenta marker, paints it out, warps the brushed-steel NMI plate onto it
   (keeps levers or cables that stood in front of it), cuts the machine out and writes the site sizes.
   `quad_override.json` moves a plate by hand when the marker landed behind a part (generation pixels).
5. `review.py out.jpg idx...` – original | finished shot | plate close-up, for checking by eye.
6. `integrate.py` – copies the WebPs to `public/images/p/` and marks them as cut-outs in
   `src/data/image-meta.json`.
