function ci_test()
%CI_TEST Run every bridge mode on public code; works in MATLAB and Octave.
here = fileparts(mfilename('fullpath'));
out = fullfile(fileparts(here), 'out');
if ~exist(out, 'dir'), mkdir(out); end
warning('off', 'all');
if exist('OCTAVE_VERSION', 'builtin'), eval('pkg load signal'); end
fprintf('Release %s on %s\n', version, computer);
old = fullfile(here, 'original', 'src');
F = {'zfirstac', 'zfirstacAll', 'zmultanalytFineCSPB', 'zsmoothmapB', 'zcombineRanking4', 'zrefineF06m'};
[x, fs] = audioread(fullfile(old, 'vaiueo2d.wav'));
p = struct('DisplayPlots', 0);
bad = {};

home_to(fullfile(out, 'main'));
tic; mlb.call('MulticueF0v14/zfirstac', 1, {x, fs, 100, 30});
fprintf('First start of the service: %.1f s\n', toc);
for i = 1:5
    tic; mlb.call('MulticueF0v14/zfirstac', 1, {x, fs, 100, 30}); fprintf('Call %d: %.1f ms\n', i, toc * 1000);
end
v = {'original', 'matlab'; 'wrapped', 'matlab'; 'wrapped', 'shadow'; 'wrapped', 'python'; 'wrapped_loop', 'python'; 'wrapped', 'matlab'; 'original', 'matlab'};
t = zeros(3, size(v, 1));
for r = 1:3
    for k = 1:size(v, 1)
        d = fullfile(here, v{k, 1});
        if strcmp(v{k, 1}, 'original'), d = old; end
        addpath(d);
        set_all(F, v{k, 2});
        randn('state', 1); %#ok<RAND>
        tic; [f{k}, u{k}, a{k}] = MulticueF0v14(x, fs, p); t(r, k) = toc; %#ok<AGROW>
        fprintf('  round %d %s %s %.2f s\n', r, v{k, 1}, v{k, 2}, t(r, k));
        rmpath(d);
    end
end
base = median([t(:, 1); t(:, 7)]);
for k = 1:size(v, 1)
    e = max(abs(f{k}(:) - f{1}(:)));
    same = isequal(u{k}, u{1});
    fprintf('%-13s %-7s %6.3f %6.3f %6.3f s  %+6.1f%%  max pitch change %.1e Hz, same voicing %d\n', v{k, 1}, v{k, 2}, t(:, k), 100 * (median(t(:, k)) / base - 1), e, same);
    if ~same || e > 1e-4 || (any(strcmp(v{k, 2}, {'matlab', 'shadow'})) && ~isequaln(a{k}, a{1}))
        bad{end+1} = [v{k, 1} ' ' v{k, 2}]; %#ok<AGROW>
    end
end

addpath(fullfile(here, 'wrapped'));
set_all(F, 'python');
[f0, vuv] = MulticueF0v14(x, fs, p); %#ok<ASGLU>
rmpath(fullfile(here, 'wrapped'));
addpath(old);
for k = 1:2
    if k == 1, g = f{1}; else, g = f0; end
    randn('state', 1); rand('state', 1); %#ok<RAND>
    ap = exstraightAPind(x, fs, g);
    sg = exstraightspec(x, g, fs);
    sy{k} = exstraightsynth(g, sg, ap, fs); %#ok<AGROW>
end
fprintf('Sound: max change %.1e of %.1e\n', max(abs(sy{1}(:) - sy{2}(:))), max(abs(sy{1}(:))));
rmpath(old);

id = 'MulticueF0v14/zfirstac'; in = {x, fs, 100, 30};
one = mlb.call(id, 1, in);
n = 200;
tic; for i = 1:n, mlb.call(id, 1, in); end
fprintf('One Python call with a %d kB input: %.2f ms\n', round(numel(x) * 8 / 1000), toc / n * 1000);
addpath(fullfile(here, 'pieces')); h = @GcBs;
tic; for i = 1:2000, h(1, 0); end; b = toc;
tic; for i = 1:2000, mlb.run(h, 1, 0); end
fprintf('One wrapped call staying in MATLAB: %.3f ms\n', (toc - b) / 2000 * 1000);
s = mlb.state(); had_java = s.java;
if had_java
    s.java = false; mlb.state(s);
    tic; for i = 1:50, mlb.call(id, 1, in); end
    fprintf('Same call without the open connection: %.2f ms\n', toc / 50 * 1000);
    s = mlb.state(); s.java = true; mlb.state(s);
