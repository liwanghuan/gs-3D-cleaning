"""Laser label (L2) of a scene: label table, threshold and the scopes it is scored on.

truck:              configs/L2_scan_label.yaml; raw and wire-excluded (the judged 2,103 ids)
laser scenes:       configs/L2_<scene>.yaml, written by src/laser_scene.py; raw only
every other scene:  no laser label -> None
"""
import os

import numpy as np
import pandas as pd
import yaml


def l2_config(scene):
    path = "configs/L2_scan_label.yaml" if scene == "truck" else f"configs/L2_{scene}.yaml"
    return yaml.safe_load(open(path)) if os.path.exists(path) else None


def l2_scopes(scene, gaussian_id, seen):
    """(label table, tau in metres, {scope name: mask}) or None."""
    c = l2_config(scene)
    if c is None:
        return None
    lab = pd.read_parquet(c["out"])
    assert np.array_equal(lab.gaussian_id.to_numpy(), gaussian_id)
    scopes = {"L2_raw": lab.in_crop.to_numpy() & seen}
    if scene == "truck":
        from layer_split import layer_wire_rest
        wire_idx, _ = layer_wire_rest("configs/layer_split.yaml")
        wire = np.zeros(len(lab), bool)
        wire[wire_idx] = True
        scopes["L2_wire_excluded"] = scopes["L2_raw"] & ~wire
    return lab, c["tau_scan_m"], scopes
