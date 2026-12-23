"""Replay recorded MATLAB calls in Python and compare."""
import sys
import time
from pathlib import Path

from . import registry
from .compare import compare
from .data_io import load_request


def replay(folder: Path):
    rows = []
    for f in sorted(folder.glob("*.mat")):
        r = load_request(f)
        tol = registry.tolerance(r["id"])
        t = time.perf_counter()
        try:
            out = registry.invoke(r["id"], r["args"], r["nargout"])
            d = [compare(e, g, tol["rtol"], tol["atol_scale"]) for e, g in zip(r["expected"], out, strict=True)]
        except Exception as e:
            rows.append((r["id"], f.name, False, float("inf"), 0, f"{type(e).__name__}: {e}"))
            continue
        worst = max(range(len(d)), key=lambda i: d[i].ratio)
        rows.append((r["id"], f.name, all(x.ok for x in d), d[worst].ratio, time.perf_counter() - t,
                     f"output {worst + 1}, {d[worst].text}"))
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
