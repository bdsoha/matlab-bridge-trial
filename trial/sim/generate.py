"""Write a made-up legacy MATLAB program with a Python version of every function that can move.

    python trial/sim/generate.py OUT --functions 300 --sections 40

Each pattern below is one legacy habit, written once in MATLAB and once in Python.
"""
import argparse
import textwrap
from dataclasses import dataclass
from pathlib import Path

import numpy as np

PATTERNS = []


@dataclass
class Pattern:
    name: str
    matlab: str
    python: str = ""
    calls: tuple = ((("x",), 1),)
    outcome: str = "moves"
    exact: bool = True
    globals: tuple = ()
    flag: str = ""
    once: bool = False
    catches: bool = False
    needs_end: bool = False
    before: tuple = ()
    after: tuple = ()
    own_file: str = ""


def add(name, matlab, python="", **more):
    PATTERNS.append(Pattern(name, textwrap.dedent(matlab).strip(), textwrap.dedent(python).strip(), **more))


add("no_inputs", """
    function y = $F$()
    y = $K$ * 2;
    end""", """
    def $F$():
        return $K$ * 2.0""", calls=(((), 1),))

add("no_outputs", """
    function $F$(x)
    global SIM_LOG
    SIM_LOG(end + 1) = sum(x) + $K$;
    end""", """
    def $F$(x, g):
        g["SIM_LOG"] = np.hstack([g["SIM_LOG"].reshape(1, -1), [[x.sum() + $K$]]])""",
    calls=((("x",), 0),), globals=("SIM_LOG",), flag="global_write")

add("two_outputs", """
    function [lo, hi] = $F$(x)
    lo = min(x) - $K$;
    hi = max(x) + $K$;
    end""", """
    def $F$(x):
        return x.min() - $K$, x.max() + $K$""", calls=((("x",), 2), (("x",), 1)))

add("nargin_default", """
    function y = $F$(x, scale)
    if nargin < 2
        scale = $K$;
    end
    y = x * scale;
    end""", """
    def $F$(x, scale=$K$):
        return x * scale""", calls=((("x",), 1), (("x", "n"), 1)))

add("nargout_switch", """
    function [a, b] = $F$(x)
    a = sum(x);
    if nargout > 1
        b = cumsum(x);
    else
        a = a + $K$;
    end
    end""", """
    def $F$(x, nargout=1):
        if nargout > 1:
            return x.sum(), np.cumsum(x, axis=0)
        return x.sum() + $K$""", calls=((("x",), 1), (("x",), 2)))

add("varargin", """
    function y = $F$(varargin)
    y = 0;
    for i = 1:nargin
        y = y + sum(varargin{i}(:));
    end
    y = y + $K$;
    end""", """
    def $F$(*values):
        return sum(float(v.sum()) for v in values) + $K$""", calls=((("x",), 1), (("x", "n", "A"), 1)))

add("varargout", """
    function varargout = $F$(x)
    for i = 1:nargout
        varargout{i} = x(i) * $K$;
    end
    end""", """
    def $F$(x, nargout=1):
        return tuple(x[i, 0] * $K$ for i in range(nargout))""", calls=((("x",), 3),))

add("recursion", """
    function y = $F$(n)
    if n <= 1
        y = $K$;
    else
        y = n * $F$(n - 1);
    end
    end""", """
    def $F$(n):
        n = float(np.asarray(n).item())
        return float($K$) if n <= 1 else n * $F$(n - 1)""", calls=((("n",), 1),))

add("exist_default", """
    function y = $F$(x, opt)
    if ~exist('opt', 'var') || isempty(opt)
        opt = $K$;
    end
    y = x + opt;
    end""", """
    def $F$(x, opt=None):
        if opt is None or np.size(opt) == 0:
            opt = $K$
        return x + opt""", calls=((("x",), 1), (("x", "e"), 1), (("x", "n"), 1)))

add("global_read", """
    function y = $F$(x)
    global SIM_GAIN
    y = x * SIM_GAIN + $K$;
    end""", """
    def $F$(x, g):
        return x * g["SIM_GAIN"] + $K$""", globals=("SIM_GAIN",), flag="global_read")

add("global_write", """
    function y = $F$(x)
    global SIM_COUNT
    SIM_COUNT = SIM_COUNT + numel(x);
    y = SIM_COUNT + $K$;
    end""", """
    def $F$(x, g):
        g["SIM_COUNT"] = g["SIM_COUNT"] + x.size
        return g["SIM_COUNT"] + $K$""", globals=("SIM_COUNT",), flag="global_write")

add("global_struct_read", """
    function y = $F$(x)
    global SIM_CFG
    y = min(max(x, SIM_CFG.limits(1)), SIM_CFG.limits(2)) * SIM_CFG.deep.k + $K$;
    end""", """
    def $F$(x, g):
        cfg = g["SIM_CFG"]
        low, high = cfg["limits"][0, 0], cfg["limits"][0, 1]
        return np.minimum(np.maximum(x, low), high) * cfg["deep"]["k"] + $K$""", globals=("SIM_CFG",), flag="global_read")

