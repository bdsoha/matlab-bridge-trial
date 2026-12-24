import sys
from pathlib import Path

from mlbridge.scan import rank, scan

sys.path.insert(0, str(Path(__file__).parents[1] / "trial/sim"))
import generate  # noqa: E402

ROOT = Path(__file__).parent / "fixtures/shapes"


def hidden():
    fs = scan(sorted(ROOT.glob("*.m")), ROOT)
    return {f.name: {(h["kind"], h["name"]) for h in f.hidden} for f in fs}


def test_inner_functions():
    h = hidden()
    assert h["inner"] == set()
    assert h["helper"] == {("global_read", "GAIN"), ("global_write", "OFFSET"), ("global_unused", "UNUSED"),
                           ("persistent", "count")}
    assert h["noisy"] == {("random", None), ("undeclared_name", "missingthing"), ("file_read", None),
                          ("load_creates_vars", None), ("console_output", None)}


def test_script():
    h = hidden()["hugescript"]
    assert {("load_creates_vars", None), ("dynamic_code", None), ("undeclared_name", "signal"),
            ("gui_state", None)} <= h


FLAGS = {"global_read": "global_read", "global_write": "global_write", "global_unused": "global_unused",
         "persistent": "persistent", "random": "random", "clock": "clock", "dynamic_code": "dynamic_code",
         "console_output": "console_output", "file_write": "file_write", "session_state": "session_state",
         "gui_state": "gui_state", "path": "session_state", "nested": "nested", "caller": "caller_workspace",
         "encoding": "source_encoding"}
NOT_SEEN = {"function_handle"}


def test_scanner_agrees_with_the_generated_program(tmp_path):
    generate.generate(tmp_path, functions=300, sections=40)
    found = {f.name: f for f in scan(sorted(tmp_path.glob("*.m")), tmp_path)}
    rows = [line.split("\t") for line in (tmp_path / "sim_manifest.txt").read_text().splitlines()]
    assert {r[5] for r in rows} - {"-"} == set(FLAGS) | NOT_SEEN
    for unit, name, outcome, exact, names, flag, pattern in rows:
        f = found[name.split("/")[-1]]
        kinds = {h["kind"] for h in f.hidden}
        if flag in FLAGS:
            assert FLAGS[flag] in kinds, (unit, kinds)
        if flag in ("-", *NOT_SEEN):
            assert rank(f) == "ready", (unit, kinds)
        assert (rank(f) == "call directly") == (outcome == "direct"), (unit, kinds)
        listed = {h["name"] for h in f.hidden if h["kind"] in ("global_read", "global_write")}
        assert listed == set(names.split(",")) - {"-"}, (unit, listed)
    nested = [f for f in found.values() if f.parent]
    assert nested and all(rank(f) == "moves with its parent" for f in nested)
    script = {h["kind"] for h in found["sim_script"].hidden}
    assert {"load_creates_vars", "dynamic_code", "global_write", "session_state", "undeclared_name"} <= script


def test_workspace_of_the_caller_and_of_the_base(tmp_path):
    (tmp_path / "a.m").write_text("function y = a(x, where)\nassignin('base', 'kept', x);\ny = evalin(where, 'z');\n"
                                  "if exist('x', 'var') && exist('settings.mat', 'file'), y = 1; end\n")
    kinds = {(h["kind"], h["note"]) for h in scan([tmp_path / "a.m"], tmp_path)[0].hidden}
    assert kinds == {("base_workspace", "assignin"), ("caller_workspace", "evalin"), ("dynamic_code", "evalin"),
                     ("file_read", "exist")}
