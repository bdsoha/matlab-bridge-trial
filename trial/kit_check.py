"""Fail when a result file of the offline kit is not complete and clean."""
import argparse
import re
import sys
from pathlib import Path

SUITES = ["selftest", "names", "numbers", "copy", "sim", "values", "monolith", "faults", "straight", "large"]
SECTIONS = ["facts", "missing functions", "files that do not load", "python",
            *[f"suite {s}" for s in SUITES], "fingerprints", "end"]
OPTIONAL = {"audioread", "parpool", "tcpclient", "wavread"}


def sections(text):
    """Split the result into its sections."""
    out = {}
    current = None
    for line in text.splitlines():
        title = line[1:-1] if line.startswith("[") and line.endswith("]") else None
        if title in SECTIONS:
            current = out.setdefault(title, [])
        elif current is not None and line:
            current.append(line)
    return out


def problems(text, no_python=False):
    """List what is wrong with a result."""
    found = sections(text)
    bad = [f"missing section [{s}]" for s in SECTIONS if s not in found]
    for title, lines in found.items():
        bad += [f"[{title}] {line}" for line in lines if line.startswith("stage failed:")]
    bad += [f"missing function: {n}" for n in found.get("missing functions", []) if n != "none" and n not in OPTIONAL]
    bad += [f"does not load: {n}" for n in found.get("files that do not load", []) if n != "none"]
    ran = 0
    for suite in SUITES:
        lines = found.get(f"suite {suite}")
        if lines is None:
            continue
        checks = [line.split("\t") for line in lines if re.match(r"[01]\t", line)]
        bad += [f"[suite {suite}] failed: {' '.join(c[1:])}" for c in checks if c[0] == "0"]
        if not any(line.startswith("--- ") for line in lines):
            bad.append(f"[suite {suite}] did not finish")
        ran += any(not c[1].startswith("skipped") for c in checks)
        if not no_python:
            bad += [f"[suite {suite}] ran without Python: {c[1]}" for c in checks if c[1].startswith("skipped:")]
    if no_python and ran < 3:
        bad.append(f"only {ran} suites ran real checks")
    return bad


def main(argv=None):
    """Print what is wrong and exit with 1 if anything is."""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("result", type=Path)
    p.add_argument("--no-python", action="store_true")
    a = p.parse_args(argv)
    bad = problems(a.result.read_text(encoding="utf-8", errors="replace"), a.no_python)
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(bad) if bad else f"{a.result.name}: all is well")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
