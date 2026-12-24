import numpy as np
import pytest
import scipy.io as sio
import scipy.sparse as sp

import mlcompat as ml

from mlbridge import data_io, registry
from mlbridge.compare import compare
from mlbridge.data_io import Cell, Globals, StructArray, Text, load_mat, load_request, read_raw, save_reply, to_matlab, to_python


def trip(tmp_path, v):
    save_reply(tmp_path / "x_out.mat", (v,))
    return read_raw(to_python(load_mat(tmp_path / "x_out.mat")["out"]), tmp_path / "x_out")[0]


VALUES = {"column cell": Cell(["a", np.ones((1, 1))], (2, 1)), "cell matrix": Cell(["a", "b", "c", "d"], (2, 2)),
          "struct array": StructArray([{"a": "x"}, {"a": "y"}, {"a": "z"}], (3, 1)), "empty cell": Cell([], (0, 0)),
          "char matrix": np.array(["ab", "cd"]), "text": "שלום é", "long field": {"a" * 60: np.ones((1, 1))},
          "nested": {"a": {"b": Cell([np.array([[True]]), np.array([[1 + 2j]])], (1, 2))}}, "int64": np.array([[2**63 - 1, -(2**63)]]),
          "struct without fields": {}, "struct array without fields": StructArray([{}, {}, {}, {}, {}, {}], (2, 3)),
          "struct without fields, inside": {"a": {}, "b": Cell([{}, np.ones((1, 1))], (1, 2))},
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


HEBREW = "\u05e9\u05dc\u05d5\u05dd \u00e9\u20ac"
UNICODE = {"hebrew": HEBREW, "emoji": "\U0001F600", "matrix": np.array([HEBREW, "abcdef"]),
           "emoji matrix": np.array(["\U0001F600", "ab"]), "in dict": {"a": {"b": HEBREW}},
           "in cell": Cell(["a", HEBREW, Cell(["\U0001F600"])]), "in struct array": StructArray([{"a": HEBREW}, {"a": "x"}]),
           "empty 1x0": Text((1, 0)), "empty 0x3": Text((0, 3))}


@pytest.mark.parametrize("name", UNICODE)
def test_text_outside_ascii_survives(tmp_path, name):
    v = UNICODE[name]
    got = trip(tmp_path, v)
    d = compare(v, got, 0, 0)
    assert d.ok, d.text
    assert getattr(got, "shape", None) == getattr(v, "shape", None)
    assert load_mat(tmp_path / "x_out.mat")["text"].item()


def test_marker_holds_utf16_codes():
    assert to_matlab("\U0001F600")["mlb_text"].tolist() == [[55357, 56832]]
    assert to_matlab(np.array(["\u00e9", "ab"]))["mlb_text"].tolist() == [[233, 32], [97, 98]]


def test_ascii_text_has_no_marker(tmp_path, monkeypatch):
    monkeypatch.setattr(data_io, "_marked", False)
    save_reply(tmp_path / "x_out.mat", ("abc", "", np.array(["ab", "cd"])))
    assert not load_mat(tmp_path / "x_out.mat")["text"].item()
    assert to_matlab("abc") == "abc"


def test_request_with_marker(tmp_path):
    text = {"mlb_text": np.array([[ord(c) for c in HEBREW]], "u2")}
    empty = {"mlb_text": np.zeros((1, 0), "u2")}
    args = np.array([text, empty], dtype=object).reshape(1, 2)
    sio.savemat(tmp_path / "r.mat", {"r": {"id": "f", "nargout": 1.0, "args": args}})
    got, none = load_request(tmp_path / "r.mat")["args"]
    assert got == HEBREW and none == "" and none.shape == (1, 0)


def test_power_keeps_nan():
    got = ml.power(np.array([[1, np.nan, np.nan, 2]]), np.array([[np.nan, 1, 0, 3]]))
    np.testing.assert_array_equal(got, [[np.nan, np.nan, np.nan, 8]])


def test_sum_follows_matlab():
    got = ml.sum(np.array([[100, 100]], "i1"))
    assert got.dtype == float and got.tolist() == [[200]]
    assert ml.sum(np.array([[True], [True]])).tolist() == [[2]]
    assert ml.sum(np.arange(6.0).reshape(2, 3)).tolist() == [[3, 5, 7]]
    assert ml.sum(np.zeros((0, 0))).tolist() == [[0]]
    assert ml.sum(np.ones((1, 2), "f4")).dtype == np.float32


def test_norm_does_not_overflow():
    np.testing.assert_allclose(ml.norm(np.array([[3e300], [4e300]])), 5e300)
    assert ml.norm(np.zeros((3, 1))) == 0 and ml.norm(np.zeros((0, 0))) == 0
    assert ml.norm(np.array([[np.inf, 1]])) == np.inf and np.isnan(ml.norm(np.array([[np.nan, 1]])))
