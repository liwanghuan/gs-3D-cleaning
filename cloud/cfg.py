#!/usr/bin/env python3
"""Print one value of the training config, e.g. `cfg.py data.sha256`. Lists: one item per line.
The config is $TRAINING_CONFIG (relative to the repository root), default configs/training_v1.yaml.
An absent key prints an empty line."""
import os
import sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
v = yaml.safe_load(open(os.path.join(ROOT, os.environ.get("TRAINING_CONFIG", "configs/training_v1.yaml"))))
for k in sys.argv[1].split("."):
    v = v.get(k, "") if isinstance(v, dict) else ""
print("\n".join(map(str, v)) if isinstance(v, list) else v)
