function suite_sim(out)
%SUITE_SIM A generated legacy program with every known pattern, in every mode.
code = fullfile(out, 'sim_code');
home = fullfile(out, 'sim');
addpath(code);
fid = fopen(fullfile(code, 'sim_manifest.txt'));
m = textscan(fid, '%s %s %s %d %s %s %s', 'Delimiter', '\t');
fclose(fid);
units = m{1}; ids = m{2}; exact = m{4} == 1;
moves = strcmp(m{3}, 'moves'); back = strcmp(m{3}, 'falls back');
all_units = [units; {'globals'}];
t = tic; r0 = sim_run(); first = toc(t);
t = tic; r = sim_run(); plain = toc(t);
fingerprints(fullfile(out, 'fingerprint_sim_inputs.txt'), sim_inputs());
fingerprints(fullfile(out, 'fingerprint_sim.txt'), r0);
q = r0.sim_old_text;
check('note: text read from a source file in an old Windows encoding', true, sprintf('%d characters, codes %s', q{2}, sprintf('%d ', q{3})));
w = sim_wrapped(sim_inputs());
fid = fopen(fullfile(code, 'sim_direct.txt'));
d = textscan(fid, '%s %s', 'Delimiter', '\t');
fclose(fid);
note = '';
for k = 1:numel(d{1})
    got = w.(d{1}{k});
    word = 'same result';
    if ~same_bits(r0.(d{2}{k}), got)
        word = 'another result';
        if numel(got) == 1 && ischar(got{1}), word = ['error ' got{1}]; end
    end
    note = [note sprintf('%s: %s; ', d{1}{k}, word)]; %#ok<AGROW>
end
check('known fault: wrapping a function that looks at its caller changes it', numel(d{1}) == 4 && isempty(strfind(note, 'same result')), note); %#ok<STREMP>
check('the program runs twice with the same results', isempty(differ(r0, r, all_units, 0)), ...
    sprintf('%d functions; first run %.2f s, second %.2f s', numel(units), first, plain));

same = same_bits(NaN, r0.(units{find(strcmp(m{7}, 'nan_in_sort_and_max'), 1)}){1}(end));
check('note: sort keeps the bits of a NaN', true, sprintf('%d', same));

lists = cell(size(ids));
for k = 1:numel(ids)
    g = regexp(m{5}{k}, ',', 'split');
    lists{k} = g(~strcmp(g, '-'));
end
t = tic; mlb.globals(ids, lists); listing = toc(t);
t = tic; r = sim_run(); listed = toc(t);
check('listing every function keeps the results', isempty(differ(r0, r, all_units, 0)), ...
    sprintf('listing took %.2f s; a run takes %.2f s unlisted and %.2f s listed', listing, plain, listed));

hs = sim_lib();
every = sim_lib(1);
every = every(1:min(end, 2000));
cells = num2cell(every);
names = cellfun(@func2str, every, 'UniformOutput', false);
n = numel(every);
ms = zeros(1, 9);
t = tic; for k = 1:n, q = takes(k); end, ms(1) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = takes(names{k}); end, ms(2) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = takes(every{1}); end, ms(3) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = takes(every{k}); end, ms(4) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = takes(every{k}); end, ms(5) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = takes(cells(k)); end, ms(6) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = inspects(every{k}); end, ms(7) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = mlb.id(cells{k}); end, ms(8) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = mlb.state(); end, ms(9) = toc(t); %#ok<NASGU>
check('cost in ms of passing a value to a small function', true, sprintf(['%d handles: a number %.4f, a name %.4f, one handle %.4f, ' ...
    'each handle %.4f, again %.4f, each handle in a cell %.4f, func2str inside %.4f, mlb.id on a cell %.4f, mlb.state %.4f'], n, ms / n * 1000));
n = numel(hs);
ms = zeros(1, 5);
t = tic; for k = 1:n, q = hs{k}(); end, ms(1) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = calls(hs{k}); end, ms(2) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = calls_feval(hs{k}); end, ms(3) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = mlb.run(hs{k}); end, ms(4) = toc(t); %#ok<NASGU>
t = tic; for k = 1:n, q = mlb.run(hs{1}); end, ms(5) = toc(t); %#ok<NASGU>
check('cost in ms of calling through a handle', true, sprintf(['%d handles: directly %.4f, inside a function %.4f, with feval %.4f, ' ...
    'mlb.run %.4f, mlb.run on one handle %.4f'], n, ms / n * 1000));
