"""Static scan for hidden inputs and effects in MATLAB code."""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

BLOCKS = {"if", "for", "while", "switch", "try", "parfor", "spmd"}
KEYWORDS = BLOCKS | {"end", "else", "elseif", "case", "otherwise", "catch", "break", "continue", "return",
                     "function", "global", "persistent", "classdef"}
DYNAMIC = {"eval", "evalc", "evalin", "feval", "str2func", "inline", "run"}
FILE_READ = {"load", "fopen", "fread", "fscanf", "fgetl", "fgets", "textread", "textscan", "importdata", "audioread",
             "wavread", "auread", "imread", "xlsread", "csvread", "dlmread", "dir", "ls", "exist", "what", "which",
             "aiffread", "fileread", "audioinfo", "matfile", "getenv", "pwd", "ReadBinaryData"}
FILE_WRITE = {"save", "fwrite", "wavwrite", "audiowrite", "auwrite", "imwrite", "dlmwrite", "csvwrite", "xlswrite",
              "delete", "mkdir", "rmdir", "copyfile", "movefile", "print", "saveas", "diary", "cd", "aiffwrite",
              "fclose", "savefig", "WriteBinaryData"}
GUI = set("""figure axes axis plot plot3 semilogx semilogy loglog subplot hold grid xlabel ylabel zlabel title legend text
 line patch surf surfc mesh meshc contour contourf imagesc image pcolor colormap colorbar caxis view shading bar barh
 stem stairs area errorbar polar gca gcf gcbo gcbf gco clf cla close closereq drawnow set get findobj findall allchild
 ishandle ishghandle guidata guihandles uicontrol uimenu uipanel uibuttongroup uicontextmenu waitbar refresh newplot
 rotate zoom pan ginput isgraphics uistack movegui linkaxes xlim ylim zlim openfig hgload hgsave setappdata getappdata
 isappdata rmappdata sound soundsc audioplayer beep""".split())
RANDOM = {"rand", "randn", "randi", "randperm", "rng", "RandStream"}
CLOCK = {"tic", "toc", "clock", "now", "cputime", "date", "datestr", "etime", "pause", "timer"}
USER = {"input", "keyboard", "uigetfile", "uiputfile", "uigetdir", "ginput", "waitforbuttonpress", "uiwait", "inputdlg",
        "questdlg", "msgbox", "errordlg", "warndlg", "helpdlg", "listdlg", "menu", "waitfor"}
CONSOLE = {"disp", "display", "help", "more", "who", "whos", "warning", "type", "lookfor", "beep", "clc", "home", "format"}
CALLER = {"nargin", "nargout", "mfilename", "narginchk", "nargoutchk"}
CALLER_WORKSPACE = {"evalin", "assignin", "inputname", "dbstack"}
CONSTANTS = {"varargin", "varargout", "ans", "pi", "eps", "Inf", "inf", "NaN", "nan", "i", "j", "true", "false", "mlb"}
STATEFUL = {"addpath", "rmpath", "path", "clear", "clearvars", "warning", "setenv", "colordef", "feature"}

NAMES = {l.strip() for l in (Path(__file__).parent / "data/known_names.txt").read_text().split()} \
    if (Path(__file__).parent / "data/known_names.txt").exists() else set()

TOKEN = re.compile(r"""
  (?P<cont>\.\.\.[^\n]*\n)|(?P<num>(?:\d+\.?\d*|\.\d+)(?:[eEdD][+-]?\d+)?[ij]?(?![A-Za-z_]))
 |(?P<id>[A-Za-z_]\w*)|(?P<nl>\n)|(?P<ws>[ \t\f\v]+)
 |(?P<op>\.\^'|\.'|\.\*|\./|\.\\|\.\^|==|~=|!=|<=|>=|&&|\|\||\+\+|--|[-+*/\\^=<>&|~!@.,;:()\[\]{}?$`])""", re.X)


@dataclass
class Tok:
    kind: str
    text: str
    line: int
    space: bool = False


