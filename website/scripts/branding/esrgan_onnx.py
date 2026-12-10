"""Convert Real-ESRGAN realesr-general-x4v3 (SRVGGNetCompact) weights to ONNX without torch.

usage: esrgan_onnx.py weights.pth out.onnx
The .pth is a torch zip archive; tensors are rebuilt from its raw storages with numpy.
"""
import pickle
import sys
import zipfile

import numpy as np
import onnx
from onnx import TensorProto, helper, numpy_helper

src, dst = sys.argv[1:3]
z = zipfile.ZipFile(src)
root = z.namelist()[0].split('/')[0]

DT = {'FloatStorage': np.float32, 'HalfStorage': np.float16}


class Storage:
    def __init__(self, key, dtype):
        self.key, self.dtype = key, dtype


def rebuild_tensor(storage, offset, size, stride, *args):
    raw = np.frombuffer(z.read(f'{root}/data/{storage.key}'), dtype=storage.dtype)
    if not size:
        return raw[offset:offset + 1].reshape(())
    item = raw.itemsize
    return np.lib.stride_tricks.as_strided(raw[offset:], shape=size, strides=[s * item for s in stride]).copy()


class U(pickle.Unpickler):
    def find_class(self, module, name):
        if name == '_rebuild_tensor_v2':
            return rebuild_tensor
        if module == 'collections' and name == 'OrderedDict':
            import collections
            return collections.OrderedDict
        if name in DT:
            return name
        raise pickle.UnpicklingError(f'blocked {module}.{name}')

    def persistent_load(self, pid):
        # ('storage', storage_type, key, location, numel)
        _, stype, key, _, _ = pid
        return Storage(key, DT[stype if isinstance(stype, str) else stype.__name__])


sd = U(__import__('io').BytesIO(z.read(f'{root}/data.pkl'))).load()
if 'params' in sd:
    sd = sd['params']
keys = sorted({int(k.split('.')[1]) for k in sd}, key=int)
print('layers', len(keys), list(sd)[:4])

nodes, inits = [], []
x = 'input'
for i in keys:
    w = sd[f'body.{i}.weight']
    if w.ndim == 4:  # conv
        b = sd[f'body.{i}.bias']
        inits += [numpy_helper.from_array(w.astype(np.float32), f'w{i}'), numpy_helper.from_array(b.astype(np.float32), f'b{i}')]
        nodes.append(helper.make_node('Conv', [x, f'w{i}', f'b{i}'], [f'c{i}'], pads=[1, 1, 1, 1], kernel_shape=[3, 3]))
        x = f'c{i}'
    else:  # PReLU
        inits.append(numpy_helper.from_array(w.astype(np.float32).reshape(-1, 1, 1), f'p{i}'))
        nodes.append(helper.make_node('PRelu', [x, f'p{i}'], [f'a{i}']))
        x = f'a{i}'
nodes.append(helper.make_node('DepthToSpace', [x], ['up'], blocksize=4, mode='CRD'))
inits.append(numpy_helper.from_array(np.array([1, 1, 4, 4], np.float32), 'scales'))
nodes.append(helper.make_node('Resize', ['input', '', 'scales'], ['base'], mode='nearest'))
nodes.append(helper.make_node('Add', ['up', 'base'], ['output']))
g = helper.make_graph(nodes, 'srvgg', [helper.make_tensor_value_info('input', TensorProto.FLOAT, [1, 3, None, None])],
                      [helper.make_tensor_value_info('output', TensorProto.FLOAT, [1, 3, None, None])], inits)
m = helper.make_model(g, opset_imports=[helper.make_opsetid('', 13)])
onnx.checker.check_model(m)
onnx.save(m, dst)
print('saved', dst)
