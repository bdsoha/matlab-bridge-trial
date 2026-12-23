"""NumPy helpers that follow MATLAB's definitions. Temporary by design."""
import numpy as np
from scipy.signal import lfilter


def rnd(x):
    """MATLAB round: halves go away from zero."""
    return np.sign(x) * np.floor(np.abs(x) + 0.5)


def colon(start, step, stop):
    """start:step:stop, tolerating rounding in the last element."""
    n = int(np.floor((stop - start) / step * (1 + 3 * np.finfo(float).eps))) + 1
    return np.minimum(start + np.arange(max(n, 0)) * step, stop)


def hanning(n):
    """MATLAB's hanning has no zeros at the ends; its hann does."""
    return 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(1, n + 1) / (n + 1))


def fftfilt(b, x):
    """FIR filter along the last axis, computed directly: one long FFT spreads round-off from large values to small ones."""
    return lfilter(b, [1.0], x, axis=-1)


def integer(x, kind):
    """MATLAB's int8(x) to uint64(x): halves go away from zero, limits hold, NaN becomes 0."""
    limits = np.iinfo(kind)
    x = rnd(np.nan_to_num(np.asarray(x, float), nan=0.0, posinf=np.inf, neginf=-np.inf))
    low, high = x <= limits.min, x >= limits.max
    return np.where(low, limits.min, np.where(high, limits.max, np.where(low | high, 0, x).astype(kind))).astype(kind)


def mod(x, m):
    """MATLAB mod: the sign of m, x when m is 0, and 0 when x/m is a whole number apart from round-off."""
    x, m = np.broadcast_arrays(np.asarray(x, float), np.asarray(m, float))
    with np.errstate(all="ignore"):
        q = x / m
        r = np.mod(x, m)
        whole = (np.abs(q - rnd(q)) <= np.finfo(float).eps * np.abs(q)) & (m != np.floor(m)) & np.isfinite(q)
    return np.where(m == 0, x, np.where(whole, 0.0, r))


def rem(x, m):
    """MATLAB rem: the sign of x, NaN when m is 0."""
    x, m = np.broadcast_arrays(np.asarray(x, float), np.asarray(m, float))
    with np.errstate(all="ignore"):
        q = x / m
        whole = (np.abs(q - rnd(q)) <= np.finfo(float).eps * np.abs(q)) & (m != np.floor(m)) & np.isfinite(q)
        return np.where(whole, 0.0, np.fmod(x, m))


def std(x, axis=None):
    """MATLAB std: divides by n-1, and gives 0 for a single value."""
    n = np.asarray(x).size if axis is None else np.asarray(x).shape[axis]
    return np.std(x, axis=axis, ddof=min(1, n - 1))


def sort_descending(x, axis=-1):
    """MATLAB sort(x, 'descend'): equal values keep their order. NaN comes first."""
    x = np.asarray(x, float)
    order = np.argsort(np.where(np.isnan(x), -np.inf, -x), axis=axis, kind="stable")
    return np.take_along_axis(x, order, axis=axis), order
