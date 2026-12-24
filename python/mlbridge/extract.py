"""Cut sections out of a huge MATLAB script into functions, with the variables each needs as inputs and outputs.

    python -m mlbridge.extract SCRIPT NAME --lines 120-180     one section, to NAME.m
    python -m mlbridge.extract SCRIPT NAME --sections          every %% section that can be cut, to NAME_s1.m, ...

The script is never changed: the cut version is written beside it as <script>_cut.m, or to --to.
A section is left as it is when the cut could change what it does; the report says why.
"""
from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, field
from pathlib import Path

from .scan import BLOCKS, CONSTANTS, KEYWORDS, NAMES, assigned_split, lex, statements

SEES_WORKSPACE = {"who", "whos", "keyboard"}
REFUSED = {
    "eval": "runs text as code", "evalc": "runs text as code", "evalin": "reaches into another workspace",
    "assignin": "reaches into another workspace", "run": "runs a script in this workspace",
    "clear": "removes variables", "clearvars": "removes variables", "global": "declares a shared variable",
    "persistent": "declares a kept variable", "return": "ends the whole script", "keyboard": "stops for the user",
    "who": "lists the workspace", "whos": "lists the workspace", "inputname": "depends on where it runs",
    "dbstack": "depends on where it runs", "mfilename": "depends on where it runs", "nargin": "depends on where it runs",
    "nargout": "depends on where it runs",
}


@dataclass
class Use:
    first: int
    last: int
    head: str
    reads: list[str] = field(default_factory=list)
    full: list[str] = field(default_factory=list)
    partial: list[str] = field(default_factory=list)
    mentions: set[str] = field(default_factory=set)
    calls: list[tuple[str, int]] = field(default_factory=list)
    command: bool = False
    arguments: int = 0


def use(toks) -> Use:
    head = toks[0].text if toks[0].kind == "id" else ""
    u = Use(toks[0].line, max(t.line for t in toks), head)
    if head in ("global", "persistent"):
        u.full = [t.text for t in toks[1:] if t.kind == "id"]
        u.calls = [(head, toks[0].line)]
        return u
    if head in ("for", "parfor"):
        lhs, rhs = assigned_split(toks[2:] if toks[1].text == "(" else toks[1:])
    elif head in KEYWORDS:
        lhs, rhs = None, toks[1:]
    else:
        lhs, rhs = assigned_split(toks)
    u.command = (lhs is None and len(toks) > 1 and bool(head) and head not in KEYWORDS and toks[1].space
                 and toks[1].text not in ("(", "=") and toks[1].kind in ("id", "num"))
    if u.command:
        u.calls = [(head, toks[0].line)]
        u.mentions = {t.text for t in toks[1:]}
        u.arguments = len(toks) - 1
        return u
    depth = 0
    for k, t in enumerate(lhs or []):
        if t.kind == "op":
            depth += t.text in ("(", "{")
            depth -= t.text in (")", "}")
        elif t.kind == "id" and depth == 0 and not (k and lhs[k - 1].text == "."):
            index = k + 1 < len(lhs) and lhs[k + 1].text in ("(", "{", ".")
            (u.partial if index else u.full).append(t.text)
    seen = (lhs or []) + rhs
    anonymous = set()
    for k, t in enumerate(seen):
        if t.text == "@" and k + 1 < len(seen) and seen[k + 1].text == "(":
            m = k + 2
            while m < len(seen) and seen[m].text != ")":
                anonymous.add(seen[m].text)
                m += 1
    depth = 0
    for k, t in enumerate(seen):
        if t.kind == "op":
            depth += t.text in ("(", "{")
            depth -= t.text in (")", "}")
        if t.kind == "str":
            u.mentions |= set(re.findall(r"[A-Za-z_]\w*", t.text))
        if t.kind != "id" or t.text in KEYWORDS or t.text in anonymous or (k and seen[k - 1].text == "." and not t.space):
            continue
        written_here = k < len(lhs or []) and depth == 0
        if not written_here or t.text in u.partial:
            u.reads.append(t.text)
        if not written_here:
            u.calls.append((t.text, t.line))
            if k + 1 < len(seen) and seen[k + 1].text == "(":
                close, level = k + 2, 1
                while close < len(seen) and level:
                    level += (seen[close].text in "([{") - (seen[close].text in ")]}")
                    close += 1
                inside = seen[k + 2:close - 1]
                u.arguments = max(u.arguments, 1 + sum(a.text == "," for a in inside) if inside else 0)
    if head in KEYWORDS:
        u.calls.append((head, toks[0].line))
    return u


