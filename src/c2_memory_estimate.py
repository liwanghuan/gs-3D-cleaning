"""Rough memory budget for option C2 (OpenSplat on Metal/MPS), per scene.

Inputs: Gaussian counts read from the published .ply files.
Constants:
  TRAIN_BYTES_PER_G = 2000  -- OpenSplat README, "GPU Memory Notes"
                               ("~2000 bytes ... ~2GB per million gaussians").
  PARAM_BYTES_PER_G = 59*4  -- float32 xyz3+scale3+rot4+opacity1+SH48 (sh_degree 3).
                               Render-only lower bound; excludes rasteriser buffers.
No measurement: this is arithmetic, not a run.
"""
import subprocess
from plyfile import PlyData

TRAIN_BYTES_PER_G = 2000
PARAM_BYTES_PER_G = 59 * 4
SCENES = ["room", "truck", "playroom", "garden", "bicycle"]

ram = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"]))
print(f"physical RAM: {ram/1e9:.2f} GB (shared by CPU and GPU)")
print(f"{'scene':9s} {'N_gauss':>10s} {'params_GB':>10s} {'train_GB(README)':>17s}")
for s in SCENES:
    n = PlyData.read(f"data/models/{s}/point_cloud/iteration_30000/point_cloud.ply",
                     mmap=True)["vertex"].count
    print(f"{s:9s} {n:10,d} {n*PARAM_BYTES_PER_G/1e9:10.2f} {n*TRAIN_BYTES_PER_G/1e9:17.2f}")
