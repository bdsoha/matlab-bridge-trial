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


def histc(x, edges):
    """MATLAB histc for vectors only: the last bin counts values equal to the last edge, and the counts are oriented as x."""
    x, edges = np.asarray(x, float), np.asarray(edges, float).ravel()
    values = x.ravel()
    inside = values[(values >= edges[0]) & (values <= edges[-1])]
    counts = np.bincount(np.searchsorted(edges, inside, side="right") - 1, minlength=edges.size).astype(float)
    return counts.reshape(1, -1) if x.shape[0] == 1 else counts.reshape(-1, 1)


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


def power(a, b):
    """MATLAB a .^ b: NaN in either input gives NaN."""
    a, b = np.asarray(a), np.asarray(b)
    out = np.power(a, b)
    bad = np.isnan(a) | np.isnan(b)
    return np.where(bad, np.nan, out) if bad.any() else out


def sum(x, axis=None):
    """MATLAB sum: along the first dimension that is not 1, and integers add up as double."""
    x = np.asarray(x)
    if x.dtype.kind in "iub":
        x = x.astype(float)
    if axis is None:
        if x.shape == (0, 0):
            return np.zeros((1, 1), x.dtype)
        axis = next((i for i, n in enumerate(x.shape) if n != 1), 0)
    return np.sum(x, axis=axis, dtype=x.dtype, keepdims=True)


def norm(x):
    """MATLAB norm of a vector: scaled, so that huge values do not overflow."""
    x = np.abs(np.asarray(x) + 0.0).ravel()
    scale = x.max(initial=0)
    if scale == 0 or not np.isfinite(scale):
        return scale
    return scale * np.sqrt(np.sum((x / scale) ** 2))
