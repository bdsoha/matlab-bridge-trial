"""MATLAB values to Python values and back."""
from __future__ import annotations

import os
import warnings

import numpy as np
import scipy.io as sio
import scipy.sparse as sp


def to_python(v):
    if isinstance(v, np.ndarray) and v.dtype.names:
        items = [{n: to_python(e[n]) for n in v.dtype.names} for e in v.ravel(order="F")]
        return items[0] if v.size == 1 else items
    if isinstance(v, np.ndarray) and v.dtype == object:
        return [to_python(e) for e in v.ravel(order="F")]
    if isinstance(v, np.ndarray) and v.dtype.kind == "U":
        return "" if v.size == 0 else str(v[0]) if v.size == 1 else list(v)
    return v


def to_matlab(v):
    if isinstance(v, dict):
        return {k: to_matlab(e) for k, e in v.items()}
    if isinstance(v, (list, tuple)):
        c = np.empty((1, len(v)), dtype=object)
        for i, e in enumerate(v):
            c[0, i] = to_matlab(e)
        return c
    if isinstance(v, str) or sp.issparse(v):
        return v
    a = np.asarray(v)
    if a.ndim == 1:
        raise TypeError("A 1-D array has no MATLAB shape. Return a row (1, n) or a column (n, 1).")
    return a.reshape(1, 1) if a.ndim == 0 else a


def restore_complex(exact, raw):
    if exact.dtype.names:
        for n in exact.dtype.names:
            exact[n] = restore_complex_cells(exact[n], raw[n])
        return exact
    if exact.dtype == object:
        return restore_complex_cells(exact, raw)
    return raw if raw.dtype.kind == "c" else exact


def restore_complex_cells(exact, raw):
    for i in np.ndindex(exact.shape):
        exact[i] = restore_complex(exact[i], raw[i])
    return exact


def load_mat(path):
    """Keep every MATLAB class. SciPy's mat_dtype keeps logicals but drops imaginary parts."""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        exact = sio.loadmat(path, mat_dtype=True)
    if any(issubclass(w.category, np.exceptions.ComplexWarning) for w in caught):
        raw = sio.loadmat(path)
        for k, v in exact.items():
            if isinstance(v, np.ndarray):
                exact[k] = restore_complex(v, raw[k])
    return exact


def load_request(path):
    r = load_mat(path)["r"][0, 0]
    d = {n: r[n] for n in r.dtype.names}
    return {"id": str(d["id"][0]), "nargout": int(d["nargout"].item()), "args": to_python(d["args"]) or [],
            "expected": to_python(d["expected"]) if "expected" in d else None}


def save_reply(path, outputs):
    tmp = f"{path}.tmp"
    with open(tmp, "wb") as f:
        sio.savemat(f, {"out": to_matlab(list(outputs))}, format="5")
    os.replace(tmp, path)
