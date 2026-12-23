# matlab-bridge-trial

Temporary repository. It tests a small bridge that lets MATLAB run single functions in Python, in both, or in MATLAB.

- `matlab/+mlb`, `python/mlbridge`: the bridge.
- `python/ports`: five functions ported to Python from legacy STRAIGHT.
- `trial/original`: [legacy_STRAIGHT](https://github.com/HidekiKawahara/legacy_STRAIGHT) at commit 9646849, Apache-2.0 (`trial/original/LICENSE`), without `doc`, `morphing_src` and one GUI data file.
- `trial/wrapped`, `trial/wrapped_loop`, `trial/pieces`: copies of that code. Modified: `MulticueF0v14.m` calls some functions through `mlb.run`; `pieces` holds functions cut out of it.
