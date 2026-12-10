"""Real-ESRGAN (general x4v3) upscale of the machine crop -> brand/up2/<key>.png
usage: esrgan.py model.onnx brand_dir key [key ...]"""
import sys, time, cv2, numpy as np, onnxruntime as ort
model, B = sys.argv[1:3]
so = ort.SessionOptions(); so.intra_op_num_threads = 4
sess = ort.InferenceSession(model, so, providers=['CPUExecutionProvider'])
for k in sys.argv[3:]:
    t = time.time()
    img = cv2.imread(f'{B}/src/{k}.png'); m = cv2.imread(f'{B}/mask/{k}.png', 0)
    ys, xs = np.where(m > 40); pad = 24
    x0, y0 = max(xs.min()-pad, 0), max(ys.min()-pad, 0)
    x1, y1 = min(xs.max()+pad+1, img.shape[1]), min(ys.max()+pad+1, img.shape[0])
    open(f'{B}/crop/{k}.box', 'w').write(f'{x0} {y0} {x1} {y1}')
    c = cv2.cvtColor(img[y0:y1, x0:x1], cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    out = sess.run(None, {'input': c.transpose(2, 0, 1)[None]})[0][0]
    out = np.clip(out.transpose(1, 2, 0) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(f'{B}/up2/{k}.png', cv2.cvtColor(out, cv2.COLOR_RGB2BGR))
    print('up2', k, out.shape, f'{time.time()-t:.1f}s', flush=True)
