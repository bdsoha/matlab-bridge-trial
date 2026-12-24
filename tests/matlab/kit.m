function kit(python)
%KIT Run every test on this machine and write one text file, out/kit_result.txt.
if nargin < 1, python = ''; end
if ~ischar(python), python = char(python); end
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
out = fullfile(root, 'out');
result = fullfile(out, 'kit_result.txt');
suites = {'selftest', 'names', 'numbers', 'copy', 'sim', 'values', 'monolith', 'faults', 'straight', 'large'};
saved = save_env();
try
    if ~exist(out, 'dir'), mkdir(out); end
    addpath(fullfile(root, 'matlab'));
    addpath(here);
    clear_old(out, suites);
    f = fopen(result, 'w');
    if f < 0, error('kit:disk', 'Cannot write %s.', result); end
    fclose(f);
    hide = hidden_paths(root);
    stage(result, hide, 'facts', @facts);
    stage(result, hide, 'missing functions', @() missing_names(root));
    stage(result, hide, 'files that do not load', @() load_errors(root));
    add_lines(result, hide, {'[python]'});
    exe = '';
    try
        [lines, exe] = find_python(python);
        if ~isempty(exe)
            set_python(root, exe);
            if any(exe == '/' | exe == '\') && numel(fileparts(exe)) >= 4
                hide(end+1, :) = {fileparts(exe), '<python>'};
            end
        end
    catch e
        lines = {['running without Python: ' one_line(e.message)]};
        exe = '';
    end
    add_lines(result, hide, [lines, {''}]);
    has_python(~isempty(exe));
    total = 0; failed = 0; skipped = 0;
    for k = 1:numel(suites)
        [n, bad, skip] = run_one(result, hide, out, suites{k});
        total = total + n;
        failed = failed + bad;
        skipped = skipped + skip;
    end
    stage(result, hide, 'fingerprints', @() fingerprint_lines(out));
    add_lines(result, hide, {'[end]', sprintf('checks\t%d', total), sprintf('failed\t%d', failed), ...
        sprintf('skipped suites\t%d', skipped)});
    fprintf('\nResult file: %s\n%d checks, %d failed, %d suites skipped\n', result, total, failed, skipped);
catch e
    fprintf('\nThe kit stopped early: %s\nResult file: %s\n', e.message, result);
end
try
    has_python(true);
    load_env(saved);
catch e
    fprintf('The kit could not restore the settings: %s\n', e.message);
end
end

function saved = save_env()
names = {'MLB_PYTHON', 'PYTHONPATH', 'MLB_CONTRACTS', 'MLB_PORTS', 'PYTHONUTF8', 'MLB_CONNECTION'};
saved = cell(numel(names), 2);
for k = 1:numel(names)
    saved(k, :) = {names{k}, getenv(names{k})};
end
end

function load_env(saved)
for k = 1:size(saved, 1)
    setenv(saved{k, 1}, saved{k, 2});
end
end

function clear_old(out, suites)
patterns = {'results_*.txt', 'fingerprint_*.txt', 'names.txt', 'kit_names_found.txt', 'noise_*.mat'};
for k = 1:numel(patterns)
    found = dir(fullfile(out, patterns{k}));
    for i = 1:numel(found)
        delete(fullfile(out, found(i).name));
    end
end
folders = [suites, {'rec'}];
for k = 1:numel(folders)
    d = fullfile(out, folders{k});
    if exist(d, 'dir')
        [~, ~] = rmdir(d, 's');
    end
end
end

function f = open_file(file, how)
try
    f = fopen(file, how, 'n', 'UTF-8');
catch
    f = -1;
end
if f < 0
    f = fopen(file, how);
end
end

function add_lines(file, hide, lines)
f = open_file(file, 'a');
if f < 0
    fprintf('Cannot write %s\n', file);
    return
end
for k = 1:numel(lines)
    try
        fprintf(f, '%s\n', redact(lines{k}, hide));
    catch
        fprintf(f, 'a line could not be written\n');
    end
end
fclose(f);
end

function stage(result, hide, title, work)
add_lines(result, hide, {['[' title ']']});
try
    lines = work();
catch e
    lines = {['stage failed: ' one_line(e.message)]};
end
add_lines(result, hide, [lines, {''}]);
end

function hide = hidden_paths(root)
places = {root, '<kit>'; tempdir, '<tmp>'; getenv('TEMP'), '<tmp>'; matlabroot, '<matlab>'; ...
    getenv('USERPROFILE'), '<home>'; getenv('HOME'), '<home>'};
hide = cell(0, 2);
for k = 1:size(places, 1)
    p = places{k, 1};
    while ~isempty(p) && (p(end) == '/' || p(end) == '\')
        p = p(1:end-1);
    end
    if numel(p) < 4
        continue
    end
    hide(end+1, :) = {p, places{k, 2}}; %#ok<AGROW>
    if ispc
        hide(end+1, :) = {strrep(p, '\', '/'), places{k, 2}}; %#ok<AGROW>
        hide(end+1, :) = {strrep(p, '\', '\\'), places{k, 2}}; %#ok<AGROW>
    end
end
end

function text = redact(text, hide)
for k = 1:size(hide, 1)
    if ispc
        text = regexprep(text, regexptranslate('escape', hide{k, 1}), hide{k, 2}, 'ignorecase');
    else
        text = strrep(text, hide{k, 1}, hide{k, 2});
    end
end
end

function text = one_line(text)
text = strtrim(regexprep(text, '\s+', ' '));
end

function lines = read_lines(file)
lines = {};
f = open_file(file, 'r');
if f < 0, return, end
while true
    line = fgetl(f);
    if ~ischar(line), break, end
    lines{end+1} = line; %#ok<AGROW>
end
fclose(f);
end

function lines = facts()
[~, largest, endian] = computer;
lines = {};
lines = fact(lines, 'version', @() version);
lines = fact(lines, 'computer', @() computer);
lines = fact(lines, 'arch', @() computer('arch'));
lines = fact(lines, 'windows', @() ispc);
lines = fact(lines, 'java there', @() usejava('jvm'));
lines = fact(lines, 'java version', @() version('-java'));
lines = fact(lines, 'largest array', @() largest);
lines = fact(lines, 'byte order', @() endian);
lines = fact(lines, 'feature getpid works', @() ~isempty(feature('getpid')));
lines = fact(lines, 'urlread', @() exist('urlread') > 0); %#ok<EXIST>
lines = fact(lines, 'urlencode', @() exist('urlencode') > 0); %#ok<EXIST>
lines = fact(lines, 'memmapfile', @() exist('memmapfile') > 0); %#ok<EXIST>
lines = fact(lines, 'containers.Map', @() exist('containers.Map', 'class') > 0);
lines = fact(lines, 'onCleanup', @() exist('onCleanup') > 0); %#ok<EXIST>
lines = fact(lines, 'typecast', @() exist('typecast') > 0); %#ok<EXIST>
end

function lines = fact(lines, key, ask)
try
    v = ask();
    if islogical(v), v = double(v); end
    if isnumeric(v), v = sprintf('%.17g', v); end
catch e
    v = ['error: ' e.message];
end
lines{end+1} = sprintf('%s\t%s', key, one_line(v));
end

function lines = missing_names(root)
file = fullfile(root, 'kit_names.txt');
if ~exist(file, 'file')
    lines = {'kit_names.txt is missing, so no names were looked up'};
    return
end
names = read_lines(file);
lines = {};
for k = 1:numel(names)
    name = strtrim(names{k});
    if ~isempty(name) && known(name) == 0
        lines{end+1} = name; %#ok<AGROW>
    end
end
if isempty(lines), lines = {'none'}; end
end

function code = known(mlb_name)
code = exist(mlb_name); %#ok<EXIST>
end

function lines = load_errors(root)
folders = {fullfile(root, 'matlab', '+mlb'), fullfile(root, 'tests', 'matlab')};
work = tempname;
mkdir(work);
old = cd(work);
back = onCleanup(@() restore_folder(old, work));
lines = {};
broken = fullfile(work, 'kit_broken_on_purpose.m');
f = fopen(broken, 'w');
fprintf(f, 'x = = 1;\n');
fclose(f);
try
    pcode(broken);
    lines{end+1} = 'this check cannot see a broken file on this release, so an empty list proves nothing';
catch
end
for d = 1:numel(folders)
    found = dir(fullfile(folders{d}, '*.m'));
    if isempty(found)
        lines{end+1} = sprintf('%s\tno .m files found', folders{d}); %#ok<AGROW>
    end
    for k = 1:numel(found)
        file = fullfile(folders{d}, found(k).name);
        try
            pcode(file);
        catch e
            text = regexp(strtrim(e.message), '\n', 'split');
            lines{end+1} = sprintf('%s\t%s', file, strtrim(text{1})); %#ok<AGROW>
        end
    end
end
if isempty(lines), lines = {'none'}; end
end

function restore_folder(old, work)
cd(old);
[~, ~] = rmdir(work, 's');
end

function [bad, text] = ask_python(exe, code)
command = sprintf('"%s" -c "%s"', exe, code);
if ~ispc
    command = ['env -u LD_LIBRARY_PATH ' command];
end
[bad, text] = system(command);
end

function [lines, exe] = find_python(python)
exe = '';
if strcmp(python, 'none')
    lines = {'running without Python: asked for with kit(''none'')'};
    return
end
if ~isempty(python)
    candidates = {python};
elseif ~isempty(getenv('MLB_PYTHON'))
    candidates = {getenv('MLB_PYTHON')};
else
    candidates = {'python', 'python3'};
end
found = '';
number = [];
for k = 1:numel(candidates)
    [bad, text] = ask_python(candidates{k}, 'import sys; print(sys.version_info[:3])');
    t = regexp(text, '\((\d+), (\d+), (\d+)\)', 'tokens', 'once');
    if ~bad && ~isempty(t)
        found = candidates{k};
        number = str2double(t);
        break
    end
end
if isempty(found)
    lines = {'running without Python: no Python answered'};
    return
end
lines = {sprintf('python\t%d.%d.%d', number(1), number(2), number(3))};
if number(1) < 3 || (number(1) == 3 && number(2) < 10)
    lines{end+1} = 'running without Python: it is older than 3.10';
    return
end
[bad, text] = ask_python(found, 'import numpy, scipy; print(''versions'', numpy.__version__, scipy.__version__)');
t = regexp(text, 'versions (\S+) (\S+)', 'tokens', 'once');
if bad || isempty(t)
    why = regexp(strtrim(text), '\n', 'split');
    lines{end+1} = ['running without Python: cannot import numpy and scipy: ' one_line(why{end})];
    return
end
lines = [lines, {sprintf('numpy\t%s', t{1}), sprintf('scipy\t%s', t{2})}];
[bad, text] = ask_python(found, 'import pandas; print(''version'', pandas.__version__)');
t = regexp(text, 'version (\S+)', 'tokens', 'once');
if bad || isempty(t)
    lines{end+1} = sprintf('pandas\tnot there; the tests do not need it');
else
    lines{end+1} = sprintf('pandas\t%s', t{1});
end
exe = found;
end

function set_python(root, exe)
setenv('MLB_PYTHON', exe);
setenv('PYTHONPATH', [fullfile(root, 'python') pathsep fullfile(root, 'out', 'sim_code')]);
setenv('MLB_CONTRACTS', fullfile(root, 'contracts', 'tolerances.json'));
setenv('MLB_PORTS', 'ports.straight,ports.demo,ports.numbers,ports.plant,sim_ports');
setenv('PYTHONUTF8', '1');
end

function [total, failed, skipped] = run_one(result, hide, out, name)
add_lines(result, hide, {['[suite ' name ']']});
total = 0; failed = 0; skipped = 0;
file = fullfile(out, ['results_' name '.txt']);
saved = save_env();
folder = pwd;
warnings = warning;
t = tic;
why = '';
try
    ignored = run_suites(name); %#ok<NASGU>
catch e
    why = one_line(e.message);
end
seconds = toc(t);
try
    cd(folder);
    warning(warnings);
    load_env(saved);
    mlb.reset();
catch e
    fprintf('Could not tidy up after suite %s: %s\n', name, e.message);
end
try
    rows = read_lines(file);
    if ~isempty(why)
        rows{end+1} = sprintf('0\tsuite did not run\t%s', why);
    end
    for k = 1:numel(rows)
        if ~isempty(strfind(rows{k}, sprintf('\tskipped: needs Python'))) %#ok<STREMP>
            skipped = 1;
            continue
        end
        total = total + 1;
        failed = failed + strncmp(rows{k}, '0', 1);
    end
    add_lines(result, hide, [rows, {sprintf('--- %d checks, %d failed, %.0f s', total, failed, seconds), ''}]);
    if strcmp(name, 'names') && exist(fullfile(out, 'names.txt'), 'file')
        copyfile(fullfile(out, 'names.txt'), fullfile(out, 'kit_names_found.txt'));
    end
catch e
    failed = failed + 1;
    add_lines(result, hide, {sprintf('0\tsuite results could not be read\t%s', one_line(e.message)), ''});
end
end

function lines = fingerprint_lines(out)
found = dir(fullfile(out, 'fingerprint_*.txt'));
lines = {};
for k = 1:numel(found)
    rows = read_lines(fullfile(out, found(k).name));
    for i = 1:numel(rows)
        lines{end+1} = sprintf('%s\t%s', found(k).name, rows{i}); %#ok<AGROW>
    end
end
end
