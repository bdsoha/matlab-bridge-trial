function suite_monolith(out)
%SUITE_MONOLITH Inner functions of one large file that share globals, in every mode.
here = fileparts(mfilename('fullpath'));
addpath(fullfile(fileparts(fileparts(here)), 'trial', 'plant'));
home = fullfile(out, 'monolith');
names = {'limit', 'apply_gain', 'stats', 'log_step', 'next_id', 'area_under'};
[y0, i0, g0] = go();
listed();
python = has_python();
modes = {'matlab', 'record', 'shadow'};
if ~python, modes = modes(1:2); end
for m = modes
    set_all(names, m{1});
    [y, i, g] = go();
    check(['same results: ' m{1}], same_bits({y0, i0, g0}, {y, i, g}));
end
if python
    log = fileread(fullfile(home, 'problems.log'));
    check('shadow notes what it cannot send', ~isempty(strfind(log, 'function_handle')), log(1:min(end, 150))); %#ok<STREMP>
    shadow = fileread(fullfile(home, 'shadow.jsonl'));
    check('shadow compares globals', ~isempty(strfind(shadow, 'global PLANT_COUNT'))); %#ok<STREMP>
    lines = regexp(strtrim(shadow), '\n', 'split');
    bad = lines(~cellfun('isempty', strfind(lines, '"ok": false')));
    check('shadow differs only for the function with a hidden counter', ~isempty(bad) && all(~cellfun('isempty', strfind(bad, 'next_id'))), sprintf('%d of %d calls differ', numel(bad), numel(lines)));
    for k = 1:4
        set_all(names, 'matlab');
        mlb.mode(['plant_step/' names{k}], 'python');
        [y, i, g] = go();
        check(['same results: only ' names{k} ' in Python'], same_bits({y0, i0, g0}, {y, i, g}));
    end
    set_all(names(1:4), 'python');
    [y, i, g] = go();
    check('same results: four functions in Python', same_bits({y0, i0, g0}, {y, i, g}));
    mlb.mode('plant_step/area_under', 'python');
    before = numel(fileread(fullfile(home, 'problems.log')));
    lastwarn('');
    [y, i, g] = go();
    [~, wid] = lastwarn;
    log = fileread(fullfile(home, 'problems.log'));
    check('a function handle input falls back to MATLAB with the same results', same_bits({y0, i0, g0}, {y, i, g}));
    check('the fallback is noted by name', ~isempty(strfind(log(before+1:end), 'Input 1 of plant_step/area_under is a function_handle'))); %#ok<STREMP>
    check('the fallback warns', strcmp(wid, 'mlb:fallback'), wid);
else
    check('skipped: shadow and python modes need Python', true, '');
end
set_all(names, 'matlab');
[y, i, g] = go();
check('switched back to MATLAB', same_bits({y0, i0, g0}, {y, i, g}));

if python
    mlb.globals('plant_step/apply_gain', {});
    mlb.mode('plant_step/apply_gain', 'python');
    expect_error('a forgotten global gives a clear error', 'uses globals, but none are listed', @go);
end
listed();
s = mlb.state();
fid = fopen(fullfile(home, 'modes.txt')); c = textscan(fid, '%s %s %s'); fclose(fid);
check('settings are saved for the next session', numel(c{1}) == numel(s.ids));
mlb.status();
clear global PLANT_GAIN PLANT_COUNT PLANT_LOG
end

function listed()
mlb.globals('plant_step/apply_gain', {'PLANT_GAIN', 'PLANT_COUNT'});
mlb.globals('plant_step/log_step', {'PLANT_LOG'});
end

function set_all(names, value)
for k = 1:numel(names), mlb.mode(['plant_step/' names{k}], value); end
end

function [y, info, g] = go()
global PLANT_GAIN PLANT_COUNT PLANT_LOG
PLANT_GAIN = 0.75; PLANT_COUNT = 0; PLANT_LOG = [];
for k = 1:3
    [y, info] = plant_step((-3:0.5:3) * k / 4, @(x) x.^2);
end
info = rmfield(info, 'id');
g = {PLANT_GAIN, PLANT_COUNT, PLANT_LOG};
end
