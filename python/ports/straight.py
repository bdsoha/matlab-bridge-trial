"""MATLAB signatures for the ported STRAIGHT functions."""
import numpy as np

from mlbridge.registry import export
from mlcompat import rnd

from . import straight_core as core

FILE = "MulticueF0v14/"


def num(a):
    return a.item()


def whole(a):
    return int(round(a.item()))


@export(FILE + "zfirstac")
def _(x, fs, ix, wlms):
    return core.first_autocorrelation(x.ravel(order="F"), num(fs), whole(ix), num(wlms)).reshape(1, 1)


@export(FILE + "zmultanalytFineCSPB")
def _(x, fs, f0floor, nvc, nvo, mu, mlt):
    return core.analytic_filterbank(x.ravel(order="F"), num(fs), num(f0floor), whole(nvc), num(nvo), num(mu), num(mlt))


@export(FILE + "zsmoothmapB")
def _(values, fs, f0floor, nvo, mu, mlim, pex):
    return core.smooth_map(values, num(fs), num(f0floor), num(nvo), num(mu), num(mlim), num(pex))


@export(FILE + "zcombineRanking4")
def _(p, beta, w_ac, w_if, prm):
    return core.combine_candidates(p["F0candidatesByIF"], p["CNofcandidatesByIF"], p["F0candidatesByAC"],
                                   p["ACofcandidatesByAC"], num(beta), num(w_ac), num(w_if),
                                   num(prm["F0searchLowerBound"]), num(prm["F0searchUpperBound"]))


@export(FILE + "zrefineF06m")
def _(x, fs, f0raw, fftl, eta, nhmx, shiftm, nl, nu):
    out = core.refine_f0(x.ravel(order="F"), num(fs), f0raw.ravel(order="F"), whole(fftl), num(eta), whole(nhmx),
                         num(shiftm), whole(nl), whole(nu))
    return tuple(o.reshape(1, -1) for o in out)


@export(FILE + "zfirstacAll")
def _(x, fs, n):
    fs = num(fs)
    centers = rnd(np.arange(1, whole(n) + 1) / 1000 * fs).astype(int)
    return core.first_autocorrelation(x.ravel(order="F"), fs, centers, 30).reshape(1, -1)
