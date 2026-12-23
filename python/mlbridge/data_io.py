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


RAW_BYTES = 1_000_000


def raw_dtype(name):
    return np.dtype({"logical": "u1", "double": "f8", "single": "f4"}.get(name, name))


def read_raw(items, base):
    """Load the arrays that MATLAB wrote to raw files."""
    for k, m in enumerate(items):
        if not (isinstance(m, dict) and "mlb_raw" in m):
            continue
        name, path = m["mlb_raw"], f"{base}_{k + 1}.bin"
        shape = tuple(int(n) for n in m["size"].ravel())
        dtype, count = raw_dtype(name), int(np.prod(shape))
        a = np.fromfile(path, dtype, count).reshape(shape, order="F")
        if m["complex"].item():
            c = np.empty(shape, np.result_type(dtype, np.complex64), order="F")
            c.real, c.imag = a, np.fromfile(path, dtype, count, offset=count * dtype.itemsize).reshape(shape, order="F")
            a = c
        items[k] = a.view(bool) if name == "logical" else a
        os.unlink(path)
    return items


def write_raw(items, base):
    out = []
    for k, a in enumerate(items):
        if not (isinstance(a, np.ndarray) and a.dtype.kind in "biufc" and a.nbytes >= RAW_BYTES):
            out.append(a)
            continue
        part = a.real.dtype
        name = {"b": "logical", "f": {4: "single", 8: "double"}.get(part.itemsize)}.get(part.kind, part.name)
        if name is None:
            raise TypeError(f"MATLAB has no type for {a.dtype}.")
        with open(f"{base}_{k + 1}.bin", "wb") as f:
            for piece in (a.real, a.imag) if a.dtype.kind == "c" else (a,):
                np.ascontiguousarray(piece.T).tofile(f)
        out.append({"mlb_raw": name, "size": np.array([a.shape], float), "complex": np.array([[a.dtype.kind == "c"]])})
    return out


def load_request(path):
    r = load_mat(path)["r"][0, 0]
    d = {n: r[n] for n in r.dtype.names}
    base = str(path).removesuffix(".mat")
    return {"id": str(d["id"][0]), "nargout": int(d["nargout"].item()),
            "args": read_raw(to_python(d["args"]) or [], base),
            "expected": read_raw(to_python(d["expected"]), base.removesuffix("_in") + "_expected") if "expected" in d else None}


def save_reply(path, outputs):
    outputs = write_raw([to_matlab(o) for o in outputs], str(path).removesuffix(".mat"))
    tmp = f"{path}.tmp"
    with open(tmp, "wb") as f:
        sio.savemat(f, {"out": to_matlab(outputs)}, format="5")
    os.replace(tmp, path)