end
fprintf('Open connection in use: %d\n', had_java);
bad = [bad, echo_types()];
for mb = [1 8 32 128 512]
    z = randn(1024, mb * 128);
    f1 = [tempname '.mat'];
    tic; save('-v6', f1, 'z'); a1 = toc; tic; q = load(f1); a2 = toc; delete(f1); clear q
    q = mlb.call('demo/echo', 1, {z});
    tic; q = mlb.call('demo/echo', 1, {z}); b1 = toc;
    fprintf('%4d MB to Python and back: %.0f ms (MATLAB alone saving and loading a MAT file: %.0f + %.0f ms), same %d\n', mb, b1 * 1000, a1 * 1000, a2 * 1000, isequal(q{1}, z));
    if ~isequal(q{1}, z), bad{end+1} = 'large array'; end %#ok<AGROW>
end
clear z q

bad = [bad, expect_error('silent frame', 'NeedsRandomInput', id, {zeros(5000, 1), fs, 100, 30})];
bad = [bad, expect_error('missing arguments', 'missing 3', id, {x})];
bad = [bad, expect_error('no port', 'no Python version', 'none/none', {x})];
if had_java
    s = mlb.state(); s.busy = true; mlb.state(s);
    s.to.write(uint8(sprintf('GET /?token=%s&call=none HTTP/1.1\r\n\r\n', s.token)));
    if ~isequal(one, mlb.call(id, 1, in)), bad{end+1} = 'reply of an interrupted call'; end
end
s = mlb.state();
g = dir(fullfile(s.home, 'service_*.txt'));
w = regexp(strtrim(fileread(fullfile(s.home, g(end).name))), '\s+', 'split');
if ispc, system(['taskkill /F /PID ' w{3} ' > nul']); else, system(['kill -9 ' w{3}]); end
pause(1);
bad = [bad, expect_error('service gone', 'stopped answering', id, in)];
if ~isequal(one, mlb.call(id, 1, in)), bad{end+1} = 'restart'; end

for k = 1:7
    q = p; y = x; w = fs;
    switch k
        case 2, y = y(end:-1:1) * 0.1;
        case 3, y = y(1:9000); q.F0searchLowerBound = 60; q.F0searchUpperBound = 400;
        case 4, randn('state', 4); y = y + 0.02 * randn(size(y)); %#ok<RAND>
        case 5, y = interp1((1:numel(y))', y, (1:0.8:numel(y))'); w = 16000;
        case 6, q.IFnumberOfHarmonicForInitialEstimate = 3; y = y(4000:14000);
        case 7, y(6000:7500) = 0;
    end
    c = fullfile(out, 'rec', num2str(k));
    home_to(c);
    set_all(F, 'record');
    addpath(fullfile(here, 'wrapped'));
    MulticueF0v14_quiet(y, w, q);
    rmpath(fullfile(here, 'wrapped'));
    own_movement(c, k, out);
end
if isempty(bad)
    fprintf('MATLAB side: all checks passed\n');
else
    fprintf('MATLAB side FAILED: %s\n', sprintf('%s; ', bad{:}));
    error('ci:failed', 'Some checks failed.');
end
end

function MulticueF0v14_quiet(y, w, q)
[a, b, c] = MulticueF0v14(y, w, q); %#ok<ASGLU>
end

function home_to(d)
s = mlb.state();
s.home = d; s.ids = {}; s.modes = {}; s.counts = [];
mlb.state(s);
end

function set_all(F, value)
for i = 1:numel(F), mlb.mode(['MulticueF0v14/' F{i}], value); end
end

function r = expect_error(name, text, id, in)
r = {['fault: ' name]};
try
    mlb.call(id, 1, in);
catch e
    if ~isempty(strfind(e.message, text)), r = {}; end %#ok<STREMP>
end
end

function own_movement(home, k, out)
for name = {'zsmoothmapB', 'zrefineF06m'}
    n = name{1};
    d = fullfile(home, 'recordings', ['MulticueF0v14.' n]);
    g = dir(fullfile(d, '*.mat'));
    for q = 1:numel(g)
        l = load(fullfile(d, g(q).name));
        f = str2func(n);
        p = cell(8, l.r.nargout);
        for s = 1:8
            randn('state', s); %#ok<RAND>
            a = l.r.args;
            for j = 1:numel(a)
                if isa(a{j}, 'double') && ~isscalar(a{j}), a{j} = a{j} .* (1 + eps * randn(size(a{j}))); end
            end
            [p{s, :}] = f(a{:});
        end
        save('-v6', fullfile(out, sprintf('noise_%d_%s_%s', k, n, g(q).name)), 'p');
    end
end
end
