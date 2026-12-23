import numpy as np
import pytest
import scipy.io as sio

from mlbridge.data_io import load_mat, load_request, read_raw, save_reply, to_python

BIG = {"double": np.random.default_rng(1).normal(size=(500, 400)), "complex": np.ones((400, 500)) * (1 + 2j),
       "single": np.ones((700, 800), "f4"), "logical": np.arange(1_200_000).reshape(1000, 1200) % 3 == 0,
       "int16": np.arange(900_000, dtype="i2").reshape(900, 1000), "3-D": np.arange(240_000.0).reshape(20, 300, 40),
       "transposed": np.arange(300_000.0).reshape(300, 1000).T, "strided": np.arange(600_000.0).reshape(300, 2000)[:, ::2]}


@pytest.mark.parametrize("name", BIG)
def test_large_arrays_survive(tmp_path, name):
    v = BIG[name]
    save_reply(tmp_path / "x_out.mat", (np.ones((1, 1)), v))
    assert (tmp_path / "x_out_2.bin").exists()
    got = read_raw(to_python(load_mat(tmp_path / "x_out.mat")["out"]), tmp_path / "x_out")[1]
    assert got.dtype == v.dtype and got.shape == v.shape
    np.testing.assert_array_equal(got, v)
    assert not list(tmp_path.glob("*.bin"))