add("global_struct_write", """
    function y = $F$(x)
    global SIM_CFG
    SIM_CFG.deep.k = SIM_CFG.deep.k + 1;
    SIM_CFG.last = $K$;
    y = x(1) + SIM_CFG.deep.k;
    end""", """
    def $F$(x, g):
        cfg = dict(g["SIM_CFG"])
        cfg["deep"] = dict(cfg["deep"], k=cfg["deep"]["k"] + 1)
        cfg["last"] = float($K$)
        g["SIM_CFG"] = cfg
        return x[0, 0] + cfg["deep"]["k"]""", globals=("SIM_CFG",), flag="global_write")

add("global_unused", """
    function y = $F$(x)
    global SIM_GAIN
    y = x + $K$;
    end""", """
    def $F$(x):
        return x + $K$""", flag="global_unused")

add("persistent_cache", """
    function y = $F$(x)
    persistent table
    if isempty(table)
        table = (1:8)' * $K$;
    end
    y = x + table;
    end""", """
    def $F$(x):
        return x + np.arange(1.0, 9).reshape(-1, 1) * $K$""", flag="persistent")

add("persistent_counter", """
    function n = $F$(cmd)
    persistent count
    if isempty(count) || ischar(cmd)
        count = 0;
    end
    if ~ischar(cmd)
        count = count + cmd;
    end
    n = count + $K$;
    end""", """
    def $F$(cmd, count=[0.0]):
        if isinstance(cmd, str):
            count[0] = 0.0
        else:
            count[0] += float(cmd.item())
        return count[0] + $K$""", calls=((("word",), 1), (("n",), 1), (("n",), 1)), flag="persistent")

add("random_old_seed", """
    function y = $F$(n)
    rand('state', $K$);
    y = rand(1, 3) + n;
    end""", calls=((("n",), 1),), outcome="stays", flag="random")

add("clock", """
    function y = $F$(x)
    t = clock;
    y = x + (t(1) > 2000) * $K$;
    end""", """
    def $F$(x):
        return x + (time.localtime().tm_year > 2000) * $K$""", flag="clock")

add("handle_input", """
    function y = $F$(h, x)
    y = h(x) + $K$;
    end""", calls=((("h", "x"), 1),), outcome="falls back", flag="function_handle")

add("feval_by_name", """
    function y = $F$(name, x)
    y = feval(name, x) + $K$;
    end""", """
    def $F$(name, x):
        return {"abs": np.abs}[name](x) + $K$""", calls=((("name", "x"), 1),), flag="dynamic_code")

add("cellfun_handle", """
    function y = $F$(c)
    y = cellfun(@numel, c) + $K$;
    end""", """
    def $F$(c):
        return np.array([[len(v) if isinstance(v, str) else np.size(v) for v in c]], float) + $K$""", calls=((("c",), 1),))

add("anonymous_capture", """
    function y = $F$(x)
    a = $K$;
    f = @(v) v * a + 1;
    a = 100;
    y = f(x);
    end""", """
    def $F$(x):
        a = $K$
        f = lambda v, a=a: v * a + 1
        a = 100
        return f(x)""")

add("eval_expression", """
    function y = $F$(x)
    expr = 'x * $K$ + 1';
    y = eval(expr);
    end""", """
    def $F$(x):
        return x * $K$ + 1""", flag="dynamic_code")

add("eval_names", """
    function y = $F$(x)
    for i = 1:3
        eval(sprintf('v%d = x(%d) * $K$;', i, i));
    end
    y = eval('v1 + v2 + v3');
    end""", """
    def $F$(x):
        v = [x[i, 0] * $K$ for i in range(3)]
        return v[0] + v[1] + v[2]""", flag="dynamic_code")

add("console_output", """
    function y = $F$(x)
    fprintf('sim %d\\n', $K$);
    y = x + $K$;
    end""", """
    def $F$(x):
        print("sim $K$")
        return x + $K$""", flag="console_output")

add("file_write_read", """
    function y = $F$(x)
    name = [tempname '.txt'];
    fid = fopen(name, 'w');
    fprintf(fid, '%.17g\\n', x * $K$);
    fclose(fid);
    y = load(name);
    delete(name);
    end""", """
    def $F$(x):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("".join(f"{v:.17g}\\n" for v in (x * $K$).ravel()))
        y = np.loadtxt(f.name).reshape(-1, 1)
        os.unlink(f.name)
        return y""", flag="file_write")

add("error_identifier", """
    function y = $F$(x)
    if x(1) < 0
        error('sim:negative', 'negative input %d', $K$);
    end
    y = x;
    end""", """
    def $F$(x):
        if x[0, 0] < 0:
            raise MatlabError("sim:negative", "negative input $K$")
        return x""", calls=((("x",), 1), (("xa",), 1)), catches=True)

add("logical_index", """
    function y = $F$(x)
    y = x(x > 0) * $K$;
    end""", """
    def $F$(x):
        return x[x > 0].reshape(-1, 1) * $K$""")

add("end_index", """
    function y = $F$(x)
    y = [x(end); x(end - 1); x(1)] + $K$;
    end""", """
    def $F$(x):
        return np.array([[x[-1, 0]], [x[-2, 0]], [x[0, 0]]]) + $K$""")

