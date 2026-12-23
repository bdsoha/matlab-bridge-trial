function probe()
port = str2double(fileread(fullfile('out', 'port.txt')));
fprintf('PROBE %s %s java %d\n', version, computer, usejava('jvm'));
n = 300; msg = ['{"request":"/some/path/in.mat"}' char(10)];
try
    tic; c = tcpclient('127.0.0.1', port); a = toc;
    t = zeros(1, n);
    for i = 1:n, tic; write(c, uint8(msg)); while c.NumBytesAvailable < numel(msg) + 3, end; char(read(c, c.NumBytesAvailable)); t(i) = toc; end
    fprintf('PROBE tcpclient  open %.0f ms, median %.2f ms, slowest %.1f ms\n', a * 1e3, median(t) * 1e3, max(t) * 1e3); clear c
catch e, fprintf('PROBE tcpclient failed: %s\n', e.message); end
try
    tic; s = java.net.Socket('127.0.0.1', port); s.setTcpNoDelay(true); o = s.getOutputStream();
    r = java.io.BufferedReader(java.io.InputStreamReader(s.getInputStream())); a = toc;
    for i = 1:n, tic; o.write(uint8(msg)); o.flush(); char(r.readLine()); t(i) = toc; end
    fprintf('PROBE java       open %.0f ms, median %.2f ms, slowest %.1f ms\n', a * 1e3, median(t) * 1e3, max(t) * 1e3); s.close();
catch e, fprintf('PROBE java failed: %s\n', e.message); end
r = struct('id', 'a/b', 'nargout', 1); r.args = {randn(17500, 1), 22050, 100, 30}; f = [tempname '.mat'];
for i = 1:n, tic; save('-v6', f, 'r'); t(i) = toc; end, a = median(t);
for i = 1:n, tic; load(f); t(i) = toc; end
fprintf('PROBE save %.2f ms, load %.2f ms\n', a * 1e3, median(t) * 1e3);
x = r.args{1};
for i = 1:n, tic; h = fopen(f, 'w'); fwrite(h, x, 'double'); fclose(h); t(i) = toc; end, a = median(t);
for i = 1:n, tic; h = fopen(f); y = fread(h, inf, 'double=>double'); fclose(h); t(i) = toc; end
fprintf('PROBE fwrite %.2f ms, fread %.2f ms, same %d\n', a * 1e3, median(t) * 1e3, isequal(x, y));
delete(f);
end
