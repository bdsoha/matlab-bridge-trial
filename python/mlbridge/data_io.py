"""MATLAB values to Python values and back."""
from __future__ import annotations

import os
import warnings

import numpy as np
import scipy.io as sio
import scipy.sparse as sp


MATLAB_TYPES = {"f4", "f8", "c8", "c16", "i1", "i2", "i4", "i8", "u1", "u2", "u4", "u8", "b1"}


class Cell(list):
    """A MATLAB cell. A plain list becomes a row; this remembers other shapes."""

    def __init__(self, items=(), shape=None):
        super().__init__(items)
        self.shape = shape or (1, len(self))


class StructArray(Cell):
    """A MATLAB struct array: a list of dicts."""

    def __init__(self, items=(), shape=None, fields=()):
        super().__init__(items, shape)
        self.fields = tuple(fields) or tuple(self[0]) if self else tuple(fields)


class Text(str):
    """Empty MATLAB text that is not 0x0; this remembers its shape."""

    def __new__(cls, shape):
        text = super().__new__(cls)
        text.shape = shape
        return text


_marked = False


def marker(units):
    """Text as UTF-16 codes, which MATLAB turns back into char."""
    global _marked
    _marked = True
    return {"mlb_text": units}


def no_fields(shape):
    """A struct without fields as its size, which MATLAB turns back into the struct."""
    global _marked
    _marked = True
    return {"mlb_struct": np.array([shape], float)}


def without_fields(size):
    shape = tuple(int(n) for n in np.ravel(size))
    return {} if shape == (1, 1) else StructArray([{} for _ in range(int(np.prod(shape)))], shape)


def to_codes(strings, shape):
    rows = [np.frombuffer(s.encode("utf-16-le", "surrogatepass"), "<u2") for s in strings]
    width = max(map(len, rows), default=0)
    units = np.full((len(rows), width), ord(" "), "u2")
    for i, row in enumerate(rows):
        units[i, :len(row)] = row
    return units.reshape(*shape, width)


def from_codes(units):
    if units.size == 0:
        return "" if units.shape == (0, 0) else Text(units.shape)
    strings = [row.astype("<u2").tobytes().decode("utf-16-le", "surrogatepass") for row in units.reshape(-1, units.shape[-1])]
    if units.ndim == 2 and len(strings) == 1:
        return strings[0]
    return np.array(strings).reshape(units.shape[:-1])


class Globals(dict):
    """MATLAB globals a function may read. Assign a new value to change one in MATLAB."""

    def __init__(self, values):
        super().__init__(values)
        self.changed = []
        for v in values.values():
            if isinstance(v, np.ndarray):
                v.flags.writeable = False

    def __setitem__(self, name, value):
        if name not in self:
            raise KeyError(f"{name} is not listed for this function. Add it with mlb.globals in MATLAB.")
        super().__setitem__(name, value)
        if name not in self.changed:
            self.changed.append(name)


def to_python(v):
    if isinstance(v, dict) and v.keys() == {"mlb_text"}:
        return from_codes(v["mlb_text"])
    if isinstance(v, np.ndarray) and v.dtype.names == ("mlb_text",) and v.size == 1:
        return from_codes(v.item()[0])
    if isinstance(v, dict) and v.keys() == {"mlb_struct"}:
        return without_fields(v["mlb_struct"])
    if isinstance(v, np.ndarray) and v.dtype.names == ("mlb_struct",) and v.size == 1:
        return without_fields(v.item()[0])
    if isinstance(v, np.ndarray) and v.dtype.names is not None:
        items = [{n: to_python(e[n]) for n in v.dtype.names} for e in v.ravel(order="F")]
        return items[0] if v.size == 1 else StructArray(items, v.shape, v.dtype.names)
    if isinstance(v, np.ndarray) and v.dtype == object:
        return Cell([to_python(e) for e in v.ravel(order="F")], v.shape)
    if isinstance(v, np.ndarray) and v.dtype.kind == "U" and v.size <= 1:
        return "" if v.size == 0 else str(v[0])
    return v