def exposed(uses: list[Use], names: set[str]) -> list[str]:
    """Names read, or named in text, before a statement that always runs has set them."""
    out: list[str] = []
    scopes: list[set[str]] = [set()]
    for u in uses:
        if u.head == "end":
            scopes = scopes[:-1] or [set()]
            continue
        known = set().union(*scopes)
        for n in [*u.reads, *sorted(u.mentions)]:
            if n in names and n not in known and n not in out:
                out.append(n)
        scopes[-1] |= set(u.full)
        if u.head in BLOCKS:
            scopes.append(set())
    return out


@dataclass
class Cut:
    first: int
    last: int
    name: str
    inputs: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    shared: list[str] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)
    reasons: list[str] = field(default_factory=list)

    @property
    def left(self) -> str:
        if len(self.outputs) < 2:
            return "".join(f"{n} = " for n in self.outputs)
        return f"[{', '.join(self.outputs)}] = "

    @property
    def call(self) -> str:
        return f"{self.left}mlb.run({', '.join(['@' + self.name, *self.inputs])});"

    def text(self) -> str:
        where = f"lines {self.first}-{self.last}"
        if self.reasons:
            return f"{where}: left as it is: " + "; ".join(self.reasons)
        note = f"; no longer left behind: {' '.join(self.dropped)}" if self.dropped else ""
        return f"{where}: cut to {self.call.rstrip(';')}{note}"


def plan(path: Path, first: int, last: int, name: str) -> Cut:
    """Work out how lines first to last of a script become the function name, or why they cannot."""
    source = path.read_text("latin1")
    uses = []
    for toks, _ in statements(lex(source)):
        if toks[0].text == "function":
            break
        uses.append(use(toks))
    before = [u for u in uses if u.last < first]
    inside = [u for u in uses if first <= u.first and u.last <= last]
    after = [u for u in uses if u.first > last]
    cut = Cut(first, last, name)
    if len(before) + len(inside) + len(after) != len(uses):
        cut.reasons.append("a statement crosses the first or last line")
    if not inside:
        cut.reasons.append("no statement in these lines")
        return cut
    scripts = {}
    for p in path.parent.glob("*.m"):
        text = p.read_text("latin1")
        if p != path and not re.match(r"(\s*%[^\n]*\n|\s)*function\b", text):
            scripts[p.stem] = text
    variables = {n for u in uses for n in [*u.full, *u.partial]}
    shared = {n for u in before if u.head == "global" for n in u.full}
    blocks: list[str] = []
    for u in inside:
        if u.head == "end":
            if not blocks:
                cut.reasons.append(f"line {u.first}: this end closes a block that starts before the lines")
                break
            blocks.pop()
        for n, line in u.calls:
            if n not in variables and (reason := refusal(n, u, blocks, scripts, path)):
                cut.reasons.append(f"line {line}: {n} {reason}")
        if u.head in BLOCKS:
            blocks.append(u.head)
    if blocks:
        cut.reasons.append(f"a block ({blocks[0]}) starts inside the lines and does not end there")
    if cut.reasons:
        return cut
    earlier = {n for u in before for n in [*u.full, *u.partial]} - shared
    written = [n for u in inside for n in [*u.full, *u.partial] if n not in shared]
    written = list(dict.fromkeys(written))
    later = list(after)
    for u in after:
        for n, _ in u.calls:
            if n in scripts and n not in variables:
                later.append(Use(u.first, u.last, "", mentions=set(re.findall(r"[A-Za-z_]\w*", scripts[n]))))
    keep_all = any(n not in variables and (n in SEES_WORKSPACE or n == "save" and u.arguments < 2) for u in after for n, _ in u.calls)
    needed = exposed(sorted(later, key=lambda u: u.first), set(written))
    cut.outputs = [n for n in written if n in needed or keep_all]
    cut.dropped = [n for n in written if n not in cut.outputs]
    always = {n for u, d in zip(inside, depths(inside), strict=True) if d == 0 for n in u.full}
    cut.inputs = [n for n in exposed(inside, variables) if n in earlier]
    cut.inputs += [n for n in cut.outputs if n in earlier and n not in always and n not in cut.inputs]
    cut.shared = [n for n in dict.fromkeys(n for u in inside for n in [*u.reads, *u.full, *u.partial]) if n in shared]
    return cut


