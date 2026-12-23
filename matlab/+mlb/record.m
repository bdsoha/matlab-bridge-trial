function out = record(id, f, n, in)
%RECORD Run the MATLAB code and save some calls: the first three, then fewer and fewer.
s = mlb.state();
k = strcmp(id, s.ids);
s.counts(k) = s.counts(k) + 1;
c = s.counts(k);
mlb.state(s);
out = cell(1, n);
[out{:}] = f(in{:});
if c <= 3 || mod(log2(c), 1) == 0 || mod(c, 500) == 0
    try
        d = fullfile(s.home, 'recordings', strrep(id, '/', '.'));
        if ~exist(d, 'dir')
            mkdir(d);
        end
        r = struct('id', id, 'nargout', n, 'call', c); %#ok<NASGU>
        r.args = in;
        r.expected = out;
        save('-v6', fullfile(d, sprintf('%07d.mat', c)), 'r');
    catch e
        mlb.problem(id, e.message);
    end
end
end
