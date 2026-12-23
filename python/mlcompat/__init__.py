"""NumPy helpers that follow MATLAB's definitions. Temporary by design."""
import os

import numpy as np
from scipy.signal import lfilter

REFERENCE = os.environ.get("MLB_REFERENCE", "matlab")


def rnd(x):
    """MATLAB round: halves go away from zero."""
    return np.sign(x) * np.floor(np.abs(x) + 0.5)


def colon(start, step, stop):
    """start:step:stop, tolerating rounding in the last element."""
    n = int(np.floor((stop - start) / step * (1 + 3 * np.finfo(float).eps))) + 1
    return np.minimum(start + np.arange(max(n, 0)) * step, stop)


def hanning(n):
    """MATLAB's hanning has no zeros at the ends; Octave's does."""
    if REFERENCE == "octave":
        return np.ones(1) if n == 1 else 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n) / (n - 1))
    return 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(1, n + 1) / (n + 1))


def fftfilt(b, x):
    """FIR filter along the last axis, computed directly: one long FFT spreads round-off from large values to small ones."""
    return lfilter(b, [1.0], x, axis=-1)
