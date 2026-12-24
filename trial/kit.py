"""Build the offline test kit as one zip from this checkout."""
import argparse
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from mlbridge.scan import KEYWORDS, NAMES, analyse, split_functions  # noqa: E402

FOLDERS = ["matlab", "python", "tests/matlab", "contracts", "trial/plant", "trial/sim", "trial/original",
           "trial/wrapped", "trial/wrapped_loop", "trial/pieces"]
FILES = ["trial/check.py", "requirements.txt"]
PACKAGES = {"java", "javax", "containers", "mlb"}


def names():
    """List the MATLAB functions that the bridge and the test suites call."""
    tests = sorted((ROOT / "tests/matlab").glob("*.m"))
    own = {p.stem for p in tests}
    found = set()
    for path in [*sorted((ROOT / "matlab/+mlb").glob("*.m")), *tests]:
        functions = split_functions(path, path.name)
        local = {f.name for f in functions}
        for f in functions:
            analyse(f, local, set())
            found |= (f.calls & NAMES) - local - own
    return sorted(found - KEYWORDS - PACKAGES)


def made_code(folder, functions, sections):
    """Write the made-up program into folder/out/sim_code and cut its huge script both ways."""
    env = {**os.environ, "PYTHONPATH": str(ROOT / "python"), "PYTHONDONTWRITEBYTECODE": "1"}
    extract = [sys.executable, "-m", "mlbridge.extract", "out/sim_code/sim_script.m"]
    for command in (
            [sys.executable, str(ROOT / "trial/sim/generate.py"), "out/sim_code",
             "--functions", str(functions), "--sections", str(sections)],
            [*extract, "sim_script_cut", "--sections"],
            [*extract, "sim_script_slim", "--sections", "--keep", "result", "--to", "out/sim_code/sim_script_slim.m"]):
        subprocess.run(command, cwd=folder, env=env, check=True, stdout=subprocess.DEVNULL)


def files(folder):
    """List the files below a folder, without Python's caches."""
    return sorted(p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc")


def build(target, functions=300, sections=40):
    """Write the kit to the zip file target."""
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        made_code(tmp, functions, sections)
        for name in FOLDERS:
            for path in files(ROOT / name):
                z.write(path, f"kit/{path.relative_to(ROOT).as_posix()}")
        for name in FILES:
            z.write(ROOT / name, f"kit/{name}")
        for path in files(Path(tmp) / "out/sim_code"):
            z.write(path, f"kit/{path.relative_to(tmp).as_posix()}")
        z.writestr("kit/kit_names.txt", "".join(f"{n}\n" for n in names()))
        z.write(ROOT / "trial/KIT.md", "kit/KIT.md")


def main(argv=None):
    """Read the command line and build the kit."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--functions", type=int, default=300)
    p.add_argument("--sections", type=int, default=40)
    a = p.parse_args(argv)
    build(a.out, a.functions, a.sections)


if __name__ == "__main__":
    main()
