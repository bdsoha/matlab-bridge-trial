"""Replay recorded MATLAB calls in Python and compare."""
import sys
import time
from pathlib import Path

from . import registry
from .compare import Difference, compare
from .data_io import load_request


def replay(folder: Path):
    rows = []
    for f in sorted(folder.glob("*.mat")):
        r = load_request(f)
        tol = registry.tolerance(r["id"])
        t = time.perf_counter()
        try:
            d = [(label, compare(e, o, tol["rtol"], tol["atol_scale"])) for label, e, o in registry.replay(r)]
        except Exception as e:
            rows.append((r["id"], f.name, False, float("inf"), 0, f"{type(e).__name__}: {e}"))
            continue
        label, worst = max(d, key=lambda x: x[1].ratio, default=("no outputs", Difference(True, "")))
        rows.append((r["id"], f.name, all(x.ok for _, x in d), worst.ratio, time.perf_counter() - t, f"{label}, {worst.text}"))
    return rows


def main():
    registry.load_ports()
    bad = 0
    for folder in sorted(p for p in Path(sys.argv[1]).iterdir() if p.is_dir()):
        rows = replay(folder)
        failed = [r for r in rows if not r[2]]
        bad += len(failed)
        w = max(rows, key=lambda r: r[3])
        print(f"{'PASS' if not failed else 'FAIL'}  {rows[0][0]}: {len(rows) - len(failed)}/{len(rows)} calls; "
              f"{w[1]} {w[5]}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
