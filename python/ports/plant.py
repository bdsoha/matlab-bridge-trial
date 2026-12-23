"""Ports for trial/plant: shared globals, no outputs, a counter kept between calls."""
import itertools

import numpy as np
from mlbridge.registry import export

FILE = "plant_step/"
ids = itertools.count(1)


@export(FILE + "limit")
def _(u, lo, hi):
    return np.minimum(np.maximum(u, lo), hi)


@export(FILE + "apply_gain")
def _(u, g):
    g["PLANT_COUNT"] = g["PLANT_COUNT"] + u.size
    return u * g["PLANT_GAIN"]


@export(FILE + "stats")
def _(y):
    return np.cumsum(y)[-1] / y.size, np.abs(y).max()


@export(FILE + "log_step")
def _(p, g):
    g["PLANT_LOG"] = np.hstack([g["PLANT_LOG"].reshape(1, -1), p])


@export(FILE + "next_id")
def _():
    return next(ids)


@export(FILE + "area_under")
def _(f, lo, hi):
    raise NotImplementedError("needs a MATLAB function handle")
