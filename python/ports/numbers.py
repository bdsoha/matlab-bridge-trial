"""The calculations of suite_numbers in NumPy. Keys ending in _naive show a habit that differs from MATLAB."""
import mlcompat as ml
import numpy as np
import scipy.linalg as la
import scipy.special as sf
from mlbridge.registry import export
from scipy.signal import lfilter


def row(*v, dtype=float):
    return np.array([v], dtype)


@export("demo/numbers")
def _(d):
    x, y, p, A, many = d["x"], d["y"], d["p"], d["A"], d["many"]
    a7, m7 = row(-7, 7, -7, 5.5, 5, -1), row(3, -3, -3, 0, np.inf, np.inf)
    f1 = x.ravel()
    one = np.arange(1.0, 1001)
    with np.errstate(all="ignore"):
        return {
            "sum": x.sum(), "sum_big": d["big"].sum(), "sum_tiny": d["tiny"].sum(), "sum_mixed_naive": d["mixed"].sum(),
            "sum_many": many.sum(), "sum_single": many.astype("f4").sum(), "cumsum": np.cumsum(x, axis=0),
            "prod": np.prod(1 + x * 1e-3), "mean": x.mean(), "var": x.var(ddof=1), "var_naive": x.var(), "std": ml.std(x),
            "std_naive": x.std(), "norm": np.linalg.norm(x), "norm_big": ml.norm(x * 1e300), "norm_big_naive": np.linalg.norm(x * 1e300),
            "dot": x.T @ y, "median": np.median(x[:10]), "trapz": np.trapezoid(f1),
            "matmul": A @ A, "solve": np.linalg.solve(A, d["b"]), "solve_hilbert": np.linalg.solve(d["H"], np.ones((8, 1))),
            "inv": np.linalg.inv(A), "det": np.linalg.det(A / 10), "eig": np.linalg.eigvalsh(A + A.T).reshape(-1, 1),
            "svd": np.linalg.svd(A, compute_uv=False).reshape(-1, 1), "expm": la.expm(A / 10),
            "fft": np.fft.fft(x, axis=0), "fft_pad": np.fft.fft(x, 4096, axis=0), "ifft": np.fft.ifft(np.fft.fft(x, axis=0), axis=0).real,
            "conv": np.convolve(f1, y.ravel()).reshape(-1, 1), "filter": lfilter(d["f"].ravel(), [1.0], x, axis=0),
            "filter_iir": lfilter([1.0], [1, -0.9], x, axis=0),
            "exp": np.exp(x), "expm1": np.expm1(x * 1e-9), "log": np.log(p), "log1p": np.log1p(p * 1e-9), "log2": np.log2(p),
            "log10": np.log10(p), "sin": np.sin(x), "sin_large": np.sin(d["large"]), "cos_large": np.cos(d["large"]), "tan": np.tan(x),
            "atan2": np.arctan2(x, y), "tanh": np.tanh(x), "sqrt": np.sqrt(p), "power": p ** x, "cube": x ** 3, "gamma": sf.gamma(p),
            "erf": sf.erf(x), "hypot": np.hypot(d["big"], d["big"]), "tiny_times": d["tiny"] * 3,
            "polyfit": np.polyfit(f1, y.ravel(), 3).reshape(1, -1), "polyval": np.polyval([1, -2, 3, 4], x),
            "interp1": np.interp(ml.colon(1, 0.37, 999), one, f1).reshape(-1, 1), "linspace": np.linspace(0, 1, 7).reshape(1, -1),
            "colon": ml.colon(0, 0.1, 1).reshape(1, -1), "colon_naive": np.arange(0, 1, 0.1).reshape(1, -1),
            "flint": 2.0**53 + 1, "overflow": np.float64(1.7976931348623157e308) * 2,
            "round_half": ml.rnd(row(-2.5, -1.5, -0.5, 0.5, 1.5, 2.5)), "round_half_naive": np.round(row(-2.5, -1.5, -0.5, 0.5, 1.5, 2.5)),
            "mod": ml.mod(a7, m7), "mod_naive": np.mod(a7, m7), "mod_tenth": ml.mod(row(0.3, 1, -0.3), 0.1),
            "mod_tenth_naive": np.mod(row(0.3, 1, -0.3), 0.1), "rem": ml.rem(a7, m7), "rem_naive": np.fmod(a7, m7),
            "max_nan": np.nanmax(d["v"]), "max_nan_naive": d["v"].max(), "sort_nan": np.sort(d["v"], axis=1),
            "sort_ties": ml.sort_descending(row(1, 2, 1, 2, 1))[1] + 1.0, "sort_ties_naive": np.argsort(row(1, 2, 1, 2, 1))[:, ::-1] + 1.0,
            "std_single": ml.std(row(5)), "std_single_naive": np.std(row(5), ddof=1), "sum_empty": np.zeros((0, 0)).sum(),
            "mean_empty": np.float64(np.nan), "max_empty": np.zeros((0, 0)),
            "sqrt_negative": np.emath.sqrt(row(-1, 4)), "sqrt_negative_naive": np.sqrt(row(-1, 4)),
            "log_negative": np.emath.log(row(-1, 1)), "log_negative_naive": np.log(row(-1, 1)),
            "root_negative": np.emath.power(-8, 1 / 3), "root_negative_naive": np.power(-8.0, 1 / 3),
            "zero_powers": ml.power(row(0, np.inf, np.nan), 0), "zero_powers_naive": np.power(row(0, np.inf, np.nan), 0),
            "nan_powers": ml.power(row(1, np.nan), row(np.nan, 1)), "nan_powers_naive": np.power(row(1, np.nan), row(np.nan, 1)),
            "int_round": ml.integer(row(2.5, 3.5, -2.5, 0.49), "i4"), "int_round_naive": row(2.5, 3.5, -2.5, 0.49).astype("i4"),
            "int_limits": ml.integer(row(3e9, -3e9, np.nan, np.inf), "i4"), "int_limits_naive": row(3e9, -3e9, np.nan, np.inf).astype("i4"),
            "int_add": ml.integer(row(100) + row(100), "i1"), "int_add_naive": row(100, dtype="i1") + row(100, dtype="i1"),
            "int_divide": ml.integer(row(7, -7, 1, 5) / 2, "i4"), "int_divide_naive": row(7, -7, 1, 5, dtype="i4") // 2,
            "uint_subtract": ml.integer(row(3) - row(5), "u1"), "uint_subtract_naive": row(3, dtype="u1") - row(5, dtype="u1"),
            "int_scale": ml.integer(row(10) * 2.65, "i4"), "int_scale_naive": row(10, dtype="i4") * 2.65,
            "int_sum": ml.sum(row(100, 100, dtype="i1")), "int_sum_naive": row(100, 100, dtype="i1").sum(),
            "single_double": np.float32(1) / np.float32(3) * np.float32(0.1), "single_double_naive": np.float32(1) / 3 * np.float64(0.1),
            "int_from_large": np.int64(2**53) + np.int64(1), "logical_sum": float(row(1, 1, 0, dtype=bool).sum()),
            "logical_sum_naive": row(1, 1, 0, dtype=bool).sum(), "logical_add": 2.0, "logical_add_naive": np.True_ + np.True_,
            "reshape": np.arange(1.0, 7).reshape(2, 3, order="F"), "reshape_naive": np.arange(1.0, 7).reshape(2, 3),
            "flatten": np.array([[1.0, 2], [3, 4]]).reshape(-1, 1, order="F"), "flatten_naive": np.array([[1.0, 2], [3, 4]]).reshape(-1, 1),
            "find": np.flatnonzero(row(0, 1, 0, 1)).reshape(1, -1) + 1.0, "find_naive": np.flatnonzero(row(0, 1, 0, 1)).reshape(1, -1).astype(float),
            "unique": np.unique(row(3, 1, 3, 2, 1), return_index=True)[1].reshape(-1, 1) + 1.0, "diff": np.diff(x, axis=0),
            "kron": np.kron(row(1, 2), row(1, 3).T), "cross": np.cross(row(1, 2, 3), row(4, 5, 6)),
            "bitshift": np.uint8(200) << np.uint8(1), "char_add": float(ord("a") + 1), "floor_divide": float(-7 // 2), "fix": np.trunc(row(-2.7, 2.7)),
        }