add("grow_in_loop", """
    function y = $F$(n)
    y = [];
    for i = 1:n
        y(end + 1) = i * $K$;
    end
    end""", """
    def $F$(n):
        return np.array([[i * $K$ for i in range(1, int(n.item()) + 1)]], float)""", calls=((("n",), 1),))

add("assign_past_end", """
    function y = $F$(x)
    y = x';
    y(12) = $K$;
    end""", """
    def $F$(x):
        y = np.zeros((1, 12))
        y[0, :x.size] = x.ravel()
        y[0, 11] = $K$
        return y""")

add("delete_elements", """
    function y = $F$(x)
    y = x;
    y(x < 0) = [];
    y(1) = [];
    y = y + $K$;
    end""", """
    def $F$(x):
        return x[~(x < 0)].reshape(-1, 1)[1:] + $K$""")

add("colon_flatten", """
    function y = $F$(A)
    y = A(:)' * $K$;
    end""", """
    def $F$(A):
        return A.reshape(1, -1, order="F") * $K$""", calls=((("A",), 1),))

add("for_over_columns", """
    function y = $F$(A)
    y = 0;
    for col = A
        y = y + col(1) * col(end);
    end
    y = y + $K$;
    end""", """
    def $F$(A):
        return sum(A[0, j] * A[-1, j] for j in range(A.shape[1])) + $K$""", calls=((("A",), 1),))

add("for_over_cell", """
    function y = $F$(c)
    y = 0;
    for item = c
        y = y + numel(item{1});
    end
    y = y + $K$;
    end""", """
    def $F$(c):
        return float(sum(len(v) if isinstance(v, str) else np.size(v) for v in c)) + $K$""", calls=((("c",), 1),))

add("if_on_array", """
    function y = $F$(x)
    if x > -10
        y = $K$;
    else
        y = -$K$;
    end
    if []
        y = y + 100;
    end
    if x
        y = y + 1000;
    end
    end""", """
    def $F$(x):
        y = $K$ if np.all(x > -10) else -$K$
        if x.size and np.all(x):
            y += 1000
        return float(y)""")

add("bsxfun", """
    function y = $F$(x, A)
    y = bsxfun(@plus, A(1, :), x(1:3)) * $K$;
    end""", """
    def $F$(x, A):
        return (A[0:1, :] + x[0:3]) * $K$""", calls=((("x", "A"), 1),))

add("matrix_and_elementwise", """
    function y = $F$(A)
    y = A * A' + A(:, 1:3) .* A(:, 2:4) * $K$;
    end""", """
    def $F$(A):
        return A @ A.T + A[:, 0:3] * A[:, 1:4] * $K$""", calls=((("A",), 1),))

add("int_saturate", """
    function y = $F$(k8)
    y = k8 * 2 + int8($K$);
    end""", """
    def $F$(k8):
        doubled = ml.integer(k8.astype(float) * 2, "i1")
        return ml.integer(doubled.astype(float) + $K$, "i1")""", calls=((("k8",), 1),))

add("int_divide", """
    function y = $F$(k8)
    y = k8 / int8(8) + int8($K$);
    end""", """
    def $F$(k8):
        return ml.integer(ml.integer(k8.astype(float) / 8, "i1").astype(float) + $K$, "i1")""", calls=((("k8",), 1),))

add("single_with_double", """
    function y = $F$(f, x)
    y = f * 2 + single(x(1:3))' * $K$;
    end""", """
    def $F$(f, x):
        return f * np.float32(2) + x[0:3].astype("f4").T * np.float32($K$)""", calls=((("f", "x"), 1),))

add("complex_from_real", """
    function y = $F$(x)
    y = sqrt(x) + $K$;
    end""", """
    def $F$(x):
        return np.emath.sqrt(x) + $K$""", exact=False)

add("empty_arrays", """
    function y = $F$(e)
    y = [sum(e), prod(e), numel(e), isempty(e), $K$];
    end""", """
    def $F$(e):
        return np.hstack([e.sum(axis=0, keepdims=True), e.prod(axis=0, keepdims=True), [[float(e.size), float(e.size == 0), $K$]]])""",
    calls=((("e",), 1),))

add("nan_in_sort_and_max", """
    function [s, m, i] = $F$(v)
    s = sort(v);
    [m, i] = max(v);
    m = m + $K$;
    end""", """
    def $F$(v):
        return np.sort(v, axis=1), np.nanmax(v) + $K$, float(np.nanargmax(v) + 1)""", calls=((("v",), 3),))

add("sort_descend", """
    function [s, i] = $F$(v)
    [s, i] = sort(v, 'descend');
    i = i + $K$;
    end""", """
    def $F$(v):
        s, order = ml.sort_descending(v, axis=1)
        return s, order + 1.0 + $K$""", calls=((("v",), 2),))

add("struct_fields", """
    function y = $F$(st)
    names = fieldnames(st);
    y = numel(names) + st.a + numel(st.b) + sum(st.v) + $K$;
    end""", """
    def $F$(st):
        return len(st) + st["a"] + len(st["b"]) + st["v"].sum() + $K$""", calls=((("st",), 1),))

add("dynamic_field", """
    function s = $F$(st)
    name = sprintf('f%d', $K$);
    s = st;
    s.(name) = $K$;
    s.a = s.a + 1;
    end""", """
    def $F$(st):
        s = dict(st)
        s["f$K$"] = float($K$)
        s["a"] = s["a"] + 1
        return s""", calls=((("st",), 1),))