mlb.mode(ids(moves), 'record');
t = tic; r = sim_run();
check('same results: record', isempty(differ(r0, r, all_units, 0)), sprintf('%.2f s', toc(t)));
if has_python()
    mlb.mode(ids(moves), 'shadow');
    t = tic; r = sim_run();
    bad = differ(r0, r, all_units, 0);
    check('same results: shadow', isempty(bad), sprintf('%.2f s %s', toc(t), few(bad)));
    lines = regexp(strtrim(fileread(fullfile(home, 'shadow.jsonl'))), '\n', 'split');
    bad = lines(~cellfun('isempty', strfind(lines, '"ok": false')));
    check('shadow: Python agrees with MATLAB on every call', isempty(bad), sprintf('%d of %d calls differ %s', numel(bad), numel(lines), few(bad)));
    noted = {};
    if exist(fullfile(home, 'problems.log'), 'file')
        noted = regexp(strtrim(fileread(fullfile(home, 'problems.log'))), '\n', 'split');
    end
    check('shadow: no call failed in Python', isempty(noted), sprintf('%d noted %s', numel(noted), few(noted)));
    
    mlb.mode(ids(moves | back), 'python');
    t = tic; r = sim_run(); python = toc(t);
    bad = differ(r0, r, [units(exact); {'globals'}], 0);
    check('python: results of exact arithmetic keep their bits', isempty(bad), sprintf('%d of %d differ %s', numel(bad), sum(exact) + 1, few(bad)));
    bad = differ(r0, r, units(~exact), 1e-9);
    check('python: other numeric results stay within 1e-9', isempty(bad), sprintf('%d of %d differ %s', numel(bad), sum(~exact), few(bad)));
    log = '';
    if exist(fullfile(home, 'problems.log'), 'file')
        log = fileread(fullfile(home, 'problems.log'));
    end
    found = true;
    for k = find(back)'
        found = found && ~isempty(strfind(log, ids{k})); %#ok<STREMP>
    end
    check('python: functions with a handle input ran in MATLAB and were noted', found, sprintf('%d functions', sum(back)));
    
    half = false(size(ids)); half(1:2:end) = true;
    mlb.mode(ids(moves | back), 'matlab');
    mlb.mode(ids(moves & half), 'python');
    r = sim_run();
    bad = [differ(r0, r, [units(exact); {'globals'}], 0), differ(r0, r, units(~exact), 1e-9)];
    check('every second function in Python', isempty(bad), few(bad));
else
    check('skipped: shadow and python modes need Python', true, '');
end
mlb.mode(ids(moves), 'matlab');
r = sim_run();
bad = differ(r0, r, all_units, 0);
check('switched back to MATLAB', isempty(bad), few(bad));
if has_python()
    check('time for one run', true, sprintf('unlisted %.2f s, listed %.2f s, python %.2f s, %.3f ms per function for looking it up', ...
        plain, listed, python, (listed - plain) / numel(units) * 1000));
end

lines = numel(regexp(fileread(fullfile(code, 'sim_script.m')), '\n'));
evalin('base', 'sim_script'); a = left_behind();
evalin('base', 'sim_script'); b = left_behind();
check('the huge script runs twice with the same results', same_bits(a.result, b.result) && all(isfinite(a.result.final)), ...
    sprintf('%d lines, %d results, %d variables left behind', lines, numel(fieldnames(a.result)), numel(fieldnames(a))));
