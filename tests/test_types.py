import numpy as np
import pytest
import scipy.sparse as sp

from mlbridge import registry
from mlbridge.compare import compare
from mlbridge.data_io import Cell, Globals, StructArray, load_mat, read_raw, save_reply, to_matlab, to_python


def trip(tmp_path, v):
    save_reply(tmp_path / "x_out.mat", (v,))
    return read_raw(to_python(load_mat(tmp_path / "x_out.mat")["out"]), tmp_path / "x_out")[0]


VALUES = {"column cell": Cell(["a", np.ones((1, 1))], (2, 1)), "cell matrix": Cell(["a", "b", "c", "d"], (2, 2)),
          "struct array": StructArray([{"a": "x"}, {"a": "y"}, {"a": "z"}], (3, 1)), "empty cell": Cell([], (0, 0)),
          "char matrix": np.array(["ab", "cd"]), "text": "שלום é", "long field": {"a" * 60: np.ones((1, 1))},
          "nested": {"a": {"b": Cell([np.array([[True]]), np.array([[1 + 2j]])], (1, 2))}}, "int64": np.array([[2**63 - 1, -(2**63)]]),
          "uint64": np.array([[2**64 - 1]], "u8"), "sparse": sp.csc_array(np.eye(4)), "single": np.ones((2, 2), "f4"),
          "odd numbers": np.array([[0.0, -0.0, 5e-324, 1.7976931348623157e308, np.nan, np.inf, -np.inf, 2.0**53 + 2]])}


@pytest.mark.parametrize("name", VALUES)
def test_values_survive(tmp_path, name):
    v = VALUES[name]
    got = trip(tmp_path, v)
    d = compare(v, got, 0, 0)
    assert d.ok, d.text
    assert getattr(got, "shape", None) == getattr(v, "shape", None)


@pytest.mark.parametrize("v", [None, np.ones(3), np.ones((2, 2), "f2"), {"_a": 1}, {"a b": 1}, 2**60, np.array([[object()]])])
def test_refused(v):
    with pytest.raises(TypeError):
        to_matlab(v)


def test_plain_int_becomes_double():
    assert to_matlab(3).dtype == float


@pytest.mark.parametrize("e, g, text", [
    (np.ones((1, 1)), np.ones((1, 1), "i8"), "type: MATLAB double, Python int64"), ("a", "b", "text"),
    ({"a": np.ones((1, 1))}, {"b": np.ones((1, 1))}, "fields"), (Cell(["a"]), Cell(["a", "b"]), "shape"),
    ({"a": np.ones((1, 1))}, {"a": np.zeros((1, 1))}, ".a worst"), (np.array([[2**60]]), np.array([[2**60 + 1]]), "element"),
    (sp.csc_array(np.eye(3)), sp.csc_array(np.eye(3) * 2), "worst")])
def test_differences_are_named(e, g, text):
    d = compare(e, g, 1e-12, 0)
    assert not d.ok and text in d.text


def test_globals():
    @registry.export("t/gain")
    def _(x, g):
        g["COUNT"] = g["COUNT"] + 1
        return x * g["GAIN"]

    out, g = registry.invoke("t/gain", [np.ones((1, 1))], 1, {"GAIN": np.array([[3.0]]), "COUNT": np.array([[1.0]])})
    assert out[0].item() == 3 and g.changed == ["COUNT"] and g["COUNT"].item() == 2
    with pytest.raises(KeyError, match="mlb.globals"):
        g["OTHER"] = 1
    with pytest.raises(ValueError):
        g["GAIN"][0, 0] = 5


def test_missing_output():
    registry.export("t/one")(lambda: np.ones((1, 1)))
    with pytest.raises(ValueError, match="asked t/one for 2"):
        registry.invoke("t/one", [], 2)
