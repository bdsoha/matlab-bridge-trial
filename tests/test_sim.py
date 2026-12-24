import importlib
import sys
from pathlib import Path

import numpy as np

from mlbridge import registry
from mlbridge.data_io import to_matlab, to_python

sys.path.insert(0, str(Path(__file__).parents[1] / "trial" / "sim"))
import generate  # noqa: E402


def test_every_generated_port_runs(tmp_path):
    calls = generate.generate(tmp_path, functions=160, sections=16)
    sys.path.insert(0, str(tmp_path))
    importlib.import_module("sim_ports")
    inputs, g = generate.python_inputs(), generate.python_globals()
    first, raised = {}, 0
    for name, pattern in calls:
        if not pattern.python:
            continue
        k = 1 + int(name.split("/u")[1][:4]) % 7
        for args, nout in pattern.calls:
            try:
                out, after = registry.invoke(name, [inputs[a] for a in args], nout, {n: g[n] for n in pattern.globals})
            except registry.MatlabError as e:
                assert pattern.catches and e.identifier == "sim:negative"
                raised += 1
                continue
            g.update({n: to_python(to_matlab(after[n])) for n in after.changed})
            if first.setdefault(pattern.name, (k, [], name))[2] == name:
                first[pattern.name][1].append(out)
    assert raised and len(first) >= len(generate.PATTERNS) - 2
    k, out, _ = first["recursion"]
    assert out[0][0].item() == 120 * k
    k, out, _ = first["while_break_continue"]
    assert out[0][0].item() == 64 + k
    k, out, _ = first["int_divide"]
    np.testing.assert_array_equal(out[0][0], np.clip(np.array([[13, -13, 6, 1]]) + k, -128, 127).astype("i1"))
    k, out, _ = first["int_saturate"]
    np.testing.assert_array_equal(out[0][0], np.clip(np.array([[127, -128, 100, 14]]) + k, -128, 127).astype("i1"))
    k, out, _ = first["sort_descend"]
    np.testing.assert_array_equal(out[0][1], np.array([[3, 1, 4, 2, 5.0]]) + k)
    k, out, _ = first["text_and_numbers"]
    assert out[0] == (f"{k},-1.500;-1e+06", ) + out[0][1:] and out[0][1].item() == 1009
    k, out, _ = first["persistent_counter"]
    assert [o[0].item() for o in out] == [k, 5 + k, 10 + k]
    k, out, _ = first["nargout_switch"]
    assert out[0][0].item() == 2 + k and out[1][1].shape == (8, 1)
    k, out, _ = first["text_other_language"]
    assert out[0][0] == {"mlb_text": out[0][0]["mlb_text"]} and out[0][0]["mlb_text"].shape == (1, 12)
    assert g["SIM_LOG"].shape[0] == 1 and g["SIM_CFG"]["last"].item() >= 1


def test_generated_matlab_names_every_function_once(tmp_path):
    generate.generate(tmp_path, functions=700, sections=24)
    rows = [line.split("\t") for line in (tmp_path / "sim_manifest.txt").read_text().splitlines()]
    assert len({r[1] for r in rows}) == len(rows) == 703
    for file in ("sim_lib", "sim_part2", "sim_part3"):
        text = (tmp_path / f"{file}.m").read_text()
        assert text.count("\nfunction ") + 1 == sum(r[1].startswith(file + "/") for r in rows) + 1
    assert "$" not in "".join(p.read_text() for p in tmp_path.glob("sim_*.*"))