add("nested_cell", """
    function c = $F$(c)
    c{2} = upper(c{2});
    c{end + 1} = {$K$, c{1}};
    end""", """
    def $F$(c):
        return Cell([c[0], c[1].upper(), c[2], Cell([float($K$), c[0]])])""", calls=((("c",), 1),))

add("struct_array", """
    function s = $F$(n)
    s = struct('id', {1, 2, 3}, 'name', {'a', 'bb', 'ccc'});
    s(2).id = $K$ + n;
    s = s([3 1 2]);
    end""", """
    def $F$(n):
        return StructArray([{"id": 3.0, "name": "ccc"}, {"id": 1.0, "name": "a"}, {"id": $K$ + n, "name": "bb"}])""",
    calls=((("n",), 1),))

add("text_matrix", """
    function m = $F$(s)
    m = char(s, 'ab', sprintf('%d', $K$));
    end""", """
    def $F$(s):
        return np.array([s.ljust(6), "ab".ljust(6), str($K$).ljust(6)])""", calls=((("s",), 1),))

add("text_and_numbers", """
    function [t, v] = $F$(x)
    t = sprintf('%d,%.3f;%g', $K$, x(1), x(2) * 1e6);
    v = str2double('1e3') + numel(num2str(pi, 8));
    end""", """
    def $F$(x):
        return f"$K$,{x[0, 0]:.3f};{x[1, 0] * 1e6:g}", float("1e3") + len(f"{np.pi:.8g}")""", calls=((("x",), 2),))

add("text_other_language", """
    function t = $F$(s)
    t = [s char([32 1513 1500 1493 1501 48 + $K$])];
    end""", """
    def $F$(s):
        return s + " \\u05e9\\u05dc\\u05d5\\u05dd" + str($K$)""", calls=((("s",), 1),))

add("string_functions", """
    function [a, b, c] = $F$(s)
    a = [upper(s(1)) s(2:end)];
    b = strrep(strtrim(['  ' s '  ']), 'g', 'G');
    c = regexprep(s, '[aeiou]', num2str($K$));
    end""", """
    def $F$(s):
        return s[0].upper() + s[1:], ("  " + s + "  ").strip().replace("g", "G"), re.sub("[aeiou]", "$K$", s)""",
    calls=((("s",), 3),))

add("mod_rem_round", """
    function y = $F$(x)
    y = [mod(x, 3)', rem(x, 3)', round(x)', fix(x)'] + $K$;
    end""", """
    def $F$(x):
        return np.hstack([ml.mod(x, 3).T, ml.rem(x, 3).T, ml.rnd(x).T, np.fix(x).T]) + $K$""")

add("colon_with_fractions", """
    function y = $F$(n)
    y = (0:0.1:1) * $K$ + n;
    end""", """
    def $F$(n):
        return ml.colon(0, 0.1, 1).reshape(1, -1) * $K$ + n""", calls=((("n",), 1),), exact=False)

add("unique_ismember_find", """
    function [u, tf, r, c] = $F$(v, A)
    u = unique(v(~isnan(v)));
    tf = ismember(A(1, :), [1 7 12]);
    [r, c] = find(A > 10 - $K$);
    end""", """
    def $F$(v, A):
        cols, rows = np.nonzero((A > 10 - $K$).T)
        return (np.unique(v[~np.isnan(v)]).reshape(1, -1), np.isin(A[0:1, :], [1, 7, 12]),
                rows.reshape(-1, 1) + 1.0, cols.reshape(-1, 1) + 1.0)""", calls=((("v", "A"), 4),))

add("transpose_of_complex", """
    function [a, b] = $F$(z)
    a = z' * $K$;
    b = z.' * $K$;
    end""", """
    def $F$(z):
        return z.conj().T * $K$, z.T * $K$""", calls=((("z",), 2),))

add("filter_conv_fft", """
    function [a, b, c] = $F$(x)
    a = filter([1 $K$], 1, x);
    b = conv(x', [1 2 1]);
    c = abs(fft(x));
    end""", """
    def $F$(x):
        return (lfilter([1.0, $K$], [1.0], x, axis=0), np.convolve(x.ravel(), [1.0, 2, 1]).reshape(1, -1),
                np.abs(np.fft.fft(x, axis=0)))""", calls=((("x",), 3),), exact=False)

add("solve", """
    function y = $F$(A)
    M = A(:, 1:3) + eye(3) * 10;
    y = M \\ [1; 2; $K$];
    end""", """
    def $F$(A):
        return np.linalg.solve(A[:, 0:3] + np.eye(3) * 10, np.array([[1.0], [2.0], [$K$]]))""", calls=((("A",), 1),), exact=False)

add("default_dimensions", """
    function [a, b, c] = $F$(A)
    a = sum(A);
    b = cumsum(A, 2);
    c = mean(A(:)) + $K$;
    end""", """
    def $F$(A):
        return A.sum(axis=0, keepdims=True), np.cumsum(A, axis=1), A.mean() + $K$""", calls=((("A",), 3),))

