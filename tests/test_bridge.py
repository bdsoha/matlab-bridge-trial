import numpy as np
import pytest
import scipy.io as sio

from mlbridge.compare import compare
from mlbridge.data_io import load_request, to_matlab


def roundtrip(tmp_path, args):
    sio.savemat(tmp_path / "r.mat", {"r": {"id": "f", "nargout": 1.0, "args": to_matlab(args)}})
    return load_request(tmp_path / "r.mat")["args"]


@pytest.mark.parametrize("v", [np.array([[1 + 2j, 3]]), np.array([[True, False]]), np.zeros((0, 3)), np.ones((4, 1)),
                               np.array([[1, -2]], "i1"), np.array([[np.nan, np.inf]]), np.arange(24.0).reshape(2, 3, 4)])
def test_arrays_keep_type_and_shape(tmp_path, v):
    for got in (roundtrip(tmp_path, [v])[0], roundtrip(tmp_path, [{"a": [v]}])[0]["a"][0]):
        assert got.dtype == v.dtype and got.shape == v.shape
        np.testing.assert_array_equal(got, v)


def test_complex_and_logical_together(tmp_path):
    a, b = roundtrip(tmp_path, [np.array([[1j]]), np.array([[True]])])
    assert a[0, 0] == 1j and b.dtype == bool


def test_text(tmp_path):
    assert roundtrip(tmp_path, ["abc", ""]) == ["abc", ""]


def test_1d_is_refused():
    with pytest.raises(TypeError, match="1-D"):
        to_matlab(np.ones(3))


def test_compare_sees_imaginary_error_shape_and_nan():
    assert not compare(np.array([[1 + 1j]]), np.array([[1 + 2j]]), 1e-12, 1e-13).ok
    assert "transposed" in compare(np.ones((1, 3)), np.ones((3, 1)), 1, 1).text
    assert not compare(np.array([[np.nan]]), np.array([[1.0]]), 1, 1).ok
    assert compare(np.array([[np.nan, 1]]), np.array([[np.nan, 1]]), 0, 0).ok
