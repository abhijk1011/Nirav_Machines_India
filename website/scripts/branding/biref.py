"""One-image BiRefNet matting with a lean onnxruntime session.
usage: biref.py model.onnx in.png out_mask.png"""
import sys, numpy as np, onnxruntime as ort
from PIL import Image
model, src, dst = sys.argv[1:4]
so = ort.SessionOptions()
so.enable_cpu_mem_arena = False
so.enable_mem_pattern = False
so.intra_op_num_threads = 4
sess = ort.InferenceSession(model, so, providers=['CPUExecutionProvider'])
im = Image.open(src).convert('RGB')
x = np.asarray(im.resize((1024, 1024), Image.BICUBIC)).astype(np.float32) / 255.0
x = (x - np.array([0.485, 0.456, 0.406], np.float32)) / np.array([0.229, 0.224, 0.225], np.float32)
x = x.transpose(2, 0, 1)[None]
out = sess.run(None, {sess.get_inputs()[0].name: x})[0]
p = out[0, 0]
p = 1 / (1 + np.exp(-p))
m = Image.fromarray((np.clip(p, 0, 1) * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC)
m.save(dst)
print('ok', dst)
