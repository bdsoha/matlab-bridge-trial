# matlab-bridge-trial

Temporary repository. It tests a small bridge that lets MATLAB run single functions in Python, in both, or in MATLAB.

- `tests/matlab`: test suites for values, numbers, monolith shapes, faults, large data and a real program. Start them with `run_suites`.
- `trial/plant`: a small made-up program with the shape of a legacy monolith.
- `trial/kit.py`: packs the bridge, the suites and a generated program into one zip for a machine without internet; `tests/matlab/kit.m` runs it there, with or without Python, and writes one text file (`trial/KIT.md`).
- `python -m mlbridge.extract`: cuts sections of a huge script into functions.
- `trial/sim`: a generator that writes a larger made-up program from a list of legacy patterns, each in MATLAB and in Python.
- `matlab/+mlb`, `python/mlbridge`: the bridge.
- `python/ports`: functions ported to Python: from legacy STRAIGHT and for the tests.
- `trial/original`: [legacy_STRAIGHT](https://github.com/HidekiKawahara/legacy_STRAIGHT) at commit 9646849, Apache-2.0 (`trial/original/LICENSE`), without `doc`, `morphing_src` and one GUI data file.
- `trial/wrapped`, `trial/wrapped_loop`, `trial/pieces`: copies of that code. Modified: `MulticueF0v14.m` calls some functions through `mlb.run`; `pieces` holds functions cut out of it.
