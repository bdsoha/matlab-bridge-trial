"""Cut sections out of a huge MATLAB script into functions, with the variables each needs as inputs and outputs.

    python -m mlbridge.extract SCRIPT NAME --lines 120-180     one section, to NAME.m
    python -m mlbridge.extract SCRIPT NAME --sections          every %% section that can be cut, to NAME_s1.m, ...
    add --project DIR for each folder whose functions the script calls
    add --given a,b when a function runs the script: the variables that exist before its first line
    add --keep a,b to name the only variables read after the script ends; the others stop being handed back

The script is never changed: the cut version is written beside it as <script>_cut.m, or to --to.
A section is left as it is when the cut could change what it does; the report says why.
Without --keep the cut script leaves behind every variable the script did.
"""
from __future__ import annotations

import argparse
import re
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path

from .scan import BLOCKS, CONSTANTS, KEYWORDS, NAMES, assigned_split, lex, statements


SEES_WORKSPACE = {"who", "whos", "keyboard"}
CLEAR_WORDS = {"all", "variables", "global", "functions", "classes", "java", "mex", "import"}
BRANCHES = {"else", "elseif", "case", "otherwise", "catch"}
REFUSED = {
    "eval": "runs text as code", "evalc": "runs text as code", "evalin": "reaches into another workspace",
    "assignin": "reaches into another workspace", "run": "runs a script in this workspace",
    "clearvars": "removes variables", "global": "declares a shared variable",
    "persistent": "declares a kept variable", "return": "ends the whole script", "keyboard": "stops for the user",
    "who": "lists the workspace", "whos": "lists the workspace", "inputname": "depends on where it runs",
    "dbstack": "depends on where it runs", "mfilename": "depends on where it runs", "nargin": "depends on where it runs",
    "nargout": "depends on where it runs",
}


@dataclass
class Use:
    """What one statement reads and does to variables. A line that runs another script holds that script's statements."""

    first: int
    last: int
    head: str
    reads: list[str] = field(default_factory=list)
    full: list[str] = field(default_factory=list)
    partial: list[str] = field(default_factory=list)
    maybe: list[str] = field(default_factory=list)
    clears: list[str] = field(default_factory=list)
    unsure: list[str] = field(default_factory=list)
    mentions: set[str] = field(default_factory=set)
    calls: list[tuple[str, int]] = field(default_factory=list)
    command: bool = False
    arguments: int = 0
    words: list[str] = field(default_factory=list)
    script: str = ""
    inner: list[Use] | None = None

    @property
    def writes(self) -> list[str]:
        return [*self.full, *self.partial, *self.maybe]


@dataclass
class State:
    """Whether a variable exists after some statements (yes, no, maybe, unsure) and whether they alone decide its value."""

    exists: str
    fresh: bool = False


def use(toks) -> Use:
    head = toks[0].text if toks[0].kind == "id" else ""
    u = Use(toks[0].line, max(t.line for t in toks), head)
    if head in ("global", "persistent"):
        u.full = [t.text for t in toks[1:] if t.kind == "id"]
        u.calls = [(head, toks[0].line)]
        return u
    if head == "clear" and len(toks) > 1 and toks[1].text not in ("(", "="):
        u.command, u.calls, u.arguments = True, [(head, toks[0].line)], len(toks) - 1
        for t in toks[1:]:
            if t.space or not u.words:
                u.words.append(t.text)
            else:
                u.words[-1] += t.text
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


@dataclass
class Cut:
    first: int
    last: int
    name: str
    inputs: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    shared: list[str] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)
    cleared: list[str] = field(default_factory=list)
    unread: list[str] = field(default_factory=list)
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
        if self.unread:
            note += f"; handed back although no later line reads them: {' '.join(self.unread)}"
        return f"{where}: cut to {self.call.rstrip(';')}{note}"


