"""IS-Net subject matting on the GPU, loading the weights of the already installed rembg model (~/.u2net/isnet-general-use.onnx).

No extra package or download: the ONNX file is read directly and its Conv weights are placed into an equivalent PyTorch network.
    from isnet_gpu import Matter;  m = Matter();  alpha = m(list_of_bgr_frames)   # float32 0..1, full size
"""
import struct
from pathlib import Path
import cv2
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

MODEL = Path.home() / ".u2net" / "isnet-general-use.onnx"


# --- tiny protobuf reader (only what is needed) ---------------------------------
def _fields(b):
    i, n = 0, len(b)
    while i < n:
        k = s = 0
        while True:
            c = b[i]; i += 1; k |= (c & 127) << s; s += 7
            if c < 128: break
        f, w = k >> 3, k & 7
        if w == 0:
            v = s = 0
            while True:
                c = b[i]; i += 1; v |= (c & 127) << s; s += 7
                if c < 128: break
        elif w == 2:
            L = s = 0
            while True:
                c = b[i]; i += 1; L |= (c & 127) << s; s += 7
                if c < 128: break
            v = b[i:i + L]; i += L
        elif w == 5: v = b[i:i + 4]; i += 4
        else: v = b[i:i + 8]; i += 8
        yield f, w, v


def _ints(b):
    if isinstance(b, int): return [b]
    o, v, s = [], 0, 0
    for c in bytes(b):
        v |= (c & 127) << s; s += 7
        if c < 128: o.append(v); v = s = 0
    return o


def convs(path):
    """[(weight, bias, dilation, stride)] in execution order."""
    data = memoryview(Path(path).read_bytes()); graph = next(v for f, _, v in _fields(data) if f == 7); init, nodes = {}, []
    for f, _, v in _fields(graph):
        if f == 5:
            dims, name, raw = [], "", None
            for g, w, q in _fields(v):
                if g == 1: dims += _ints(q)
                elif g == 8: name = bytes(q).decode()
                elif g == 9: raw = q
                elif g == 4: raw = q
            init[name] = (dims, raw)
        elif f == 1:
            inp, op, at = [], "", {}
            for g, w, q in _fields(v):
                if g == 1: inp.append(bytes(q).decode())
                elif g == 4: op = bytes(q).decode()
                elif g == 5:
                    an, iv = "", []
                    for h, _, z in _fields(q):
                        if h == 1: an = bytes(z).decode()
                        elif h == 8: iv += _ints(z)
                    at[an] = iv
            nodes.append((op, inp, at))
    arr = lambda n: torch.from_numpy(np.frombuffer(init[n][1], "<f4").reshape(init[n][0]).copy())
    return [(arr(i[1]), arr(i[2]), a.get("dilations", [1])[0], a.get("strides", [1])[0]) for op, i, a in nodes if op == "Conv"], [n[0] for n in nodes]


class C(nn.Module):
    def __init__(s, i, o, d=1): super().__init__(); s.conv = nn.Conv2d(i, o, 3, padding=d, dilation=d)
    def forward(s, x): return F.relu(s.conv(x), inplace=True)


up = lambda a, b: F.interpolate(a, size=b.shape[2:], mode="bilinear", align_corners=False)
pool = lambda x: F.max_pool2d(x, 2, 2, ceil_mode=True)


class RSU(nn.Module):
    def __init__(s, n, i, m, o):
        super().__init__(); s.inp = C(i, o); s.enc = nn.ModuleList([C(o, m)] + [C(m, m) for _ in range(n - 2)] + [C(m, m, 2)]); s.dec = nn.ModuleList([C(2 * m, m) for _ in range(n - 2)] + [C(2 * m, o)])
    def forward(s, x):
        h = s.inp(x); f = [s.enc[0](h)]
        for k in range(1, len(s.enc) - 1): f.append(s.enc[k](pool(f[-1])))
        y = s.enc[-1](f[-1])
        for k, d in enumerate(s.dec):
            t = f[len(f) - 1 - k]; y = d(torch.cat((y if y.shape == t.shape else up(y, t), t), 1))
        return y + h