def refusal(n: str, u: Use, blocks: list[str], scripts: dict, path: Path) -> str:
    """Why a statement that uses the name n cannot move into a function, or nothing."""
    if n in REFUSED:
        return REFUSED[n]
    if n in ("break", "continue") and not {"for", "while", "parfor"} & set(blocks):
        return "belongs to a loop that starts before the lines"
    if n == "load" and (u.command or not u.full and not u.partial):
        return "creates variables by name"
    if n == "save" and u.arguments < 2:
        return "saves the whole workspace"
    if n == "exist" and (u.arguments < 2 or "var" in u.mentions):
        return "asks whether a variable exists"
    if n in scripts:
        return "runs a script in this workspace"
    if n in NAMES or n in CONSTANTS or n in KEYWORDS or (path.parent / f"{n}.m").exists():
        return ""
    return "is unknown: a variable from elsewhere, or a function that is not on the list"


def depths(uses: list[Use]) -> list[int]:
    out, depth = [], 0
    for u in uses:
        depth -= u.head == "end"
        out.append(depth)
        depth += u.head in BLOCKS
    return out


def function_text(path: Path, cut: Cut) -> str:
    lines = path.read_text("latin1").splitlines()[cut.first - 1:cut.last]
    head = [f"function {cut.left}{cut.name}({', '.join(cut.inputs)})",
            f"%{cut.name.upper()} Lines {cut.first} to {cut.last} of {path.name}."]
    if cut.shared:
        head.append("global " + " ".join(cut.shared))
    return "\n".join([*head, *lines, "end"]) + "\n"


def sections(path: Path) -> list[tuple[int, int]]:
    """Line ranges of the code under each %% title."""
    lines = path.read_text("latin1").splitlines()
    titles = [k + 1 for k, line in enumerate(lines) if line.startswith("%%")]
    out = []
    for a, b in zip(titles, [*titles[1:], len(lines) + 1]):
        last = b - 1
        while last > a and not lines[last - 1].strip():
            last -= 1
        if last > a:
            out.append((a + 1, last))
    return out


def extract(path: Path, name: str, ranges: list[tuple[int, int]], to: Path | None = None) -> list[Cut]:
    """Write one function file per range that can be cut, and the script that calls them."""
    numbered = len(ranges) > 1
    cuts = [plan(path, a, b, f"{name}_s{k + 1}" if numbered else name) for k, (a, b) in enumerate(ranges)]
    lines = path.read_text("latin1").splitlines()
    for cut in sorted(cuts, key=lambda c: -c.first):
        if not cut.reasons:
            (path.parent / f"{cut.name}.m").write_text(function_text(path, cut), "latin1")
            lines[cut.first - 1:cut.last] = [cut.call]
    (to or path.with_name(path.stem + "_cut.m")).write_text("\n".join(lines) + "\n", "latin1")
    return cuts


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("script", type=Path)
    p.add_argument("name")
    p.add_argument("--lines")
    p.add_argument("--sections", action="store_true")
    p.add_argument("--to", type=Path)
    a = p.parse_args(argv)
    if bool(a.lines) == a.sections:
        p.error("give --lines FIRST-LAST or --sections")
    ranges = sections(a.script) if a.sections else [tuple(int(n) for n in a.lines.split("-"))]
    cuts = extract(a.script, a.name, ranges, a.to)
    for cut in cuts:
        print(cut.text())
    print(f"{sum(not c.reasons for c in cuts)} of {len(cuts)} cut")


if __name__ == "__main__":
    main()