steady = fieldnames(a);
steady = steady(cellfun(@(n) isfield(b, n) && same_bits(a.(n), b.(n)), steady));
scripts = {'sim_script_cut', 'sim_script_slim'};
titles = {'cut script', 'cut script that hands back only what is read later'};
for v = 1:numel(scripts)
    made = dir(fullfile(code, [scripts{v} '_s*.m']));
    if isempty(made), continue, end
    parts = regexprep({made.name}, '\.m$', '');
    wanted = steady;
    if v == 2, wanted = {'result'}; end
    evalin('base', scripts{v}); c = left_behind();
    bad = changed(a, c, wanted, v == 1);
    check([titles{v} ': what it leaves behind is the same'], isempty(bad), ...
        sprintf('%d sections are functions, %d variables compared %s', numel(parts), numel(wanted), few(bad)));
    mlb.mode(parts, 'record');
    evalin('base', scripts{v}); c = left_behind();
    mlb.mode(parts, 'matlab');
    kept = dir(fullfile(home, 'recordings', [scripts{v} '_s*']));
    missing = setdiff(parts, {kept.name});
    why = '';
    if exist(fullfile(home, 'problems.log'), 'file')
        noted = regexp(fileread(fullfile(home, 'problems.log')), '[^\n]*\n', 'match');
        noted = noted(~cellfun('isempty', strfind(noted, scripts{v}))); %#ok<STRCL1>
        if ~isempty(noted), why = strtrim(noted{1}); end
    end
    check([titles{v} ': every section can be recorded'], isempty(changed(a, c, wanted, v == 1)) && isempty(missing), ...
        sprintf('%d of %d recorded %s %s', numel(parts) - numel(missing), numel(parts), few(missing), why));
end

trap = fullfile(home, 'trap');
if ~exist(trap, 'dir'), mkdir(trap); end
put(fullfile(trap, 'trap_script.m'), sprintf('gamma = 3;\n'));
put(fullfile(trap, 'trap_function.m'), sprintf('function y = trap_function()\ntrap_script\ny = gamma + 1;\nend\n'));
addpath(trap);
try
    note = sprintf('the function gives %g', trap_function());
catch e
    note = ['the function fails: ' e.identifier];
end
rmpath(trap);
check('note: a script run by a function sets a variable named like a function', true, note);
end

function w = left_behind()
names = evalin('base', 'who');
w = struct();
for k = 1:numel(names)
    w.(names{k}) = evalin('base', names{k});
end
end

function bad = changed(a, c, names, whole)
bad = {};
for k = 1:numel(names)
    n = names{k};
    if ~isfield(c, n)
        bad{end+1} = [n ': gone']; %#ok<AGROW>
        continue
    end
    [ok, why] = same_bits(a.(n), c.(n));
    if ~ok
        bad{end+1} = [n ': ' why]; %#ok<AGROW>
    end
end
if whole
    new = setdiff(fieldnames(c), fieldnames(a));
    for k = 1:numel(new)
        bad{end+1} = [new{k} ': new']; %#ok<AGROW>
    end
end
end

function put(file, text)
fid = fopen(file, 'w');
fprintf(fid, '%s', text);
fclose(fid);
end

function bad = differ(a, b, names, tol)
bad = {};
for k = 1:numel(names)
    n = names{k};
    if ~isfield(b, n)
        bad{end+1} = [n ': missing']; %#ok<AGROW>
        continue
    end
    if tol == 0
        [ok, why] = same_bits(a.(n), b.(n), 'any NaN');
    else
        [ok, why] = close_to(a.(n), b.(n), tol);
    end
    if ~ok
        bad{end+1} = [n ': ' why]; %#ok<AGROW>
    end
end
end

function [ok, why] = close_to(a, b, tol)
why = '';
ok = strcmp(class(a), class(b)) && isequal(size(a), size(b));
if ~ok
    why = 'class or size changed';
elseif iscell(a)
    for k = 1:numel(a)
        [ok, why] = close_to(a{k}, b{k}, tol);
        if ~ok, return, end
    end
elseif isnumeric(a) && ~isempty(a)
    a = double(a(:)); b = double(b(:));
    same = (isnan(a) & isnan(b)) | a == b;
    d = abs(a(~same) - b(~same)) ./ max(1, abs(a(~same)));
    ok = isempty(d) || max(d) <= tol;
    if ~ok, why = sprintf('relative difference %.2g', max(d)); end
else
    ok = isequal(a, b);
    if ~ok, why = 'values changed'; end
end
end

function text = few(list)
text = '';
if ~isempty(list)
    text = sprintf('| %s ', list{1:min(end, 6)});
    text = text(1:min(end, 900));
end
end

function y = takes(f) %#ok<INUSD>
y = isempty(1);
end

function y = inspects(f)
y = func2str(f);
end

function y = calls(f)
y = f();
end

function y = calls_feval(f)
y = feval(f);
end
