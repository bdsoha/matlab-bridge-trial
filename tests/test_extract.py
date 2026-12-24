import sys
from pathlib import Path

from mlbridge.extract import extract, plan, sections

sys.path.insert(0, str(Path(__file__).parents[1] / "trial/sim"))
import generate  # noqa: E402


def test_sections_of_the_generated_script(tmp_path):
    generate.generate(tmp_path, functions=80, sections=16)
    script = tmp_path / "sim_script.m"
    cuts = extract(script, "piece", sections(script))
    assert [not c.reasons for c in cuts] == [True, True, False, False, False, False, True, True] * 2
    first = cuts[0]
    assert (first.inputs, first.outputs, first.dropped) == (["out_0", "total", "result"], ["out_1", "total", "result"],
                                                            ["win", "k", "lo", "hi"])
    assert cuts[1].shared == ["SIM_GAIN"] and "\nglobal SIM_GAIN\n" in (tmp_path / "piece_s2.m").read_text()
    why = [" ".join(c.reasons) for c in cuts[2:6]]
    assert "eval runs text as code" in why[0] and "load creates variables by name" in why[1]
    assert "sim_sub runs a script in this workspace" in why[2] and "exist asks whether a variable exists" in why[3]
    text = (tmp_path / "sim_script_cut.m").read_text()
    assert "[out_1, total, result] = mlb.run(@piece_s1, out_0, total, result);" in text
    assert "eval(sprintf(" in text and "win = " not in text.split("%% section 3")[0]
    assert sorted(p.name for p in tmp_path.glob("piece_s*.m")) == [f"piece_s{k}.m" for k in (1, 10, 15, 16, 2, 7, 8, 9)]
    assert script.read_text().count("mlb.run") == 0


def write(tmp_path, text):
    path = tmp_path / "s.m"
    path.write_text(text)
    return path


def test_value_set_only_sometimes_is_passed_in_and_out(tmp_path):
    path = write(tmp_path, "x = 1;\ny = 2;\nif y > 1\n    x = 5;\nend\nz = y * 2;\ndisp(x + z)\n")
    cut = plan(path, 3, 6, "f")
    assert (cut.inputs, cut.outputs, cut.reasons) == (["y", "x"], ["x", "z"], [])


def test_value_named_in_later_text_is_kept(tmp_path):
    path = write(tmp_path, "a = 1;\nb = a + 1;\nc = b * 2;\nsave('f.mat', 'b');\neval('q = c;');\n")
    cut = plan(path, 2, 3, "f")
    assert (cut.inputs, cut.outputs, cut.dropped) == (["a"], ["b", "c"], [])


def test_lines_that_cut_through_a_block_are_refused(tmp_path):
    path = write(tmp_path, "t = 0;\nfor k = 1:3\n    t = t + k;\n    if t > 2, break, end\nend\nu = t;\n")
    assert "starts inside the lines" in plan(path, 2, 3, "f").reasons[-1]
    assert "closes a block that starts before" in " ".join(plan(path, 3, 5, "f").reasons)
    assert "belongs to a loop that starts before" in " ".join(plan(path, 3, 4, "f").reasons)
    assert plan(path, 2, 5, "f").reasons == []


def test_unknown_name_is_refused(tmp_path):
    path = write(tmp_path, "a = 1;\nb = a + left_by_another_script;\n")
    assert "left_by_another_script is unknown" in plan(path, 2, 2, "f").reasons[0]
