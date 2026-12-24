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
mlb.mode(ids(moves), 'matlab');
r = sim_run();
bad = differ(r0, r, all_units, 0);
check('switched back to MATLAB', isempty(bad), few(bad));
check('time for one run', true, sprintf('unlisted %.2f s, listed %.2f s, python %.2f s, %.3f ms per function for looking it up', ...
    plain, listed, python, (listed - plain) / numel(units) * 1000));

lines = numel(regexp(fileread(fullfile(code, 'sim_script.m')), '\n'));
evalin('base', 'sim_script'); a = evalin('base', 'result');
evalin('base', 'sim_script'); b = evalin('base', 'result');
check('the huge script runs twice with the same results', same_bits(a, b) && all(isfinite(a.final)), ...
    sprintf('%d lines, %d results', lines, numel(fieldnames(a))));
made = dir(fullfile(code, 'sim_script_cut_s*.m'));
if ~isempty(made)
    evalin('base', 'sim_script_cut'); c = evalin('base', 'result');
    check('the huge script gives the same results with sections cut into functions', same_bits(a, c), sprintf('%d sections are functions now', numel(made)));
    mlb.mode(regexprep({made.name}, '\.m$', ''), 'record');
    evalin('base', 'sim_script_cut'); c = evalin('base', 'result');
    kept = dir(fullfile(home, 'recordings', 'sim_script_cut_s*'));
    check('the cut sections can be recorded', same_bits(a, c) && ~isempty(kept), sprintf('%d recordings', numel(kept)));
end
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
