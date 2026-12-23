function out = call(id, n, in, expected)
%CALL Run a function in the Python service.
s = mlb.state();
if isempty(s.url)
    if (now - s.failed) * 1440 < 5
        error('mlb:start', 'The Python service failed to start less than 5 minutes ago. See the service logs in %s, or run "clear functions" to try again now.', s.home);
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
[r.args, big] = mlb.pack(in, [base '_in']);
if nargin > 3
    [r.expected, more] = mlb.pack(expected, [base '_expected']);
    big = big || more;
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
    error('mlb:python', 'Python error in %s:\n%s', id, msg);
end
if nargin > 3
    out = {};
    return
end
reply = [base '_out.mat'];
v = load(reply);
delete(reply);
out = mlb.unpack(v.out(:)', [base '_out']);
end
