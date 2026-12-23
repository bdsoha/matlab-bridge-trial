"""Write the suites' results as one table for GitHub's run page."""
import os
import sys
from pathlib import Path

lines = [f"## {sys.argv[1]}", "", "| Suite | Checks | Failed |", "|---|---|---|"]
bad = []
files = sorted(Path("out").glob("results_*.txt"))
for f in files:
    rows = [r.split("\t") for r in f.read_text(encoding="utf-8").splitlines()]
    failed = [r for r in rows if r[0] == "0"]
    name = f.stem.removeprefix("results_")
    lines.append(f"| {name} | {len(rows)} | {len(failed)} |")
    bad += [f"- **{name}: {r[1]}** {r[2]}" for r in failed]
text = "\n".join(lines + [""] + bad) + "\n"
sys.stdout.reconfigure(encoding="utf-8")
print(text)
if "GITHUB_STEP_SUMMARY" in os.environ:
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
        f.write(text)
sys.exit(not files)
