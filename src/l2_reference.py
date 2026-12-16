"""Reference AUCs vs L2 (truck) for the reproduction checks of v2, v2.1 and paper v1.

Read from the T4 outputs the protocols name, instead of copied constants:
{variant: {feature: (pooled, within_depth)}}, 4 decimals.
"""

FILES = {"L2_raw": "out/reports/T4_floaters_stdout.txt",
         "L2_wire_excluded": "out/reports/T4_floaters_wire_excluded_stdout.txt"}


def l2_reference(features=("view_frac", "isolation")):
    ref = {}
    for variant, path in FILES.items():
        head = open(path).read().split("per stratum")[0]
        rows = {w[0]: (float(w[2]), float(w[3])) for w in map(str.split, head.splitlines()) if w and w[0] in features}
        assert set(rows) == set(features), path
        ref[variant] = rows
    return ref