class RSU4F(nn.Module):
    def __init__(s, i, m, o): super().__init__(); s.inp = C(i, o); s.c = nn.ModuleList([C(o, m), C(m, m, 2), C(m, m, 4), C(m, m, 8), C(2 * m, m, 4), C(2 * m, m, 2), C(2 * m, o)])
    def forward(s, x):
        h = s.inp(x); a = s.c[0](h); b = s.c[1](a); c = s.c[2](b); d = s.c[3](c); e = s.c[4](torch.cat((d, c), 1)); f = s.c[5](torch.cat((e, b), 1)); return s.c[6](torch.cat((f, a), 1)) + h


class ISNet(nn.Module):
    def __init__(s):
        super().__init__(); s.i = nn.Conv2d(3, 64, 3, stride=2, padding=1)
        s.e = nn.ModuleList([RSU(7, 64, 32, 64), RSU(6, 64, 32, 128), RSU(5, 128, 64, 256), RSU(4, 256, 128, 512), RSU4F(512, 256, 512), RSU4F(512, 256, 512)])
        s.d = nn.ModuleList([RSU4F(1024, 256, 512), RSU(4, 1024, 128, 256), RSU(5, 512, 64, 128), RSU(6, 256, 32, 64), RSU(7, 128, 16, 64)]); s.side = nn.Conv2d(64, 1, 3, padding=1)
    def forward(s, x):
        h = s.i(x); f = []
        for k, m in enumerate(s.e): h = m(h if k == 0 else pool(h)); f.append(h)
        y = f[-1]
        for k, m in enumerate(s.d): t = f[4 - k]; y = m(torch.cat((up(y, t), t), 1))
        return torch.sigmoid(up(s.side(y), x))


class Matter:
    def __init__(s, device=None, size=1024):
        s.dev = device or ("cuda" if torch.cuda.is_available() else "cpu"); s.size = size; net = ISNet(); W, _ = convs(MODEL)
        L = [m for m in net.modules() if isinstance(m, nn.Conv2d)]
        for m, (w, b, d, st) in zip(L, W):  # registration order equals execution order
            assert m.weight.shape == w.shape and m.dilation[0] == d and m.stride[0] == st, (m, w.shape, d, st)
            m.weight.data, m.bias.data = w, b
        s.net = net.eval().to(s.dev, memory_format=torch.channels_last); torch.backends.cudnn.benchmark = True  # full precision: GTX 16xx cards return NaN in half precision

    @torch.inference_mode()
    def __call__(s, frames):
        x = np.stack([cv2.resize(f, (s.size, s.size), interpolation=cv2.INTER_AREA)[:, :, ::-1] for f in frames]).astype(np.float32)
        x = x / np.maximum(x.reshape(len(x), -1).max(1), 1e-6)[:, None, None, None] - .5  # same as rembg: divide by max, mean 0.5, std 1
        t = torch.from_numpy(x.transpose(0, 3, 1, 2).copy()).to(s.dev, memory_format=torch.channels_last)
        y = s.net(t).float().cpu().numpy()[:, 0]; out = []
        for m, f in zip(y, frames):
            m = (m - m.min()) / (m.max() - m.min() + 1e-6); out.append(cv2.resize(m, (f.shape[1], f.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1))
        return out


if __name__ == "__main__":
    import sys, time
    f = cv2.imread(sys.argv[1]); m = Matter(); m([f]); t = time.time(); a = m([f, f]); print("gpu s/frame", round((time.time() - t) / 2, 3), torch.cuda.max_memory_allocated() >> 20, "MB")
    import onnxruntime as o
    ss = o.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"]); x = cv2.resize(f, (1024, 1024), interpolation=cv2.INTER_AREA)[:, :, ::-1].astype(np.float32); x = (x / x.max() - .5).transpose(2, 0, 1)[None]
    y = ss.run(None, {"input_image": x.copy()})[0][0, 0]; y = (y - y.min()) / (y.max() - y.min()); y = cv2.resize(y, (f.shape[1], f.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    print("difference to the original model: mean", float(np.abs(y - a[0]).mean()), "max", float(np.abs(y - a[0]).max()))
    if len(sys.argv) > 2: cv2.imwrite(sys.argv[2], (f * a[0][..., None] + np.array([60, 200, 60]) * (1 - a[0][..., None])).astype(np.uint8))
