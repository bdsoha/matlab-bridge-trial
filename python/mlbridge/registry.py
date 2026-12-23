"""Ported functions, by MATLAB id."""
import importlib
import inspect
import json
import os
from pathlib import Path

from .data_io import Globals, to_matlab

EXPORTS = {}


def export(name):
    def add(f):
        EXPORTS[name] = f
        return f
    return add


def load_ports():
    for m in filter(None, os.environ.get("MLB_PORTS", "").split(",")):
        importlib.import_module(m)


def contracts():
    path = os.environ.get("MLB_CONTRACTS")
    return json.loads(Path(path).read_text()) if path else {}


def tolerance(name):
    c = contracts()
    return {**c["default"], **c.get(name, {})}


def invoke(name, args, nargout, names=None):
    """Return the outputs, then the values of all listed globals."""
    if name not in EXPORTS:
        raise LookupError(f"{name} has no Python version")
    g = Globals(names or {})
    if not g and "g" in inspect.signature(EXPORTS[name]).parameters:
        raise LookupError(f"{name} uses globals, but none are listed. In MATLAB: mlb.globals('{name}', {{'NAME', ...}})")
    out = EXPORTS[name](*args, g=g) if g else EXPORTS[name](*args)
    out = () if out is None else out if isinstance(out, tuple) else (out,)
    if len(out) < nargout:
        raise ValueError(f"MATLAB asked {name} for {nargout} outputs; Python returned {len(out)}.")
    return tuple(to_matlab(o) for o in out[:max(nargout, 1)]), g


def replay(r):
    """Run a recorded or shadowed call. Return pairs of (label, MATLAB value, Python value)."""
    out, g = invoke(r["id"], r["args"], r["nargout"], r["globals"])
    n = r["nargout"]
    pairs = [(f"output {i + 1}", e, o) for i, (e, o) in enumerate(zip(r["expected"][:n], out[:n], strict=True))]
    return pairs + [(f"global {k}", e, to_matlab(g[k])) for k, e in zip(g, r["expected"][n:], strict=True)]
