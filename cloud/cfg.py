#!/usr/bin/env python3
"""Print one value of configs/training_v1.yaml, e.g. `cfg.py data.sha256`. Lists: one item per line."""
import os
import sys
import yaml

v = yaml.safe_load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../configs/training_v1.yaml")))
for k in sys.argv[1].split("."):
    v = v[k]
print("\n".join(map(str, v)) if isinstance(v, list) else v)