add("names_that_hide_builtins", """
    function y = $F$(x)
    sum = 0;
    for i = 1:numel(x)
        sum = sum + x(i) * $K$;
    end
    y = sum + 2i;
    end""", """
    def $F$(x):
        return np.array([[complex(float(x.sum()) * $K$, 2)]])""")

add("continuation_and_comments", """
    function y = $F$(x)
    %{
    block comment with 'quotes' and the word end
    %}
    t = 'it''s'; % comment with a ' quote
    y = x' * ...
        $K$ + numel(t);
    y = y';
    end""", """
    def $F$(x):
        return x * $K$ + 4""")

add("command_syntax", """
    function y = $F$(x)
    warning off sim:quiet
    format long
    y = x + $K$;
    format short
    end""", """
    def $F$(x):
        return x + $K$""", flag="session_state")

add("while_break_continue", """
    function y = $F$(n)
    y = 0;
    i = 0;
    while true
        i = i + 1;
        if mod(i, 2) == 0, continue, end
        if i > n * 3, break, end
        y = y + i;
    end
    y = y + $K$;
    end""", """
    def $F$(n):
        y, i = 0.0, 0
        while True:
            i += 1
            if i % 2 == 0:
                continue
            if i > n.item() * 3:
                break
            y += i
        return y + $K$""", calls=((("n",), 1),))

add("switch_on_text", """
    function y = $F$(s)
    switch lower(s)
        case {'legacy', 'old'}
            y = $K$;
        case 'new'
            y = -$K$;
        otherwise
            y = 0;
    end
    end""", """
    def $F$(s):
        return float({"legacy": $K$, "old": $K$, "new": -$K$}.get(s.lower(), 0))""", calls=((("s",), 1),))

add("try_catch", """
    function y = $F$(c)
    try
        y = c{10};
    catch
        y = $K$;
    end
    end""", """
    def $F$(c):
        try:
            return c[9]
        except IndexError:
            return float($K$)""", calls=((("c",), 1),))

add("logical_operators", """
    function y = $F$(L, x)
    y = double(any(L) && all(x > -5)) + sum(L | ~L) + xor(L(1), L(2)) + $K$;
    end""", """
    def $F$(L, x):
        return float(L.any() and (x > -5).all()) + float((L | ~L).sum()) + float(L[0, 0] ^ L[0, 1]) + $K$""",
    calls=((("L", "x"), 1),))

add("output_classes", """
    function [a, b, c] = $F$(x)
    a = x > 0;
    b = uint8(numel(x) + $K$);
    c = int32(-$K$);
    end""", """
    def $F$(x):
        return x > 0, np.uint8(x.size + $K$), np.int32(-$K$)""", calls=((("x",), 3),))

add("large_output", """
    function y = $F$(n)
    y = repmat((1:1000)' * $K$, 1, 200);
    y(n, n) = -1;
    end""", """
    def $F$(n):
        y = np.tile(np.arange(1.0, 1001).reshape(-1, 1) * $K$, (1, 200))
        y[int(n.item()) - 1, int(n.item()) - 1] = -1
        return y""", calls=((("n",), 1),), once=True)

add("chain", """
    function y = $F$(x)
    y = $PREV$ + $K$;
    end""", """
    def $F$(x):
        return $PREV$ + $K$""")

add("nested_shared", """
    function [total, count] = $F$(x)
    total = $K$;
    count = 0;
    for i = 1:numel(x)
        $F$_add(x(i));
    end
        function $F$_add(v)
            total = total + v;
            count = count + 1;
        end
    end""", """
    def $F$(x):
        total, count = float($K$), 0.0
        for v in x.ravel():
            total += v
            count += 1
        return total, count""", calls=((("x",), 2),), flag="nested", needs_end=True)

add("evalin_caller", """
    function y = $F$()
    v = evalin('caller', 'in.x');
    y = sum(v) + numel(v) * $K$;
    end""", calls=(((), 1),), outcome="direct", flag="caller")

add("assignin_caller", """
    function y = $F$(x)
    assignin('caller', 'sim_note_$F$', x * $K$);
    y = sum(x) + $K$;
    end""", outcome="direct", flag="caller", after=("o = [o {sim_note_$F$}];",))

add("inputname_label", """
    function [label, y] = $F$(v)
    label = inputname(1);
    y = sum(v) + $K$;
    end""", calls=((("=signal",), 2),), outcome="direct", flag="caller", before=("signal = in.x;",))

add("dbstack_caller", """
    function [name, y] = $F$(x)
    s = dbstack;
    name = s(2).name;
    y = sum(x) * $K$;
    end""", calls=((("x",), 2),), outcome="direct", flag="caller")

add("appdata_state", """
    function y = $F$(cmd)
    if ~isappdata(0, 'sim_$F$') || ischar(cmd)
        setappdata(0, 'sim_$F$', 0);
    end
    if ~ischar(cmd)
        setappdata(0, 'sim_$F$', getappdata(0, 'sim_$F$') + 1);
    end
    y = getappdata(0, 'sim_$F$') + $K$;
    end""", calls=((("word",), 1), (("n",), 1), (("n",), 1)), outcome="stays", flag="gui_state")

add("path_change", """
    function y = $F$(x)
    old = cd(tempdir);
    y = x * $K$;
    cd(old);
    addpath(tempdir);
    rmpath(tempdir);
    end""", outcome="stays", flag="path")

