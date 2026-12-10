# Machine photo refinement + NMI nameplate

Pipeline used for the branded product photos (pilot: the 8 top machines + 2 more).

1. `prep.py` – copy each source photo (crops collages such as the laser sheet to the machine photo).
2. `biref.py` – BiRefNet background matting, one image per process (rembg's `birefnet-general.onnx`).
3. `esrgan_onnx.py` – converts Real-ESRGAN `realesr-general-x4v3.pth` to ONNX (no torch needed);
   `esrgan.py` – upscales each machine crop x4 (a few seconds per image on CPU).
4. `compose.py` – edge-snapped alpha, colour decontamination (pymatting), levels/local contrast,
   inpaints other makers' logos, warps the brushed-steel nameplate from `plate.py` onto the
   panel quad given in `CFG`, writes `-cut` / `-1000` / `-600` / `-360` WebP like the site uses.
5. `grid.py` helps read panel coordinates; `compare.py` / `sheet.py` make review sheets.

Needs: numpy, pillow, opencv-python, onnxruntime, onnx, pymatting, rembg (for the model download).
