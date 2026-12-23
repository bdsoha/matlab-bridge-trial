"""Compare a Python result with the MATLAB one."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import scipy.sparse as sp

from .data_io import StructArray, to_matlab, to_python


@dataclass
class Difference:
    ok: bool
    text: str
    ratio: float = 0.0


def matlab_class(v):
    if isinstance(v, str) or (isinstance(v, np.ndarray) and v.dtype.kind == "U"):
        return "char"
    if isinstance(v, dict) or (isinstance(v, np.ndarray) and v.dtype.names) or isinstance(v, StructArray):
        return "struct"
    if isinstance(v, list) or (isinstance(v, np.ndarray) and v.dtype == object):
        return "cell"
    name = v.dtype.name
    return {"float64": "double", "complex128": "double", "float32": "single", "complex64": "single", "bool": "logical"}.get(name, name)


def compare(expected, got, rtol, atol_scale) -> Difference:
    e, g = to_python(to_matlab(expected)), to_python(to_matlab(got))
    ce, cg = matlab_class(e), matlab_class(g)
    if ce != cg:
        return Difference(False, f"type: MATLAB {ce}, Python {cg}", np.inf)
    if ce == "char":
        same = np.array_equal(e, g)
        return Difference(same, "same" if same else f"text: MATLAB {e!r}, Python {g!r}", 0.0 if same else np.inf)
    if ce == "struct" and isinstance(e, dict) and isinstance(g, dict):
        if set(e) != set(g):
            return Difference(False, f"fields: MATLAB {sorted(e)}, Python {sorted(g)}", np.inf)
        parts = [(f".{k}", e[k], g[k]) for k in e]
    elif ce in ("struct", "cell"):
        if len(e) != len(g) or getattr(e, "shape", None) != getattr(g, "shape", None):
            return Difference(False, f"shape: MATLAB {getattr(e, 'shape', 1)}, Python {getattr(g, 'shape', 1)}", np.inf)
        parts = [(f"{{{k + 1}}}", *p) for k, p in enumerate(zip(e, g))]
    elif sp.issparse(e) or sp.issparse(g):
        return compare_sparse(e, g, rtol, atol_scale)
    else:
        return compare_numbers(e, g, rtol, atol_scale)
    done = [(at, compare(a, b, rtol, atol_scale)) for at, a, b in parts]
    if not done:
        return Difference(True, "empty")
    at, worst = max(done, key=lambda x: x[1].ratio)
    return Difference(all(d.ok for _, d in done), f"{at} {worst.text}", worst.ratio)


def compare_sparse(e, g, rtol, atol_scale):
    if e.shape != g.shape:
        return Difference(False, f"shape: MATLAB {e.shape}, Python {g.shape}", np.inf)
    e, g = (sp.csc_array(v) for v in (e, g))
    rows, cols = (abs(e) + abs(g)).nonzero()
    if not rows.size:
        return Difference(True, "same")
    return compare_numbers(np.asarray(e[rows, cols]).reshape(-1, 1), np.asarray(g[rows, cols]).reshape(-1, 1), rtol, atol_scale)


def compare_numbers(e, g, rtol, atol_scale):
    if e.shape != g.shape:
        hint = " (looks transposed)" if e.shape == g.shape[::-1] else ""
        return Difference(False, f"shape: MATLAB {e.shape}, Python {g.shape}{hint}", np.inf)
    if e.size == 0:
        return Difference(True, "empty")
    if e.dtype.kind in "iub":
        bad = e != g
        if not bad.any():
            return Difference(True, "same")
        at = tuple(int(i) + 1 for i in np.argwhere(bad)[0])
        return Difference(False, f"element {at}: MATLAB {e[bad][0]}, Python {g[bad][0]}", np.inf)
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