def lex(src: str) -> list[Tok]:
    src = re.sub(r"\r\n?", "\n", src)
    out: list[Tok] = []
    pos = 0
    line = 1
    depth: list[str] = []
    space = True
    start = True
    while pos < len(src):
        c = src[pos]
        if start and re.match(r"[ \t]*%\{[ \t]*\n", src[pos:pos + 200]):
            level = 0
            while pos < len(src):
                eol = src.find("\n", pos)
                eol = len(src) if eol < 0 else eol
                text = src[pos:eol].strip()
                level += text == "%{"
                level -= text == "%}"
                pos = eol + 1
                line += 1
                if level == 0:
                    break
            continue
        if c == "%":
            eol = src.find("\n", pos)
            pos = len(src) if eol < 0 else eol
            continue
        prev = out[-1] if out else None
        in_matrix = bool(depth) and depth[-1] in "[{"
        operand = prev is not None and (prev.kind in ("num", "str") or (prev.kind == "id" and prev.text not in KEYWORDS)
                                        or prev.text in (")", "]", "}", "'", ".'") or
                                        (prev.kind == "id" and prev.text == "end" and depth))
        if c == '"' or (c == "'" and (not operand or (space and in_matrix))):
            end = pos + 1
            while end < len(src) and src[end] != "\n":
                if src[end] == c:
                    if src[end + 1:end + 2] == c:
                        end += 2
                        continue
                    break
                end += 1
            out.append(Tok("str", src[pos + 1:end], line, space))
            pos = end + 1
            space = start = False
            continue
        if c == "'":
            out.append(Tok("op", "'", line, space))
            pos += 1
            space = start = False
            continue
        m = TOKEN.match(src, pos)
        if not m:
            pos += 1
            continue
        kind, text = m.lastgroup, m.group()
        pos = m.end()
        if kind == "cont":
            line += 1
            space = True
            continue
        if kind == "ws":
            space = True
            continue
        if kind == "nl":
            if not depth:
                out.append(Tok("eos", "\n", line, space))
            elif depth[-1] in "[{":
                out.append(Tok("op", ";", line, space))
            line += 1
            space = start = True
            continue
        if text in "([{" and kind == "op":
            depth.append(text)
        elif text in ")]}" and kind == "op" and depth:
            depth.pop()
        if kind == "op" and text in ";," and not depth:
            out.append(Tok("eos", text, line, space))
            space = True
            start = False
            continue
        out.append(Tok(kind, text, line, space))
        space = start = False
    out.append(Tok("eos", "\n", line, False))
    return out


@dataclass
class Function:
    file: str
    name: str
    line: int
    inputs: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    statements: list[tuple[list[Tok], str]] = field(default_factory=list)
    parent: str | None = None
    calls: set[str] = field(default_factory=set)
    hidden: list[dict] = field(default_factory=list)


def statements(tokens):
    cur: list[Tok] = []
    for t in tokens:
        if t.kind == "eos":
            if cur:
                yield cur, t.text
            cur = []
        else:
            cur.append(t)


def split_functions(path: Path, shown: str) -> list[Function]:
    stmts = list(statements(lex(path.read_text("latin1"))))
    script = Function(shown, path.stem, 1)
    functions: list[Function] = []
    stack: list = []
    for toks, term in stmts:
        head = toks[0].text if toks[0].kind == "id" else ""
        if head == "function":
            open_functions = [s for s in stack if isinstance(s, Function)]
            f = header(toks, shown)
            if open_functions and has_function_ends(stmts):
                f.parent = open_functions[-1].name
            else:
                stack = []
            functions.append(f)
            stack.append(f)
            continue
        if head in BLOCKS:
            stack.append(head)
        elif head == "end" and len(toks) == 1:
            closed = stack.pop() if stack else None
            if isinstance(closed, Function):
                continue
        owner = next((s for s in reversed(stack) if isinstance(s, Function)), None)
        if owner is None:
            owner = functions[-1] if functions and not has_function_ends(stmts) else script
        owner.statements.append((toks, term))
    return ([script] if script.statements and not functions else []) + functions


def has_function_ends(stmts, cache={}):
    key = id(stmts)
    if key not in cache:
        opens = sum(t[0][0].text in BLOCKS and t[0][0].kind == "id" for t in stmts)
        ends = sum(t[0][0].kind == "id" and t[0][0].text == "end" and len(t[0]) == 1 for t in stmts)
        cache[key] = ends > opens
    return cache[key]


