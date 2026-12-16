"""Read and write 3DGS .ply files without changing a single bit that was not edited.

Used by the repair stage (docs/agent_design.md §2c, P1). Values are the STORED
ones: opacity is a logit, scales are logs, quaternions are not normalised.
"Frozen" means bitwise identical in the saved file (researcher, 2026-12-16).
"""

import os
import numpy as np


class Splat:
    """header: original header bytes; data: [N, F] float32, stored values; names: F columns."""

    def __init__(self, path, header, names, data):
        self.path, self.header, self.names, self.data = path, header, names, data

    def cols(self, prefix):
        """Column indices of `prefix` or of prefix_0, prefix_1, ... in numeric order."""
        if prefix in self.names:
            return [self.names.index(prefix)]
        hit = [n for n in self.names if n.startswith(prefix + "_") and n[len(prefix) + 1:].isdigit()]
        if not hit:
            raise KeyError(prefix)
        return [self.names.index(n) for n in sorted(hit, key=lambda n: int(n.rsplit("_", 1)[1]))]


def read_splat(path):
    with open(path, "rb") as f:
        lines = []
        while not lines or lines[-1] != b"end_header\n":
            line = f.readline()
            if not line:
                raise ValueError(f"{path}: no end_header")
            lines.append(line)
        body = f.read()
    text = [l.decode("ascii").strip() for l in lines]
    if text[0] != "ply" or "format binary_little_endian 1.0" not in text:
        raise ValueError(f"{path}: not a binary little-endian .ply")
    elements = [t.split() for t in text if t.startswith("element ")]
    if len(elements) != 1 or elements[0][1] != "vertex":
        raise ValueError(f"{path}: expected exactly one element, 'vertex'")
    props = [t.split() for t in text if t.startswith("property ")]
    if any(len(p) != 3 or p[1] != "float" for p in props):
        raise ValueError(f"{path}: every property must be a float")
    n, names = int(elements[0][2]), [p[2] for p in props]
    if len(body) != 4 * n * len(names):
        raise ValueError(f"{path}: {len(body)} data bytes, expected {4 * n * len(names)}")
    return Splat(path, b"".join(lines), names, np.frombuffer(body, "<f4").reshape(n, len(names)))


def write_splat(path, src, new, frozen):
    """Write `new` ([N, F] stored values, same row order as `src`), frozen rows from `src`.

    The frozen rows of `new` are first checked against `src`: copying them back
    blindly would hide a freeze that failed. Returns the number of changed rows.
    """
    new, frozen = np.asarray(new), np.asarray(frozen)
    if new.shape != src.data.shape or new.dtype != np.float32:
        raise ValueError(f"new values must be float32 {src.data.shape}, got {new.dtype} {new.shape}")
    if frozen.dtype != bool or frozen.shape != (len(new),):
        raise ValueError(f"frozen must be a bool mask of length {len(new)}")
    if os.path.exists(path) and os.path.samefile(path, src.path):
        raise ValueError("refusing to overwrite the original model")
    changed = (new.view(np.uint32) != src.data.view(np.uint32)).any(1)
    moved = int((changed & frozen).sum())
    if moved:
        raise RuntimeError(f"{moved} frozen Gaussians moved")
    if not np.isfinite(new[changed]).all():
        raise ValueError("edited rows contain NaN or infinity")
    out = new.copy()
    out[frozen] = src.data[frozen]
    with open(path, "wb") as f:
        f.write(src.header)
        f.write(out.astype("<f4", copy=False).tobytes())
    return int(changed.sum())