add("histc_counts", """
    function n = $F$(x)
    edges = [-1 0 0.5 (1 + 0.5 * mod($K$, 3))];
    n = histc(x, edges);
    end""", """
    def $F$(x):
        return ml.histc(x, [-1.0, 0.0, 0.5, 1 + 0.5 * ($K$ % 3)])""")

add("interp1_linear", """
    function y = $F$(xi)
    xs = [-1 -0.5 0.25 1];
    ys = [$K$ 2 -1 0.5];
    y = interp1(xs, ys, xi);
    end""", """
    def $F$(xi):
        return np.interp(xi, [-1.0, -0.5, 0.25, 1.0], [$K$, 2.0, -1.0, 0.5], left=np.nan, right=np.nan)""", exact=False)

add("old_encoding_source", """
    function [y, n, codes] = sim_old_text(x)
    % libell\u00e9, mod\u00e8le, f\u00fcr
    label = 'caf\u00e9 cr\u00e8me f\u00fcr';
    y = sum(x) + 1;
    n = numel(label);
    codes = double(label);
    end""", calls=((("x",), 3),), outcome="stays", flag="encoding", once=True, own_file="sim_old_text")

MATLAB_INPUTS = """
    in.x = [-3; -2; -1; 0; 1; 2; 3; 4] * 0.5;
    in.xa = abs(in.x);
    in.n = 5;
    in.A = reshape(1:12, 3, 4);
    in.s = 'legacy';
    in.c = {1, 'two', [3 4]};
    in.st = struct('a', 1, 'b', 'text', 'v', [1 2 3]);
    in.z = [1+2i, 3-4i, -1i];
    in.k8 = int8([100 -100 50 7]);
    in.e = zeros(0, 3);
    in.L = [true false true true];
    in.v = [3 1 NaN 2 1];
    in.f = single([0.1 0.2 0.3]);
    in.word = 'reset';
    in.name = 'abs';
    in.h = @(v) v .^ 2;
"""

MATLAB_GLOBALS = """
    SIM_GAIN = 1.5;
    SIM_COUNT = 0;
    SIM_LOG = [];
    SIM_CFG = struct('name', 'cfg', 'limits', [-2 2], 'deep', struct('k', 3));
"""


def python_inputs():
    """The inputs of sim_inputs.m as the bridge hands them to a port."""
    from mlbridge.data_io import Cell
    x = np.array([[-3.0], [-2], [-1], [0], [1], [2], [3], [4]]) * 0.5
    return {"x": x, "xa": np.abs(x), "n": np.array([[5.0]]), "A": np.arange(1.0, 13).reshape(3, 4, order="F"), "s": "legacy",
            "c": Cell([np.array([[1.0]]), "two", np.array([[3.0, 4.0]])]),
            "st": {"a": np.array([[1.0]]), "b": "text", "v": np.array([[1.0, 2, 3]])},
            "z": np.array([[1 + 2j, 3 - 4j, -1j]]), "k8": np.array([[100, -100, 50, 7]], "i1"), "e": np.zeros((0, 3)),
            "L": np.array([[True, False, True, True]]), "v": np.array([[3, 1, np.nan, 2, 1]]),
            "f": np.array([[0.1, 0.2, 0.3]], "f4"), "word": "reset", "name": "abs"}


def python_globals():
    return {"SIM_GAIN": np.array([[1.5]]), "SIM_COUNT": np.array([[0.0]]), "SIM_LOG": np.zeros((0, 0)),
            "SIM_CFG": {"name": "cfg", "limits": np.array([[-2.0, 2.0]]), "deep": {"k": np.array([[3.0]])}}}