def header(toks, shown):
    ids = [t.text for t in toks]
    outs: list[str] = []
    rest = ids[1:]
    if "=" in rest:
        cut = rest.index("=")
        outs = [x for x in rest[:cut] if re.fullmatch(r"[A-Za-z_]\w*", x)]
        rest = rest[cut + 1:]
    name = "".join(rest[:rest.index("(")]) if "(" in rest else "".join(rest)
    ins = [x for x in rest[rest.index("(") + 1:] if re.fullmatch(r"[A-Za-z_]\w*", x)] if "(" in rest else []
    return Function(shown, name, toks[0].line, ins, outs)


def assigned_split(toks):
    depth = 0
    for k, t in enumerate(toks):
        if t.kind == "op":
            depth += t.text in ("(", "[", "{")
            depth -= t.text in (")", "]", "}")
            if t.text == "=" and depth == 0:
                return toks[:k], toks[k + 1:]
    return None, toks


def analyse(f: Function, local: set[str], project: set[str]):
    found: dict[tuple[str, str | None], dict] = {}

    def add(kind, name, line, note=""):
        e = found.setdefault((kind, name), {"kind": kind, "name": name, "lines": [], "note": note})
        if line not in e["lines"]:
            e["lines"].append(line)

    globals_, persistent = {}, {}
    written, read, first_use = defaultdict(list), defaultdict(list), {}
    known_vars = set(f.inputs)
    for toks, term in f.statements:
        line = toks[0].line
        head = toks[0].text if toks[0].kind == "id" else ""
        if head in ("global", "persistent"):
            for t in toks[1:]:
                if t.kind == "id":
                    (globals_ if head == "global" else persistent)[t.text] = t.line
            continue
        if head in KEYWORDS and head not in ("for", "parfor"):
            body = toks[1:]
            if head == "catch" and len(body) == 1:
                known_vars.add(body[0].text)
                continue
            lhs, rhs = None, body
        elif head in ("for", "parfor"):
            body = [t for t in toks[1:]]
            if body and body[0].text == "(":
                body = body[1:]
            lhs, rhs = assigned_split(body)
        else:
            lhs, rhs = assigned_split(toks)
        command = (lhs is None and len(toks) > 1 and toks[0].kind == "id" and head not in KEYWORDS and toks[1].space
                   and toks[1].text not in ("(", "=") and toks[1].kind in ("id", "num")
                   and head not in known_vars and head not in written)
        if lhs is not None:
            depth = 0
            for k, t in enumerate(lhs):
                if t.kind == "op":
                    depth += t.text in ("(", "{")
                    depth -= t.text in (")", "}")
                elif t.kind == "id" and depth == 0 and not (k and lhs[k - 1].text == "."):
                    written[t.text].append(t.line)
                    if k + 1 < len(lhs) and lhs[k + 1].text in ("(", "{", "."):
                        read[t.text + "\0partial"].append(t.line)
        scan = (toks[:1] if command else [t for t in (toks if lhs is None else lhs + [Tok("op", "=", line)] + rhs)])
        anon: set[str] = set()
        for k, t in enumerate(scan):
            if t.text == "@" and k + 1 < len(scan) and scan[k + 1].text == "(":
                m = k + 2
                while m < len(scan) and scan[m].text != ")":
                    anon.add(scan[m].text)
                    m += 1
        lhs_len = 0 if lhs is None else len(lhs)
        depth = 0
        for k, t in enumerate(scan):
            if t.kind == "op":
                depth += t.text in ("(", "{")
                depth -= t.text in (")", "}")
            if t.kind != "id" or t.text in KEYWORDS or (k and scan[k - 1].text == "." and not scan[k].space):
                continue
            if t.text in anon or (k < lhs_len and depth == 0):
                continue
            read[t.text].append(t.line)
            first_use.setdefault(t.text, t.line)
        variables = known_vars | set(written) | set(globals_) | set(persistent)
        for k, t in enumerate(scan):
            n = t.text
            if t.kind == "str":
                if re.search(r"callback$|fcn$", n, re.I):
                    add("dynamic_code", None, t.line, "callback property")
                continue
            if t.kind != "id" or n in variables or n in KEYWORDS or n in anon or (k and scan[k - 1].text == "."):
                continue
            nxt = scan[k + 1:k + 3]
            f.calls.add(n)
            if n in DYNAMIC:
                add("dynamic_code", None, t.line, n)
            variable_test = n == "exist" and any(a.kind == "str" and a.text == "var" for a in scan[k + 1:k + 6])
            if n in FILE_READ and not variable_test:
                add("file_read", None, t.line, n)
            if n in FILE_WRITE:
                add("file_write", None, t.line, n)
            if n == "load" and lhs is None:
                add("load_creates_vars", None, t.line)
            if n in GUI:
                add("gui_state", None, t.line, n)
            if n in RANDOM:
                add("random", None, t.line, n)
            if n in CLOCK:
                add("clock", None, t.line, n)
            if n in USER:
                add("user_input", None, t.line, n)
            if n in CONSOLE or (n == "fprintf" and (len(nxt) < 2 or nxt[1].kind == "str" or nxt[1].text == "1")):
                add("console_output", None, t.line, n)
            if n in CALLER:
                add("caller_dependent", None, t.line, n)
            if n in CALLER_WORKSPACE:
                base = n in ("evalin", "assignin") and len(nxt) == 2 and nxt[1].kind == "str" and nxt[1].text == "base"
                add("base_workspace" if base else "caller_workspace", None, t.line, n)
            if n in STATEFUL:
                add("session_state", None, t.line, n)
        silent = {"global", "persistent"} | KEYWORDS
        if term != ";" and head not in silent and (lhs is not None or not command):
            only_call = lhs is None and toks[0].kind == "id" and toks[0].text not in variables
            if not only_call:
                add("console_output", None, line, "no semicolon")
    variables = known_vars | set(written) | set(globals_) | set(persistent)
    for g, line in globals_.items():
        if read.get(g) or read.get(g + "\0partial"):
            add("global_read", g, line)
        if written.get(g):
            add("global_write", g, line)
        if not (read.get(g) or written.get(g) or read.get(g + "\0partial")):
            add("global_unused", g, line)
    for p, line in persistent.items():
        add("persistent", p, line)
    for n, lines in read.items():
        if "\0" in n:
            continue
        if n not in variables:
            if n not in local and n not in project and n not in NAMES and n not in CONSTANTS:
                add("undeclared_name", n, lines[0])
    for o in f.outputs:
        if o not in written and o not in f.inputs and o not in ("varargout",):
            add("output_never_set", o, f.line)
    f.hidden = sorted(found.values(), key=lambda e: (e["kind"], e["name"] or ""))