def exposed(uses: list[Use], names: set[str]) -> list[str]:
    """Names read, or named in text, before statements that always run have set or cleared them."""
    out: list[str] = []
    scopes: list[set[str]] = [set()]
    branches: list[list[set[str]]] = []
    whole: list[bool] = []
    stopped = False
    for u in uses:
        if u.head == "end":
            if branches:
                done = [*branches.pop(), scopes.pop()]
                if whole.pop() and not stopped:
                    scopes[-1] |= set.intersection(*done)
            continue
        if u.head in BRANCHES and branches:
            branches[-1].append(scopes[-1])
            scopes[-1] = set()
            whole[-1] = whole[-1] or u.head in ("else", "otherwise")
        known = set().union(*scopes)
        for n in [*u.reads, *sorted(u.mentions)]:
            if n in names and n not in known and n not in out:
                out.append(n)
        if not stopped:
            scopes[-1] |= {*u.full, *u.clears}
        if u.head in BLOCKS:
            scopes.append(set())
            branches.append([])
            whole.append(False)
        stopped = stopped or u.head == "return"
    return out


def step(s: State | None, op: str, sure: bool) -> State:
    exists, fresh = (s.exists, s.fresh) if s else ("same", False)
    if op == "unsure" or op == "clear" and not sure:
        return State("no" if exists == "no" and op == "clear" else "unsure")
    if op == "clear":
        return State("no")
    if op == "maybe" or not sure:
        if exists == "yes":
            return State("yes", fresh)
        return State("unsure" if exists in ("no", "unsure") else "maybe")
    if op == "full":
        return State("yes", True)
    return State("yes", fresh and exists == "yes" or exists == "no")


def effect(uses: list[Use]) -> dict[str, State]:
    """What the statements leave of each variable they touch. A variable set in every branch of a block is set."""
    states: dict[str, State] = {}
    branches: list[list[set[str]]] = []
    whole: list[bool] = []
    stopped = False
    for u in uses:
        if u.head == "end":
            if branches:
                done, complete = branches.pop(), whole.pop()
                always = set.intersection(*done) if complete else set()
                if branches:
                    branches[-1][-1] |= always
                elif not stopped:
                    for n in sorted(always):
                        states[n] = step(states.get(n), "full", True)
            continue
        if u.head in BRANCHES and branches:
            branches[-1].append(set())
            whole[-1] = whole[-1] or u.head in ("else", "otherwise")
        sure = not branches and not stopped
        for op, names in (("full", u.full), ("partial", u.partial), ("maybe", u.maybe), ("clear", u.clears), ("unsure", u.unsure)):
            for n in names:
                states[n] = step(states.get(n), op, sure)
        if branches:
            branches[-1][-1] = (branches[-1][-1] | set(u.full)) - {*u.clears, *u.unsure}
        if u.head in BLOCKS:
            branches.append([set()])
            whole.append(False)
        stopped = stopped or u.head == "return"
    return states


def flat(uses: list[Use]):
    for u in uses:
        if u.inner is None:
            yield u
        else:
            yield from flat(u.inner)


def settle(uses: list[Use], variables: set[str]) -> None:
    """Name the variables each clear removes, and sum up each script that a line runs."""
    for u in uses:
        if u.words and all(re.fullmatch(r"[\w*?]+", w) for w in u.words) and not set(u.words) & CLEAR_WORDS:
            plain = [w for w in u.words if w.isidentifier()]
            u.clears = [*plain, *(n for n in sorted(variables) if n not in plain and any(fnmatchcase(n, w) for w in u.words))]
        if u.inner is not None:
            settle(u.inner, variables)
            states = effect(u.inner)
            u.reads = exposed(u.inner, variables)
            u.mentions = set().union(*(i.mentions for i in u.inner))
            u.full = [n for n, s in states.items() if s.exists == "yes" and s.fresh]
            u.partial = [n for n, s in states.items() if s.exists == "yes" and not s.fresh]
            u.maybe = [n for n, s in states.items() if s.exists == "maybe"]
            u.clears = [n for n, s in states.items() if s.exists == "no"]
            u.unsure = [n for n, s in states.items() if s.exists == "unsure"]


def read(text: str, scripts: dict[str, str], seen: tuple[str, ...] = ()) -> list[Use]:
    """The statements of a script. A line that only runs another script holds that script's statements."""
    uses = []
    for toks, _ in statements(lex(text)):
        if toks[0].text == "function":
            break
        u = use(toks)
        if len(toks) == 1 and u.head in scripts and u.head not in seen:
            u.inner, u.script, u.head, u.calls = read(scripts[u.head], scripts, (*seen, u.head)), u.head, "", []
        uses.append(u)
    return uses