def fields(d):
    for k in d:
        if not (isinstance(k, str) and k.isidentifier() and k.isascii() and not k.startswith("_") and len(k) <= 63):
            raise TypeError(f"{k!r} cannot be a MATLAB field name.")
    return d


def to_matlab(v):
    if isinstance(v, dict):
        return {k: to_matlab(e) for k, e in fields(v).items()} if v else no_fields((1, 1))
    if isinstance(v, StructArray) and not v.fields:
        return no_fields(v.shape)
    if isinstance(v, StructArray):
        c = np.empty(len(v), dtype=[(f, object) for f in v.fields])
        for i, e in enumerate(v):
            for f in v.fields:
                c[i][f] = to_matlab(e[f])
        return c.reshape(v.shape, order="F")
    if isinstance(v, (list, tuple)):
        shape = getattr(v, "shape", (1, len(v)))
        c = np.empty(len(v), dtype=object)
        for i, e in enumerate(v):
            c[i] = to_matlab(e)
        return c.reshape(shape if np.prod(shape) == len(v) else (1, len(v)), order="F")
    if isinstance(v, Text):
        return marker(np.zeros(v.shape, "u2"))
    if isinstance(v, str):
        return v if v.isascii() else marker(to_codes([v], (1,)))
    if sp.issparse(v):
        return v
    if isinstance(v, int) and not isinstance(v, bool):
        if abs(v) > 2**53:
            raise TypeError(f"{v} does not fit a MATLAB double exactly. Return np.int64 or np.uint64.")
        v = float(v)
    if v is None or hasattr(v, "to_numpy"):
        raise TypeError(f"A {type(v).__name__} has no MATLAB equivalent. Return an array, or a dict of arrays.")
    a = np.asarray(v)
    if a.dtype.kind == "U" and not all(s.isascii() for s in a.ravel().tolist()):
        return marker(to_codes(a.ravel().tolist(), a.shape or (1,)))
    if a.dtype.kind == "U" or a.dtype.names is not None:
        return a
    if a.dtype == object and a.ndim > 1:
        c = np.empty(a.shape, dtype=object)
        for i in np.ndindex(a.shape):
            c[i] = to_matlab(a[i])
        return c
    if a.dtype.str[1:] not in MATLAB_TYPES:
        raise TypeError(f"MATLAB has no type for {a.dtype}.")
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
        name = {"bool": "logical", "float32": "single", "float64": "double"}.get(part.name, part.name)
        with open(f"{base}_{k + 1}.bin", "wb") as f:
            for piece in (a.real, a.imag) if a.dtype.kind == "c" else (a,):
                np.ascontiguousarray(piece.T).tofile(f)
        out.append({"mlb_raw": name, "size": np.array([a.shape], float), "complex": np.array([[a.dtype.kind == "c"]])})
    return out


def load_request(path):
    r = load_mat(path)["r"][0, 0]
    d = {n: to_python(r[n]) for n in r.dtype.names}
    base = str(path).removesuffix(".mat")
    names = list(d.get("names") or [])
    args = read_raw(d["args"] or [], base)
    split = len(args) - len(names)
    return {"id": d["id"], "nargout": int(d["nargout"].item()), "args": args[:split],
            "globals": dict(zip(names, args[split:], strict=True)),
            "expected": read_raw(d["expected"] or [], base.removesuffix("_in") + "_expected") if "expected" in d else None}


def save_reply(path, outputs, changed=()):
    global _marked
    outputs = write_raw([to_matlab(o) for o in outputs], str(path).removesuffix(".mat"))
    tmp = f"{path}.tmp"
    reply = {"out": to_matlab(outputs), "changed": to_matlab(list(changed))}
    reply["text"], _marked = _marked, False
    with open(tmp, "wb") as f:
        sio.savemat(f, reply, format="5", long_field_names=True)
    os.replace(tmp, path)
