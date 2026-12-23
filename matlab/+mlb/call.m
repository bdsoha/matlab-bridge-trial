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
r.args = in;
if nargin > 3
    r.expected = expected;
end
request = [base '_in.mat'];
reply = [base '_out.mat'];
save('-v6', request, 'r');
try
    msg = urlread(s.url, 'post', {'token', s.token, 'request', request, 'reply', reply});
catch e
    s.url = '';
    mlb.state(s);
    if exist(request, 'file'), delete(request); end
    error('mlb:connection', 'The Python service stopped answering (%s). The next call starts it again.', e.message);
end
if ~strncmp(msg, 'ok', 2)
    error('mlb:python', 'Python error in %s:\n%s', id, msg);
end
if nargin > 3
    out = {};
    return
end
v = load(reply);
delete(reply);
out = v.out(:)';
end