def problems(uses: list[Use], variables: set[str], scripts: dict, functions: set[str], where: str = "") -> tuple[list[str], list[str]]:
    """Why the statements cannot move into a function, and the blocks they leave open."""
    reasons: list[str] = []
    blocks: list[str] = []
    for u in uses:
        if u.head == "end":
            if not blocks:
                reasons.append(f"{where}line {u.first}: this end closes a block that starts before the lines")
                break
            blocks.pop()
        if u.inner is not None:
            reasons += problems(u.inner, variables, scripts, functions, f"{where}line {u.first}: in the script {u.script}: ")[0]
        for n, line in u.calls:
            if n in variables or n == "return" and where:
                continue
            if reason := refusal(n, u, blocks, scripts, functions):
                reasons.append(f"{where}line {line}: {n} {reason}")
        if u.head in BLOCKS:
            blocks.append(u.head)
    return reasons, blocks


def plan(path: Path, first: int, last: int, name: str, project: tuple[Path, ...] = (), given: tuple[str, ...] = (),
         keep: tuple[str, ...] | None = None) -> Cut:
    """
    Work out how lines first to last of a script become the function name, or why they cannot.

    Functions and scripts are looked for beside the script and anywhere under the project folders.
    The given names are variables that exist before the script starts, as when a function runs the script.
    The names to keep are the only variables read after the script ends; None means any variable may be.
    """
    files = {p.stem: p for folder in project for p in folder.rglob("*.m")} | {p.stem: p for p in path.parent.glob("*.m")}
    functions = set(files)
    scripts = {}
    for stem, p in files.items():
        text = p.read_text("latin1")
        if p != path and not re.match(r"(\s*%[^\n]*\n|\s)*(function|classdef)\b", text):
            scripts[stem] = text
    uses = read(path.read_text("latin1"), scripts)
    variables = {n for u in flat(uses) for n in u.writes} | set(given)
    settle(uses, variables)
    before = [u for u in uses if u.last < first]
    inside = [u for u in uses if first <= u.first and u.last <= last]
    after = [u for u in uses if u.first > last]
    cut = Cut(first, last, name)
    if len(before) + len(inside) + len(after) != len(uses):
        cut.reasons.append("a statement crosses the first or last line")
    if not inside:
        cut.reasons.append("no statement in these lines")
        return cut
    cut.reasons, blocks = problems(inside, variables, scripts, functions)
    if blocks:
        cut.reasons.append(f"a block ({blocks[0]}) starts inside the lines and does not end there")
    shared = {n for u in before if u.head == "global" for n in u.full}
    was = effect(before)
    earlier = ({n for n, s in was.items() if s.exists != "no"} | {n for n in given if n not in was or was[n].exists != "no"}) - shared
    seen = set(given) | shared | {n for u in before for n in u.writes}
    for u in inside:
        for n in u.reads:
            if n in variables and n not in seen and n not in u.partial and n not in NAMES and n not in functions:
                cut.reasons.append(f"line {u.first}: {n} is read before any line of the script sets it; "
                                   "if it exists before the script starts, name it with --given")
                seen.add(n)
        seen |= set(u.writes)
    now = {n: s for n, s in effect(inside).items() if n not in shared}
    watched = any(n not in variables and (n in SEES_WORKSPACE or n == "save" and u.arguments < 2) for u in flat(after) for n, _ in u.calls)
    read_later = exposed(after, set(now))
    end = Use(0, 0, "", reads=sorted(variables if keep is None else keep))
    needed = set(now) if watched else set(exposed([*after, end], set(now)))
    written = [n for n, s in now.items() if s.exists in ("yes", "maybe")]
    cut.outputs = [n for n in written if n in needed]
    cut.unread = [n for n in cut.outputs if n not in read_later and not watched and keep is None]
    cut.cleared = [n for n, s in now.items() if s.exists == "no" and n in earlier]
    cut.dropped = [n for n in written if n not in cut.outputs]
    for n, s in now.items():
        if s.exists == "maybe" and n in cut.outputs and n not in earlier:
            cut.reasons.append(f"{n} is set only on some paths and does not exist before the lines")
        if s.exists == "unsure" and n in needed:
            cut.reasons.append(f"{n} is cleared only on some paths: it may or may not exist after the lines")
    cut.inputs = [n for n in exposed(inside, variables) if n in earlier]
    cut.inputs += [n for n in cut.outputs if n in earlier and not now[n].fresh and n not in cut.inputs]
    for n in cut.inputs:
        if n in was and (was[n].exists == "unsure" or was[n].exists == "maybe" and n not in given):
            cut.reasons.append(f"{n} is needed by the lines but set only on some paths before them")
    direct = {*cut.inputs, *(n for u in inside if u.inner is None for n in u.writes)}
    for u in inside:
        for n in u.writes if u.inner is not None else []:
            if (n in NAMES or n in functions) and n not in direct:
                cut.reasons.append(f"line {u.first}: the script {u.script} sets {n}, which is also a function's name: "
                                   "inside a function MATLAB may take it for the function")
    cut.shared = [n for n in dict.fromkeys(n for u in inside for n in [*u.reads, *u.writes]) if n in shared]
    return cut


