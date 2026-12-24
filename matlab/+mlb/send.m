function msg = send(base)
%SEND Ask the service to handle one call and wait for its answer.
%   Uses one open connection through Java. Without Java, each call opens its own.
s = mlb.state();
if ~s.java
    msg = urlread(s.url, 'get', {'token', s.token, 'call', base}, s.wait{:});
    return
end
if s.busy && ~isempty(s.socket)
    s.socket.close();
    s.socket = [];
end
if isempty(s.socket)
    p = sscanf(s.url, 'http://127.0.0.1:%d/');
    s.socket = java.net.Socket('127.0.0.1', p);
    s.socket.setTcpNoDelay(true);
    s.to = s.socket.getOutputStream();
    s.from = java.io.BufferedReader(java.io.InputStreamReader(s.socket.getInputStream(), 'UTF-8'));
end
s.busy = true;
mlb.state(s);
s.to.write(uint8(sprintf('GET /?token=%s&call=%s HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n', s.token, urlencode(base))));
lines = 0;
while true
    h = s.from.readLine();
    if isnumeric(h)
        error('mlb:closed', 'connection closed');
    end
    h = char(h);
    if isempty(h)
        break
    end
    if strncmp(h, 'X-Lines:', 8)
        lines = str2double(h(9:end));
    end
end
msg = cell(1, lines);
for i = 1:lines
    msg{i} = [char(s.from.readLine()) sprintf('\n')];
end
msg = [msg{:}];
s.busy = false;
mlb.state(s);
end
