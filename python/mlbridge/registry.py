"""Ported functions, by MATLAB id."""
import importlib
import json
import os
from pathlib import Path

from .data_io import to_matlab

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


def invoke(name, args, nargout):
    if name not in EXPORTS:
        raise LookupError(f"{name} has no Python version")
    out = EXPORTS[name](*args)
    out = out if isinstance(out, tuple) else (out,)
    return tuple(to_matlab(o) for o in out[:max(nargout, 1)])