def refusal(n: str, u: Use, blocks: list[str], scripts: dict, functions: set[str]) -> str:
    """Why a statement that uses the name n cannot move into a function, or nothing."""
    if n in REFUSED:
        return REFUSED[n]
    if n == "clear" and not u.clears:
        return "removes variables that cannot be named from the text"
    if n in ("break", "continue") and not {"for", "while", "parfor"} & set(blocks):
        return "belongs to a loop that starts before the lines"
    if n == "load" and (u.command or not u.full and not u.partial):
        return "creates variables by name"
    if n == "save" and u.arguments < 2:
        return "saves the whole workspace"
    if n == "exist" and (u.arguments < 2 or "var" in u.mentions):
        return "asks whether a variable exists"
    if n in scripts:
        return "runs a script in a way that cannot be followed"
    if n in NAMES or n in CONSTANTS or n in KEYWORDS or n in functions:
        return ""
    return "is unknown: a variable from elsewhere, or a function that is not on the list"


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


def extract(path: Path, name: str, ranges: list[tuple[int, int]], to: Path | None = None, project: tuple[Path, ...] = (),
            given: tuple[str, ...] = (), keep: tuple[str, ...] | None = None) -> list[Cut]:
    """Write one function file per range that can be cut, and the script that calls them."""
    numbered = len(ranges) > 1
    cuts = [plan(path, a, b, f"{name}_s{k + 1}" if numbered else name, project, given, keep) for k, (a, b) in enumerate(ranges)]
    lines = path.read_text("latin1").splitlines()
    for cut in sorted(cuts, key=lambda c: -c.first):
        if not cut.reasons:
            (path.parent / f"{cut.name}.m").write_text(function_text(path, cut), "latin1")
            lines[cut.first - 1:cut.last] = [cut.call, *(["clear " + " ".join(cut.cleared)] if cut.cleared else [])]
    (to or path.with_name(path.stem + "_cut.m")).write_text("\n".join(lines) + "\n", "latin1")
    return cuts


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("script", type=Path)
    p.add_argument("name")
    p.add_argument("--lines")
    p.add_argument("--sections", action="store_true")
    p.add_argument("--to", type=Path)
    p.add_argument("--project", type=Path, action="append", default=[], help="a folder whose functions the script may call")
    p.add_argument("--given", default="", help="variables that exist before the script starts, separated by commas")
    p.add_argument("--keep", help="the only variables read after the script ends, separated by commas")
    a = p.parse_args(argv)
    if bool(a.lines) == a.sections:
        p.error("give --lines FIRST-LAST or --sections")
    ranges = sections(a.script) if a.sections else [tuple(int(n) for n in a.lines.split("-"))]
    given = tuple(filter(None, a.given.split(",")))
    keep = None if a.keep is None else tuple(filter(None, a.keep.split(",")))
    cuts = extract(a.script, a.name, ranges, a.to, tuple(a.project), given, keep)
    for cut in cuts:
        print(cut.text())
    print(f"{sum(not c.reasons for c in cuts)} of {len(cuts)} cut")


if __name__ == "__main__":
    main()
