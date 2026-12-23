"""Compare a Python result with the MATLAB one."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Difference:
    ok: bool
    text: str
    ratio: float = 0.0


def compare(expected, got, rtol, atol_scale) -> Difference:
    e, g = np.asarray(expected), np.asarray(got)
    if e.shape != g.shape:
        hint = " (looks transposed)" if e.shape == g.shape[::-1] else ""
        return Difference(False, f"shape: MATLAB {e.shape}, Python {g.shape}{hint}", np.inf)
    if e.size == 0:
        return Difference(True, "empty")
    kind = complex if "c" in e.dtype.kind + g.dtype.kind else float
    e, g = e.astype(kind), g.astype(kind)
    odd = ~(np.isfinite(e) & np.isfinite(g))
    if odd.any():
        bad = odd & ~((e == g) | (np.isnan(e) & np.isnan(g)))
        if bad.any():
            at = tuple(int(i) + 1 for i in np.argwhere(bad)[0])
            return Difference(False, f"element {at}: MATLAB {e[bad][0]}, Python {g[bad][0]}", np.inf)
    fine = ~odd
    if not fine.any():
        return Difference(True, "same")
    err = np.abs(e[fine] - g[fine])
    allowed = np.maximum(rtol * np.abs(e[fine]), atol_scale * np.abs(e[fine]).max())
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(err == 0, 0, err / allowed)
    k = int(np.argmax(ratio))
    at = tuple(int(i) + 1 for i in np.argwhere(fine)[k])
    text = f"worst at {at}: MATLAB {e[fine][k]:.17g}, Python {g[fine][k]:.17g}, error {err[k]:.2g}, allowed {allowed[k]:.2g}"
    return Difference(bool(ratio[k] <= 1), text, float(ratio[k]))