SECTIONS = [
    """
    win = $K$ + 2;
    out_$J$ = zeros(size(out_$P$));
    for k = 1:numel(out_$P$)
        lo = max(1, k - win);
        hi = min(numel(out_$P$), k + win);
        out_$J$(k) = sum(out_$P$(lo:hi)) / (hi - lo + 1);
    end
    total = total + sum(abs(out_$J$));
    result.s_$J$ = out_$J$(1:5)';
    """, """
    peaks_$J$ = [];
    for k = 2:numel(out_$P$) - 1
        if out_$P$(k) > out_$P$(k - 1) && out_$P$(k) >= out_$P$(k + 1) && out_$P$(k) > 0.05 * $K$
            peaks_$J$(end + 1) = k;
        end
    end
    out_$J$ = out_$P$;
    out_$J$(peaks_$J$) = out_$P$(peaks_$J$) * SIM_GAIN;
    names{end + 1} = sprintf('peaks_%d', numel(peaks_$J$));
    result.s_$J$ = peaks_$J$;
    """, """
    for band = 1:3
        eval(sprintf('band_$J$_%d = out_$P$ * %d + $K$;', band, band));
    end
    out_$J$ = (band_$J$_1 + band_$J$_2 + band_$J$_3) / 6;
    clear band band_$J$_1 band_$J$_2
    result.s_$J$ = [exist('band_$J$_1', 'var'), exist('band_$J$_3', 'var'), out_$J$(end)];
    """, """
    tmp_file = [tempname '.mat'];
    gain_$J$ = SIM_GAIN * $K$;
    offset_$J$ = mean(out_$P$);
    save(tmp_file, 'gain_$J$', 'offset_$J$');
    clear gain_$J$ offset_$J$
    load(tmp_file);
    delete(tmp_file);
    out_$J$ = (out_$P$ - offset_$J$) * gain_$J$ / (2 * $K$);
    result.s_$J$ = [gain_$J$, offset_$J$];
    """, """
    sub_in = out_$P$;
    sub_k = $K$;
    sim_sub
    out_$J$ = sub_out;
    result.s_$J$ = sub_note;
    """, """
    info_$J$ = struct('name', sprintf('stage%d', $J$), 'size', size(out_$P$), 'range', [min(out_$P$) max(out_$P$)]);
    if ~exist('history', 'var')
        history = {};
    end
    history{end + 1} = info_$J$;
    out_$J$ = (out_$P$ - info_$J$.range(1)) / max(info_$J$.range(2) - info_$J$.range(1), eps);
    result.s_$J$ = numel(history);
    """, """
    mask_$J$ = out_$P$ > median(out_$P$);
    out_$J$ = out_$P$;
    n_$J$ = 0;
    while any(mask_$J$) && n_$J$ < $K$
        out_$J$(mask_$J$) = out_$J$(mask_$J$) * 0.5;
        mask_$J$ = out_$J$ > median(out_$J$);
        n_$J$ = n_$J$ + 1;
    end
    result.s_$J$ = [n_$J$, sum(mask_$J$)];
    """, """
    M_$J$ = reshape(out_$P$(1:96), 12, 8);
    M_$J$ = M_$J$' * M_$J$ + eye(8) * $K$;
    v_$J$ = M_$J$ \\ ones(8, 1);
    out_$J$ = out_$P$ + v_$J$(mod(0:numel(out_$P$) - 1, 8)' + 1) * 0.01;
    result.s_$J$ = v_$J$';
    """]

SCRIPT_HEAD = """
    % Made-up legacy analysis script. Every section uses variables that earlier sections left behind.
    clear all; close all; clc
    global SIM_GAIN SIM_LOG
    SIM_GAIN = 2;
    SIM_LOG = [];
    fs = 100;
    t = (0:fs - 1)' / fs;
    out_0 = sin(2 * pi * 5 * t) + 0.5 * cos(2 * pi * 12 * t);
    total = 0;
    names = {};
    result = struct();
"""

SUB_SCRIPT = """
    % Uses sub_in and sub_k from the calling script and leaves sub_out and sub_note behind.
    sub_out = cumsum(sub_in) / numel(sub_in) * sub_k;
    sub_out = sub_out - mean(sub_out);
    sub_note = sprintf('%d:%.4f', sub_k, sub_out(end));
    SIM_LOG(end + 1) = sub_k;
"""

PORTS_HEAD = '''"""Generated Python versions of the made-up legacy program."""
import os
import re
import tempfile
import time

import mlcompat as ml
import numpy as np
from mlbridge.data_io import Cell, StructArray
from mlbridge.registry import MatlabError, export
from scipy.signal import lfilter
'''


def fill(text, **values):
    for key, value in values.items():
        text = text.replace(f"${key}$", str(value))
    return text


def block(text):
    return textwrap.dedent(text).strip() + "\n"


def call_lines(unit, function, pattern, handle=None):
    lines = [*(fill(line, F=function) for line in pattern.before), "o = {};"]
    for args, nout in pattern.calls:
        values = [a[1:] if a.startswith("=") else f"in.{a}" for a in args]
        if pattern.outcome == "direct" and not handle:
            target = f"{function}({', '.join(values)})"
        else:
            target = f"mlb.run({', '.join([handle or '@' + function, *values])})"
        call = f"t = cell(1, {nout}); [t{{:}}] = {target};"
        if pattern.catches:
            call = f"try\n    {call}\ncatch err\n    t = {{err.identifier}};\nend"
        lines += [call, "o = [o t];"]
    lines += [fill(line, F=function) for line in pattern.after]
    return "\n".join(lines + [f"r.{unit} = o;"])


def wrapped_lines(direct):
    text = ("function r = sim_wrapped(in)\n%SIM_WRAPPED Call through mlb.run the functions that must be called directly.\n"
            "h = sim_lib('direct');\nr = struct();\n")
    for name, (function, pattern) in direct.items():
        body = textwrap.indent(call_lines(name, function, pattern, handle=f"h.{name}"), "    ")
        text += f"try\n{body}\ncatch err\n    r.{name} = {{err.identifier}};\nend\n"
    return text + "end\n"


