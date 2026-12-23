"""Pitch-analysis functions ported from legacy_STRAIGHT (Apache-2.0), MulticueF0v14.m."""
import numpy as np
from scipy.fft import rfft

from mlcompat import colon, fftfilt, hanning, rnd


class NeedsRandomInput(ValueError):
    """The MATLAB code would add random noise here."""


def first_autocorrelation(x, fs, center, window_ms):
    """One value per window centre."""
    wl = int(rnd(fs * window_ms / 1000))
    nfft = 2 ** int(np.ceil(np.log2(wl)))
    at = np.atleast_1d(center)[:, None] + np.arange(1, wl + 1) - int(rnd(wl / 2))
    xt = x[np.clip(at, 1, x.size) - 1]
    if (np.abs(xt).sum(axis=1) < 1e-20).any():
        raise NeedsRandomInput("silent frame in first_autocorrelation")
    fx = np.arange(nfft) / nfft * fs
    last = min(int(np.argmin(np.abs(fx - 4000))) + 1, nfft // 2)
    f = rfft(xt * hanning(wl), nfft, axis=1)[:, :last]
    power = f.real ** 2 + f.imag ** 2
    c = np.cos(2 * np.pi * fx[:last] / (fx[last - 1] * 2))
    return (c * power).sum(axis=1) / power.sum(axis=1)


def analytic_filterbank(x, fs, f0floor, channels, per_octave, stretch, harmonic):
    t0 = 1 / f0floor
    wl = 2 ** int(np.ceil(np.log(rnd(6 * t0 * fs * stretch)) / np.log(2)))
    padded = np.concatenate([x, np.zeros(wl)])
    base = (np.arange(1, wl + 1) - wl / 2) / fs
    out = np.zeros((channels, x.size), complex)
    scale = 1.0
    for k in range(channels):
        t = base * scale
        t = t[np.abs(t) < 3.5 * stretch * t0]
        w1 = np.exp(-np.pi * (t / t0 / stretch) ** 2)
        w2 = np.maximum(0, 1 - np.abs(t / t0 / stretch))
        w = np.convolve(w2[w2 > 0], w1)
        w = w[np.abs(w) > 0.00001]
        bias = int(rnd((w.size - 1) / 2))
        at = rnd(np.arange(1, w.size + 1) - bias + t.size / 2).astype(int) - 1
        w = w * np.exp(2j * np.pi * harmonic * t[at] / t0)
        out[k] = fftfilt(w, padded)[bias:bias + x.size] * np.sqrt(scale)
        scale *= 2.0 ** (1 / per_octave)
    return out


def smooth_map(values, fs, f0floor, per_octave, stretch, min_ms, spread):
    channels, frames = values.shape
    t0 = 1 / f0floor
    wl = 2 ** int(np.ceil(np.log(rnd(6 * t0 * fs * stretch)) / np.log(2)))
    base = (np.arange(1, wl + 1) - wl / 2) / fs
    pad = np.zeros(wl)
    out = np.empty_like(values)
    scale = 1.0
    for k in range(channels):
        t = base * scale
        t = t[np.abs(t) < 3.5 * stretch * t0]
        bias = int(rnd((t.size - 1) / 2))
        w1 = np.exp(-np.pi * (t / (t0 * (1 - spread)) / stretch) ** 2)
        w2 = np.exp(-np.pi * (t / (t0 * (1 + spread)) / stretch) ** 2)
        a = fftfilt(w1 / w1.sum(), np.concatenate([values[k], pad]))[bias:bias + frames]
        out[k] = 1 / fftfilt(w2 / w2.sum(), np.concatenate([1 / a, pad]))[bias:bias + frames]
        if t0 * stretch / scale * 1000 > min_ms:
            scale *= 2.0 ** (1 / per_octave)
    return out


def _peak(y, at):
    d1, d2 = y[1] - y[0], y[2] - y[1]
    a, b = d1 - d2, (d1 + d2) / 2
    return y[1] + 0.5 * a * (b / a) ** 2 + b * (b / a), b / a + at - 1


def combine_candidates(f0_if, cn_if, f0_ac, cn_ac, beta, weight_ac, weight_if, f0floor, f0ceil):
    n = min(max(f0_if.shape), max(f0_ac.shape))
    per_octave = 24
    grid = f0floor * 2.0 ** (np.arange(int(np.ceil(np.log2(f0ceil / f0floor)) * per_octave)) / per_octave)
    lg = np.log2(grid)
    rel_if, rel_ac = (np.maximum(0.000000001, (c - c[:, 0].min()) / (c[:, 0].max() - c[:, 0].min()))
                      for c in (cn_if, cn_ac))

    def density(rel, f):
        return sum(rel[:n, j, None] ** 2 * np.exp(-((np.log2(f[:n, j, None]) - lg) / beta) ** 2) for j in range(3))

    m = np.sqrt(weight_if * density(rel_if, f0_if) + weight_ac * density(rel_ac, f0_ac)) / np.sqrt(2)
    is_peak = np.diff(m, prepend=m[:, :1]) * np.diff(m, append=m[:, -1:]) < 0
    ranked = np.argsort(np.where(is_peak, -m, np.inf), axis=1, kind="stable")
    count = is_peak.sum(axis=1)
    at = np.take_along_axis(ranked, np.minimum(np.arange(6), np.maximum(count, 1)[:, None] - 1), axis=1)
    found = count > 0
    rows = np.flatnonzero(found)[:, None]
    f0, pl = np.zeros((n, 6)), np.zeros((n, 6))
    pl[found], f0[found] = _peak([m[rows, at[found] + d] for d in (-1, 0, 1)], at[found] + 1)
    return f0floor * 2.0 ** (f0 / per_octave), pl


def _derivative_norms(f):
    n = 100
    x = np.arange(3 * n + 1) / n
    t = x + 0.0000001
    g = np.exp(-np.pi * t ** 2) * (np.sin(np.pi * t + 0.0001) / (np.pi * t + 0.0001)) ** 2
    dg = np.append(np.diff(g), 0) * n / 2 / np.pi / f
    xx = 2 * np.pi * f * x
    return ((xx * dg) ** 2).sum() / n, ((xx ** 2 * dg) ** 2).sum() / n


def refine_f0(x, fs, f0raw, nfft, eta, harmonics, shift_ms, first, last):
    frames = f0raw.size
    f0i = np.where(f0raw == 0, 160.0, f0raw)
    half = nfft // 2 + 1
    fax = np.arange(half) / nfft * fs
    shift = shift_ms / 1000 * fs
    x = np.concatenate([np.zeros(nfft), x, np.zeros(nfft)])
    tt = (np.arange(1, nfft + 1) - nfft / 2) / fs
    rr = np.exp(-1j * np.arange(half) / nfft * 2 * np.pi)[:, None]
    w1 = np.maximum(0, 1 - np.abs(tt * 100 / eta))
    w1 = w1[w1 > 0]
    wg = np.exp(-np.pi * (tt * 100 / eta) ** 2)
    wg = wg[np.abs(wg) > 0.0002]
    wo = fftfilt(wg, np.concatenate([w1, np.zeros(wg.size)]))
    nlo = wo.size - 1
    xo = np.arange(wo.size) / nlo
    if first * last < 0:
        first, last = 1, frames
    k = np.arange(first - 1, last)
    f0i[k] = np.maximum(f0i[k], 40)
    position = [colon(0, 1 / nlo * f / 100, 1) for f in f0i[k]]
    size = np.array([p.size for p in position])
    longest = size.max()
    inside = np.arange(longest)[:, None] < size
    wa = np.zeros((longest, k.size))
    wa.T[inside.T] = np.interp(np.concatenate(position), xo, wo)
    at = np.arange(longest)[:, None] + rnd(nfft - size / 2 + k * shift).astype(int)
    at = np.minimum(at, x.size - 2)
    dc = (x[at] * inside).sum(axis=0) / size
    if ((np.abs(x[at - 1]) * inside).sum(axis=0) < 1e-20).any():
        raise NeedsRandomInput("silent frame in refine_f0")
    f0_, f1, f2 = (rfft((x[at + d] - dc) * wa, nfft, axis=0) for d in (-1, 0, 1))
    for f in (f0_, f1, f2):
        f[f == 0] += 0.000000001
    fd, fd0 = f2 * rr - f1, f1 * rr - f0_
    p, p0 = (f.real ** 2 + f.imag ** 2 for f in (f1, f0_))
    crf = fax[:, None] + (f1.real * fd.imag - f1.imag * fd.real) / p * fs / np.pi / 2
    crf0 = fax[:, None] + (f0_.real * fd0.imag - f0_.imag * fd0.real) / p0 * fs / np.pi / 2
    pif, dpif, pwm = (np.zeros((half, frames)) for _ in range(3))
    pif[:, k] = crf * 2 * np.pi
    dpif[:, k] = (crf - crf0) * 2 * np.pi
    pwm[:, k] = np.sqrt(p)
    both = np.full((half, 1), 2.0)
    both[[0, -1]] = 1
    ac1 = np.zeros(frames)
    ac1[k] = (both * np.cos(2 * np.pi * np.arange(half) / nfft)[:, None] * p).sum(axis=0) / (both * p).sum(axis=0)
    step = fs / nfft * 2 * np.pi
    slope = np.diff(pif, axis=0, append=pif[-1:]) / step
    dslope = np.diff(dpif, axis=0, append=dpif[-1:]) / step * fs
    c1, c2 = _derivative_norms(shift_ms)
    fxx = (np.arange(half) + 0.5) / nfft * fs * 2 * np.pi
    with np.errstate(over="ignore"):
        c2 = np.cumprod(np.concatenate([[c2], (fxx / 2 / np.pi) ** 2]))[1:, None]
        noise = (dslope / np.sqrt(c2)) ** 2 + (slope / np.sqrt(c1)) ** 2
    sml = int(rnd(1.5 * fs / 1000 / 2 / shift_ms)) * 2 + 1
    smb = int(rnd((sml - 1) / 2))
    h = hanning(sml)
    pad = np.zeros((half, sml * 2))
    s = fftfilt(h ** 2 / (h ** 2).sum(), np.hstack([noise, pad]) + 0.00001)
    s[s == 0] += 0.0000000001
    s = 1 / fftfilt(h / h.sum(), 1 / s)
    s = s[:, np.maximum(1, np.arange(1, frames + 1) + sml - 2) - 1]
    sp = fftfilt(h / h.sum(), np.hstack([pwm, pad]))
    sp[sp == 0] += 0.00000001
    freq = fftfilt(h / h.sum(), np.hstack([pwm * pif, pad]) + 0.00001) / sp
    freq = freq[:, smb:smb + frames]
    s, freq = s.ravel(order="F"), freq.ravel(order="F")
    bins = np.maximum(0, f0i / fs * nfft)
    at = np.arange(frames) * half + 1.0
    fq, vv = np.zeros((harmonics, frames)), np.zeros((harmonics, frames))
    for k in range(1, harmonics + 1):
        at = at + bins
        lo = np.floor(at).astype(int) - 1
        part = at - np.floor(at)
        vv[k - 1] = (s[lo] + part * (s[lo + 1] - s[lo])) / (k * k)
        fq[k - 1] = (freq[lo] + part * (freq[lo + 1] - freq[lo])) / 2 / np.pi / k
    voiced = f0raw > 0
    total = 1 / (1 / vv).sum(axis=0)
    root = np.emath.sqrt(vv)
    f0 = (fq / root).sum(axis=0) / (1 / root).sum(axis=0) * voiced
    return f0, np.emath.sqrt(1 / total) * voiced + ~voiced, ac1