def source_encoding(data: bytes) -> str:
    """Name how a source file with characters outside ASCII is stored. Releases and systems read such files differently."""
    if data.isascii():
        return ""
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        return "not UTF-8"
    return "UTF-8"


def scan(paths: list[Path], root: Path) -> list[Function]:
    project = {p.stem for p in root.glob("*.m")}
    out = []
    for p in paths:
        fs = split_functions(p, p.name)
        local = {f.name for f in fs}
        encoding = source_encoding(p.read_bytes())
        for f in fs:
            analyse(f, local, project)
            if encoding:
                f.hidden.append({"kind": "source_encoding", "name": None, "lines": [], "note": encoding})
        for f in fs:
            for g in fs:
                if f.parent and g.name in (f.name, f.parent):
                    g.hidden.append({"kind": "nested", "name": f.name, "lines": [f.line], "note": ""})
        out += fs
    return out


SAFE = {"caller_dependent", "global_unused", "nested"}


def rank(f: Function) -> str:
    """Say what a function needs before it can move: nothing, a list of its hidden inputs, a person, or to be left unwrapped."""
    kinds = {h["kind"] for h in f.hidden}
    if f.parent:
        return "moves with its parent"
    if "caller_workspace" in kinds:
        return "call directly"
    kinds -= SAFE
    if not kinds:
        return "ready"
    if kinds <= {"global_read", "global_write", "random", "console_output", "persistent"}:
        return "needs contract"
    return "needs review"


def main(argv=None):
    args = argv or sys.argv[1:]
    root = Path(args[0])
    paths = sorted(root.glob("*.m")) if len(args) < 2 else [root / a for a in args[1:]]
    print(json.dumps([{"file": f.file, "function": f.name, "line": f.line, "inputs": f.inputs, "outputs": f.outputs,
                       "rank": rank(f), "hidden": f.hidden} for f in scan(paths, root)], indent=1))


if __name__ == "__main__":
    main()
