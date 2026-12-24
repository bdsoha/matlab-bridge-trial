import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "trial"))
import kit  # noqa: E402
import kit_check  # noqa: E402


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    target = tmp_path_factory.mktemp("kit") / "kit.zip"
    kit.build(target, functions=160, sections=16)
    with zipfile.ZipFile(target) as z:
        yield z


def test_zip_holds_the_kit(built):
    names = set(built.namelist())
    assert all(n.startswith("kit/") for n in names)
    assert not any("__pycache__" in n for n in names)
    for n in ("tests/matlab/kit.m", "tests/matlab/has_python.m", "matlab/+mlb/call.m", "python/mlbridge/serve.py",
              "contracts/tolerances.json", "trial/plant/plant_step.m", "trial/sim/generate.py",
              "trial/original/src/vaiueo2d.wav", "trial/wrapped/MulticueF0v14.m", "trial/wrapped_loop/MulticueF0v14.m",
              "trial/pieces/zrefineF06m.m", "trial/check.py", "requirements.txt", "out/sim_code/sim_script.m",
              "out/sim_code/sim_script_cut.m", "out/sim_code/sim_script_slim.m", "out/sim_code/sim_ports.py",
              "kit_names.txt", "KIT.md"):
        assert f"kit/{n}" in names
    assert any(n.startswith("kit/out/sim_code/sim_script_cut_s") for n in names)
    assert any(n.startswith("kit/out/sim_code/sim_script_slim_s") for n in names)


def test_names_are_functions_the_files_call(built):
    names = built.read("kit/kit_names.txt").decode().splitlines()
    assert names == sorted(set(names))
    assert {"fopen", "regexp", "pcode"} <= set(names)
    assert not {"if", "end", "java", "check"} & set(names)


def result(missing="none", suite_line="1\tit works\t", left_out=None):
    lines = []
    for title in kit_check.SECTIONS:
        if title == left_out:
            continue
        lines.append(f"[{title}]")
        if title == "missing functions":
            lines.append(missing)
        elif title == "files that do not load":
            lines.append("none")
        elif title.startswith("suite "):
            lines += [suite_line, "--- 1 checks, 0 failed, 1 s"]
        lines.append("")
    return "\n".join(lines)


def test_check_accepts_a_good_result():
    assert kit_check.problems(result()) == []
    assert kit_check.problems(result(), no_python=True) == []
    assert kit_check.problems(result(missing="wavread"), no_python=True) == []


@pytest.mark.parametrize("text", [result(suite_line="0\tit works\tno"), result(left_out="suite faults"),
                                  result(left_out="end"), result(missing="regexp")])
def test_check_rejects_a_bad_result(text):
    assert kit_check.problems(text)


def test_check_counts_what_ran_without_python():
    skipped = result(suite_line="1\tskipped: needs Python\t")
    assert kit_check.problems(skipped, no_python=True) == ["only 0 suites ran real checks"]
    assert kit_check.problems(skipped)


def test_check_stops_the_job(tmp_path):
    good, bad = tmp_path / "good.txt", tmp_path / "bad.txt"
    good.write_text(result(), encoding="utf-8")
    bad.write_text(result(missing="regexp"), encoding="utf-8")
    for path, code in ((good, False), (bad, True)):
        with pytest.raises(SystemExit) as e:
            kit_check.main([str(path)])
        assert e.value.code == code
