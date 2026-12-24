function out = record(id, f, n, in, names)
%RECORD Run the MATLAB code and save some calls: the first three, then fewer and fewer.
s = mlb.state();
k = strcmp(id, s.ids);
s.counts(k) = s.counts(k) + 1;
c = s.counts(k);
mlb.state(s);
wanted = c <= 3 || mod(log2(c), 1) == 0 || mod(c, 500) == 0;
if wanted
    before = mlb.getglobal(names);
end
out = cell(1, n);
[out{:}] = f(in{:});
if ~wanted
    return
end
try
    r = struct('id', id, 'nargout', n, 'call', c);
    r.names = names;
    r.args = [in, before];
    r.expected = [out, mlb.getglobal(names)];
    high = false;
    for i = 1:numel(r.args), high = mlb.check(r.args{i}, sprintf('Input %d', i)) || high; end
    for i = 1:numel(r.expected), high = mlb.check(r.expected{i}, sprintf('Output %d', i)) || high; end
    if high
        r.args = mlb.encode(r.args);
        r.expected = mlb.encode(r.expected);
    end
    w = whos('r');
    if w.bytes > 1.9e9
        error('mlb:size', 'Call %d is larger than 1.9 GB and was not recorded.', c);
    end
    d = fullfile(s.home, 'recordings', strrep(id, '/', '.'));
    if ~exist(d, 'dir')
        mkdir(d);
    end
    save('-v6', fullfile(d, sprintf('%07d.mat', c)), 'r');
catch e
    mlb.problem(id, e.message);
end
end
