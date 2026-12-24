import sys
from pathlib import Path

from mlbridge.extract import extract, plan, sections

sys.path.insert(0, str(Path(__file__).parents[1] / "trial/sim"))
import generate  # noqa: E402


def test_sections_of_the_generated_script(tmp_path):
    generate.generate(tmp_path, functions=80, sections=16)
    script = tmp_path / "sim_script.m"
    cuts = extract(script, "piece", sections(script), keep=("result",))
    assert [not c.reasons for c in cuts] == [True, True, False, False, True, False, True, True] * 2
    first = cuts[0]
    assert (first.inputs, first.outputs, first.dropped) == (["out_0", "total", "result"], ["out_1", "total", "result"],
                                                            ["win", "k", "lo", "hi"])
    assert cuts[1].shared == ["SIM_GAIN"] and "\nglobal SIM_GAIN\n" in (tmp_path / "piece_s2.m").read_text()
    why = [" ".join(c.reasons) for c in cuts[2:6]]
    assert "eval runs text as code" in why[0] and "load creates variables by name" in why[1]
    assert "exist asks whether a variable exists" in why[3]
    assert (cuts[4].inputs, cuts[4].outputs, cuts[4].shared) == (["out_4", "result"], ["out_5", "result"], ["SIM_LOG"])
    assert cuts[-1].outputs == ["result"]
    text = (tmp_path / "sim_script_cut.m").read_text()
    assert "[out_1, total, result] = mlb.run(@piece_s1, out_0, total, result);" in text
    assert "eval(sprintf(" in text and "win = " not in text.split("%% section 3")[0]
    assert sorted(p.name for p in tmp_path.glob("piece_s*.m")) == [f"piece_s{k}.m" for k in (1, 10, 13, 15, 16, 2, 5, 7, 8, 9)]
    assert script.read_text().count("mlb.run") == 0


def test_without_names_to_keep_every_variable_is_left_behind(tmp_path):
    generate.generate(tmp_path, functions=80, sections=16)
    script = tmp_path / "sim_script.m"
    cuts = extract(script, "piece", sections(script))
    assert "lo is set only on some paths and does not exist before the lines" in cuts[0].reasons[0]
    assert (cuts[1].outputs, cuts[1].unread, cuts[1].dropped) == (["peaks_2", "out_2", "names", "result"], ["peaks_2"], ["k"])
    assert cuts[-1].outputs == ["M_16", "v_16", "out_16", "result"]


def write(tmp_path, text):
    path = tmp_path / "s.m"
    path.write_text(text)
    return path


def test_value_set_only_sometimes_is_passed_in_and_out(tmp_path):
    path = write(tmp_path, "x = 1;\ny = 2;\nif y > 1\n    x = 5;\nend\nz = y * 2;\ndisp(x + z)\n")
    cut = plan(path, 3, 6, "f")
    assert (cut.inputs, cut.outputs, cut.reasons) == (["y", "x"], ["x", "z"], [])


def test_value_that_may_not_exist_afterwards_is_refused(tmp_path):
    path = write(tmp_path, "y = 2;\nif y > 1\n    x = 5;\nend\nz = y;\n")
    assert plan(path, 2, 4, "f").reasons == ["x is set only on some paths and does not exist before the lines"]
    assert plan(path, 2, 4, "f", keep=("z",)).reasons == []


def test_cleared_variable_is_cleared_after_the_call(tmp_path):
    path = write(tmp_path, "a = 1;\nb = 2;\nc = a + b;\nclear a\nd = c;\n")
    cut = plan(path, 3, 4, "f")
    assert (cut.inputs, cut.outputs, cut.cleared, cut.reasons) == (["a", "b"], ["c"], ["a"], [])
    extract(path, "f", [(3, 4)])
    assert (tmp_path / "s_cut.m").read_text().splitlines()[2:4] == ["c = mlb.run(@f, a, b);", "clear a"]
    path = write(tmp_path, "a = 1;\nclear all\nb = 2;\n")
    assert "clear removes variables that cannot be named from the text" in plan(path, 2, 3, "f").reasons[0]


def test_clear_by_pattern_and_clear_on_some_paths(tmp_path):
    path = write(tmp_path, "a_tmp = 1;\nb_tmp = 2;\nc = a_tmp + b_tmp;\nclear *_tmp\nd = c;\n")
    cut = plan(path, 3, 4, "f")
    assert (cut.inputs, cut.outputs, cut.cleared, cut.reasons) == (["a_tmp", "b_tmp"], ["c"], ["a_tmp", "b_tmp"], [])
    path = write(tmp_path, "a = 1;\nc = a;\nif c > 0\n    clear a\nend\nd = c;\n")
    assert plan(path, 2, 5, "f").reasons == ["a is cleared only on some paths: it may or may not exist after the lines"]
    cut = plan(path, 2, 5, "f", keep=("d",))
    assert (cut.inputs, cut.outputs, cut.cleared, cut.reasons) == (["a"], ["c"], [], [])


def test_value_read_in_another_branch_is_an_input(tmp_path):
    path = write(tmp_path, "x = 1;\nc = 2;\nif c > 1\n    x = 5;\n    y = 0;\nelse\n    y = x;\nend\ndisp(y)\n")
    cut = plan(path, 3, 8, "f", keep=())
    assert (cut.inputs, cut.outputs, cut.reasons) == (["c", "x"], ["y"], [])
    path = write(tmp_path, "c = 2;\nif c > 1\n    y = 0;\nelseif c > 0\n    y = 1;\nend\ndisp(y)\n")
    assert plan(path, 2, 6, "f").reasons == ["y is set only on some paths and does not exist before the lines"]


def test_value_that_may_not_exist_before_is_refused(tmp_path):
    path = write(tmp_path, "c = 2;\nif c > 1\n    x = 5;\nend\ny = c;\nif c > 1\n    y = x;\nend\n")
    assert plan(path, 5, 8, "f").reasons == ["x is needed by the lines but set only on some paths before them"]
    path = write(tmp_path, "y = x + 1;\nx = 2;\n")
    assert "x is read before any line of the script sets it" in plan(path, 1, 1, "f").reasons[0]


def test_script_run_by_the_lines_is_followed(tmp_path):
    (tmp_path / "part.m").write_text("q = p * 2;\nif q > 1\n    w = 1;\nend\n")
    path = write(tmp_path, "p = 1;\nw = 0;\npart\nr = q + w;\n")
    cut = plan(path, 3, 3, "f")
    assert (cut.inputs, cut.outputs, cut.reasons) == (["p", "w"], ["q", "w"], [])
    (tmp_path / "part.m").write_text("gamma = p * 2;\n")
    assert "the script part sets gamma, which is also a function's name" in plan(path, 3, 3, "f").reasons[0]


def test_variables_of_the_function_that_runs_the_script(tmp_path):
    other = tmp_path / "lib"
    other.mkdir()
    (other / "helper_far_away.m").write_text("function y = helper_far_away(x)\ny = x;\nend\n")
    path = write(tmp_path, "y = helper_far_away(x) + 1;\n")
    assert len(plan(path, 1, 1, "f").reasons) == 2
    cut = plan(path, 1, 1, "f", project=(other,), given=("x",))
    assert (cut.inputs, cut.outputs, cut.reasons) == (["x"], ["y"], [])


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