def generate(out, functions=300, sections=40):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    files = ["sim_lib", "sim_part2", "sim_part3"]
    share = [0.6, 0.8, 1.0]
    bodies = {f: [] for f in files}
    callers = {f: [] for f in files}
    last_chain = dict.fromkeys(files)
    ports, manifest, calls = [PORTS_HEAD], [], []
    used = set()
    direct = {}
    k = position = 0
    while k < functions:
        pattern = PATTERNS[position % len(PATTERNS)]
        position += 1
        file = files[next(i for i, s in enumerate(share) if k + 1 <= functions * s)]
        if pattern.once and pattern.name in used or pattern.needs_end and file == "sim_part3":
            continue
        used.add(pattern.name)
        k += 1
        if pattern.own_file:
            file = "sim_lib"
        function = unit = pattern.own_file or f"u{k:04d}_{pattern.name}"
        values = {"F": function, "K": 1 + k % 7}
        matlab, python = pattern.matlab, pattern.python
        if pattern.name == "chain":
            previous = last_chain[file]
            matlab = matlab.replace("$PREV$", f"mlb.run(@{previous}, x)" if previous else "x")
            python = python.replace("$PREV$", f"{previous}(x)" if previous else "x")
            last_chain[file] = function
        matlab = fill(matlab, **values)
        if file == "sim_part3":
            matlab = matlab.rsplit("\n", 1)[0]
        if pattern.own_file:
            (out / f"{pattern.own_file}.m").write_bytes((matlab + "\n").encode("cp1252"))
        else:
            bodies[file].append(matlab)
        callers[file].append(call_lines(unit, function, pattern))
        name = pattern.own_file or f"{file}/{function}"
        if pattern.outcome == "direct" and file == "sim_lib":
            direct.setdefault(pattern.name, (function, pattern))
        if python:
            ports.append(f'@export("{name}")\n{fill(python, **values)}\n')
        manifest.append("\t".join([unit, name, pattern.outcome, str(int(pattern.exact)), ",".join(pattern.globals) or "-",
                                   pattern.flag or "-", pattern.name]))
        calls.append((name, pattern))
    for i, file in enumerate(files):
        scale = f"function y = scale(x)\ny = x * {i + 2};\nend"
        if file == "sim_part3":
            scale = scale.rsplit("\n", 1)[0]
        bodies[file].append(scale)
        callers[file].append(f"r.scale_{file} = {{mlb.run(@scale, in.x)}};")
        ports.append(f'@export("{file}/scale")\ndef scale_{file}(x):\n    return x * {i + 2}\n')
        manifest.append("\t".join([f"scale_{file}", f"{file}/scale", "moves", "1", "-", "-", "same_name_in_files"]))
        head = f"function r = {file}(r, in)\n%{file.upper()} Made-up legacy code: many inner functions in one file, sharing globals.\n"
        if file == "sim_lib":
            mine = [(n.split("/")[1], q) for n, q in calls if n.startswith("sim_lib/")]
            few = ", ".join("@" + n for n, q in mine if q.name == "no_inputs")
            every = ", ...\n        ".join("@" + n for n, q in mine)
            handles = ", ".join(f"'{n}', @{f}" for n, (f, _) in direct.items())
            head += f"if nargin == 1 && ischar(r) && strcmp(r, 'direct')\n    r = struct({handles});\n    return\nend\n"
            head += f"if nargin == 0\n    r = {{{few}}};\n    return\nend\nif nargin == 1\n    r = {{{every}}};\n    return\nend\n"
        end = "" if file == "sim_part3" else "end\n"
        (out / f"{file}.m").write_text(head + "\n".join(callers[file]) + "\n" + end + "\n" + "\n\n".join(bodies[file]) + "\n")
    (out / "sim_wrapped.m").write_text(wrapped_lines(direct))
    (out / "sim_direct.txt").write_text("".join(f"{n}\t{f}\n" for n, (f, _) in direct.items()))
    (out / "sim_inputs.m").write_text("function in = sim_inputs()\n%SIM_INPUTS The same inputs for every run.\n"
                                      + block(MATLAB_INPUTS) + "end\n")
    (out / "sim_run.m").write_text(
        "function r = sim_run()\n%SIM_RUN Run the whole made-up program and return every result.\n"
        "global SIM_GAIN SIM_COUNT SIM_LOG SIM_CFG\n" + block(MATLAB_GLOBALS) + "in = sim_inputs();\nr = struct();\n"
        + "".join(f"r = {f}(r, in);\n" for f in files) + "r.globals = {SIM_GAIN, SIM_COUNT, SIM_LOG, SIM_CFG};\nend\n")
    script = [block(SCRIPT_HEAD)]
    for j in range(1, sections + 1):
        section = fill(SECTIONS[(j - 1) % len(SECTIONS)], J=j, P=j - 1, K=1 + j % 5)
        script.append(f"%% section {j}\n" + block(section))
    script.append(f"result.total = total;\nresult.names = names;\nresult.final = out_{sections};\nresult.log = SIM_LOG;\n")
    (out / "sim_script.m").write_text("\n".join(script))
    (out / "sim_sub.m").write_text(block(SUB_SCRIPT))
    (out / "sim_ports.py").write_text("\n\n".join(ports))
    (out / "sim_manifest.txt").write_text("\n".join(manifest) + "\n")
    return calls


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--functions", type=int, default=300)
    p.add_argument("--sections", type=int, default=40)
    a = p.parse_args()
    calls = generate(a.out, a.functions, a.sections)
    lines = sum(len(f.read_bytes().splitlines()) for f in Path(a.out).glob("*.m"))
    print(f"{len(calls)} functions from {len(PATTERNS)} patterns, {a.sections} script sections, {lines} lines of MATLAB in {a.out}")


if __name__ == "__main__":
    main()
