"""Compare recorded MATLAB calls with the Python ports, and check that the service ended with MATLAB."""
import os
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

import numpy as np

os.environ.setdefault("MLB_PORTS", "ports.straight")
from mlbridge import registry
from mlbridge.data_io import load_mat, load_request

registry.load_ports()
strict, band, total, worst = (defaultdict(int) for _ in range(4))
reruns = defaultdict(lambda: np.zeros(8, int))
own_moves, port_moves = defaultdict(list), defaultdict(list)
for f in sorted(Path("out/rec").glob("*/recordings/*/*.mat")):
    case, name = f.parts[2], f.parts[4].split(".")[1]
    r = load_request(f)
    out = registry.invoke(r["id"], r["args"], r["nargout"])
    noise = Path(f"out/noise_{case}_{name}_{f.name}")
    p = load_mat(noise)["p"] if noise.exists() else None
    for i, (e, g) in enumerate(zip(r["expected"], out, strict=True)):
        key = f"{name} output {i + 1}"
        if e.shape != g.shape:
            print("shape differs", key, e.shape, g.shape)
            band[key] += e.size
            continue
        limit = np.maximum(1e-12 * np.abs(e), 1e-13 * np.abs(e).max())
        err = np.abs(e - g)
        own = np.max([np.abs(p[s, i] - e) for s in range(8)], axis=0) if p is not None else np.zeros(e.shape)
        total[key] += e.size
        if p is not None:
            moves = np.array([np.abs(p[s, i] - e) for s in range(8)])
            for s in range(8):
                reruns[key][s] += (moves[s] > np.maximum(limit, 10 * np.delete(moves, s, 0).max(axis=0))).sum()
        strict[key] += int((err <= limit).sum())
        band[key] += int((~(err <= np.maximum(limit, 10 * own))).sum())
        scale = np.maximum(np.abs(e), 1e-300)
        worst[key] = max(worst[key], float((err / scale).max()))
        own_moves[key].append(np.median(own / scale))
        port_moves[key].append(np.median(err / scale))
for k in sorted(total):
    print(f"{k:30s} {total[k]:8d} values, strict {strict[k] / total[k]:7.2%}, outside 10x band: port {band[k]}, original's own reruns {reruns[k].tolist()}, "
          f"typical move: original {np.median(own_moves[k]):.1e}, port {np.median(port_moves[k]):.1e}, worst {worst[k]:.1e}")
left = len(list(Path("out").rglob("io_*")))
print("data files left behind:", left)
for info in Path("out").rglob("service_*.txt"):
    try:
        urllib.request.urlopen(info.read_text().split()[0], timeout=3)
        left += 1
    except urllib.error.HTTPError:
        left += 1
    except OSError:
        pass
print("services still running after MATLAB closed:", left)
worse = [k for k in total if band[k] > reruns[k].max()]
print("PYTHON side:", "FAILED for " + ", ".join(worse) if worse else "no output has more outliers than the original's own worst rerun")
sys.exit(bool(not total or worse or left))
