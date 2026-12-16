"""Checks for splat_io.py and image_metrics.py. Usage: python src/checks_repair.py [real_model.ply]"""

import hashlib
import os
import sys
import tempfile
import numpy as np
from image_metrics import C1, C2, psnr, ssim
from splat_io import read_splat, write_splat

results = []


def check(name, ok, info=""):
    results.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f" | {info}" if info != "" else ""), flush=True)


def raises(name, text, fn):
    try:
        fn()
    except (ValueError, RuntimeError) as e:
        check(name, text in str(e), e)
    else:
        check(name, False, "no error raised")


sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
tmp = tempfile.TemporaryDirectory()
T = tmp.name
rng = np.random.default_rng(0)

# --- splat_io on a synthetic file with the Inria column layout
names = (["x", "y", "z", "nx", "ny", "nz"] + [f"f_dc_{i}" for i in range(3)] + [f"f_rest_{i}" for i in range(45)]
         + ["opacity"] + [f"scale_{i}" for i in range(3)] + [f"rot_{i}" for i in range(4)])
N = 1000
data = rng.normal(size=(N, 62)).astype(np.float32)
data[0, 3] = -0.0                                  # sign bit must survive
P = f"{T}/in.ply"
with open(P, "wb") as f:
    f.write(("ply\nformat binary_little_endian 1.0\n" + f"element vertex {N}\n"
             + "".join(f"property float {n}\n" for n in names) + "end_header\n").encode())
    f.write(data.tobytes())
s = read_splat(P)
frozen = rng.random(N) < 0.5
check("1 read: values and column lookup", (s.data == data).all() and s.cols("f_rest") == list(range(9, 54)) and s.cols("opacity") == [54])
write_splat(f"{T}/same.ply", s, s.data.copy(), frozen)
check("2 no edit: output file identical, byte for byte", sha(P) == sha(f"{T}/same.ply"))
new = s.data.copy(); new[~frozen] += 0.1
n = write_splat(f"{T}/edit.ply", s, new, frozen)
o = read_splat(f"{T}/edit.ply").data
check("3 edit: frozen rows bitwise identical, free rows as edited",
      n == (~frozen).sum() and (o.view(np.uint32)[frozen] == data.view(np.uint32)[frozen]).all() and (o[~frozen] == new[~frozen]).all(),
      f"{frozen.sum()} frozen, {n} edited")
bad = new.copy(); i = np.flatnonzero(frozen)[0]; bad[i, 0] = np.nextafter(bad[i, 0], np.float32(np.inf))
raises("4 one frozen value moved by one float step is caught", "1 frozen", lambda: write_splat(f"{T}/b.ply", s, bad, frozen))
bad = new.copy(); bad[np.flatnonzero(~frozen)[0], 0] = np.nan
raises("5 NaN in an edited row refused", "NaN", lambda: write_splat(f"{T}/b.ply", s, bad, frozen))
raises("6 changed Gaussian count refused", "float32", lambda: write_splat(f"{T}/b.ply", s, new[:-1], frozen))
raises("7 overwriting the original refused", "overwrite", lambda: write_splat(P, s, new, frozen))
open(f"{T}/t.ply", "wb").write(open(P, "rb").read()[:-4])
raises("8 truncated file refused", "data bytes", lambda: read_splat(f"{T}/t.ply"))

# --- metrics
a = np.full((20, 30, 3), 0.5)
check("9 PSNR by hand: constant difference 0.1 is 20 dB", abs(psnr(a, a + 0.1) - 20) < 1e-9, psnr(a, a + 0.1))
a, b = rng.random((16, 19, 3)), rng.random((16, 19, 3))
check("10 SSIM of an image with itself is 1", abs(ssim(a, a) - 1) < 1e-12)
x = np.arange(11) - 5                              # direct 11 x 11 sums, written independently of image_metrics
w = np.exp(-(x[:, None] ** 2 + x[None] ** 2) / 4.5); w /= w.sum()
pa, pb = (np.pad(im, ((5, 5), (5, 5), (0, 0))) for im in (a, b))
tot = 0.0
for r in range(16):
    for c in range(19):
        for k in range(3):
            u, v = pa[r:r + 11, c:c + 11, k], pb[r:r + 11, c:c + 11, k]
            mu, mv = (w * u).sum(), (w * v).sum()
            su, sv, suv = (w * u * u).sum() - mu ** 2, (w * v * v).sum() - mv ** 2, (w * u * v).sum() - mu * mv
            tot += (2 * mu * mv + C1) * (2 * suv + C2) / ((mu ** 2 + mv ** 2 + C1) * (su + sv + C2))
check("11 SSIM equals a brute-force loop", abs(ssim(a, b) - tot / (16 * 19 * 3)) < 1e-12, f"diff {abs(ssim(a, b) - tot / (16 * 19 * 3)):.1e}")
raises("12 image outside [0, 1] refused", "[0, 1]", lambda: psnr(a * 255, b))

# --- a real model, if given: half the rows frozen, the rest edited
if len(sys.argv) > 1:
    s = read_splat(sys.argv[1]); N = len(s.data); fr = rng.random(N) < 0.5
    write_splat(f"{T}/r0.ply", s, s.data, fr)
    check("13 real model, no edit: file identical", sha(sys.argv[1]) == sha(f"{T}/r0.ply"), f"N = {N}")
    os.remove(f"{T}/r0.ply")
    new = s.data.copy(); new[np.ix_(~fr, s.cols("opacity"))] -= 1
    n = write_splat(f"{T}/r1.ply", s, new, fr); del new
    o = read_splat(f"{T}/r1.ply").data
    check("14 real model, edited: frozen rows bitwise identical", n == (~fr).sum() and (o.view(np.uint32)[fr] == s.data.view(np.uint32)[fr]).all(), f"{fr.sum()} frozen, {n} edited")
print(f"{sum(results)}/{len(results)} pass")
sys.exit(not all(results))
