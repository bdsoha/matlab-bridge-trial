function suite_straight(out)
%SUITE_STRAIGHT A real program: pitch analysis of legacy STRAIGHT, in every mode.
here = fullfile(fileparts(fileparts(fileparts(mfilename('fullpath')))), 'trial');
warning('off', 'all');
addpath(fullfile(here, 'pieces'));
old = fullfile(here, 'original', 'src');
F = {'zfirstac', 'zfirstacAll', 'zmultanalytFineCSPB', 'zsmoothmapB', 'zcombineRanking4', 'zrefineF06m'};
if exist('audioread', 'file')
    [x, fs] = audioread(fullfile(old, 'vaiueo2d.wav'));
else
    [x, fs] = wavread(fullfile(old, 'vaiueo2d.wav')); %#ok<DWVRD>
end
p = struct('DisplayPlots', 0);
python = has_python();
if python
    mlb.call('MulticueF0v14/zfirstac', 1, {x, fs, 100, 30});
else
    check('skipped: shadow and python modes need Python', true, '');
end
v = {'original', 'matlab'; 'wrapped', 'matlab'; 'wrapped', 'shadow'; 'wrapped', 'python'; 'wrapped_loop', 'python'; 'wrapped', 'matlab'; 'original', 'matlab'};
if ~python, v = v(strcmp(v(:, 2), 'matlab'), :); end
t = zeros(3, size(v, 1));
for r = 1:3
    for k = 1:size(v, 1)
        d = fullfile(here, v{k, 1});
        if strcmp(v{k, 1}, 'original'), d = old; end
        addpath(d);
        set_all(F, v{k, 2});
        randn('state', 1); %#ok<RAND>
        tic; [f{k}, u{k}, a{k}] = MulticueF0v14(x, fs, p); t(r, k) = toc; %#ok<AGROW>
        rmpath(d);
    end
end
base = median([t(:, 1); t(:, end)]);
for k = 1:size(v, 1)
    e = max(abs(f{k}(:) - f{1}(:)));
    same = isequal(u{k}, u{1});
    good = same && e < 1e-4 && (strcmp(v{k, 2}, 'python') || isequaln(a{k}, a{1}));
    check(sprintf('%s, mode %s', v{k, 1}, v{k, 2}), good, sprintf('%.3f %.3f %.3f s, %+.1f%%, pitch change %.1e Hz', t(:, k), 100 * (median(t(:, k)) / base - 1), e));
end

if python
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
    w = max(abs(sy{1}(:) - sy{2}(:))) / max(abs(sy{1}(:)));
    check('sound of the whole program', w < 1e-6, sprintf('change/largest %.1e', w));
    rmpath(old);
end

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
    fresh(c);
    set_all(F, 'record');
    addpath(fullfile(here, 'wrapped'));
    MulticueF0v14_quiet(y, w, q);
    rmpath(fullfile(here, 'wrapped'));
    own_movement(c, k, out);
end
warning('on', 'all');
end

function MulticueF0v14_quiet(y, w, q)
[a, b, c] = MulticueF0v14(y, w, q); %#ok<ASGLU>
end

function set_all(F, value)
for i = 1:numel(F), mlb.mode(['MulticueF0v14/' F{i}], value); end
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
