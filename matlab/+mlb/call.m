function [out, changed] = call(id, n, in, names, expected)
%CALL Run a function in the Python service.
%   IN holds the inputs, then the values of the globals in NAMES.
%   OUT holds the outputs, then the values of the globals in CHANGED.
if nargin < 4
    names = {};
end
high = false;
for k = 1:numel(in)
    where = sprintf('Input %d of %s', k, id);
    if k > numel(in) - numel(names)
        where = sprintf('Global %s, used by %s,', names{k - numel(in) + numel(names)}, id);
    end
    high = mlb.check(in{k}, where) || high;
end
if high
    in = mlb.encode(in);
end
s = mlb.state();
if isempty(s.url)
    if (now - s.failed) * 1440 < 5
        error('mlb:start', 'The Python service failed to start less than 5 minutes ago. See the service logs in %s, or run mlb.reset to try again now.', s.home);
    end
    try
        s = mlb.start(s);
    catch e
        s.failed = now;
        mlb.state(s);
        rethrow(e);
    end
end
s.n = s.n + 1;
mlb.state(s);
base = sprintf('%s/io_%s_%d', s.home, s.session, s.n);
r = struct('id', id, 'nargout', n);
r.names = names;
[r.args, big] = mlb.pack(in, [base '_in']);
if nargin > 4
    [r.expected, more] = mlb.pack(mlb.encode(expected), [base '_expected']);
    big = big || more;
end
w = whos('r');
if w.bytes > 1.9e9
    delete([base '_*']);
    error('mlb:size', 'A struct or cell sent to %s holds more than 1.9 GB. Pass its large arrays as separate inputs.', id);
end
save('-v6', [base '_in.mat'], 'r');
try
    msg = mlb.send(base);
catch e
    s = mlb.state();
    s.url = '';
    s.socket = [];
    mlb.state(s);
    delete([base '_*']);
    error('mlb:connection', 'The Python service stopped answering (%s). The next call starts it again.', e.message);
end
if ~strncmp(msg, 'ok', 2)
    if big
        delete([base '_*']);
    end
    if strncmp(msg, 'raise', 5)
        part = regexp(strtrim(msg), '\n', 'split');
        text = sprintf('%s\n', part{3:end});
        error(struct('identifier', part{2}, 'message', text(1:end-1)));
    end
    error('mlb:python', 'Python error in %s:\n%s', id, msg);
end
out = {};
changed = {};
if nargin > 4
    return
end
reply = [base '_out.mat'];
v = load(reply);
delete(reply);
out = mlb.unpack(v.out(:)', [base '_out']);
changed = v.changed(:)';
if isfield(v, 'text') && any(v.text(:))
    out = mlb.decode(out);
end
end
