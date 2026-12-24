function suite_copy(out)
%SUITE_COPY Time each way of moving one large array between MATLAB and Python, one stage at a time.
%   Every time goes to out/copy.txt, to compare releases and systems. Each stage runs twice; the faster run counts.
%   tcpclient is timed where it works: it needs Java on older releases.
home = fullfile(out, 'copy');
python = has_python();
if python
    mlb.call('demo/echo', 1, {1});
    port = mlb.call('demo/byte_server', 1, {});
else
    check('skipped: moving data to and from Python needs Python', true, '');
end
places = {home};
if exist('/dev/shm', 'dir'), places{2} = '/dev/shm'; end
log = fopen(fullfile(out, 'copy.txt'), 'w');
for mb = [1 16 256]
    z = randn(1024, mb * 128);
    n = numel(z);
    t = struct();
    mat = fullfile(home, 'copy.mat');
    t.matlab_save_v6 = best(@put_mat, mat, z);
    [t.matlab_load_v6, q] = best(@get_mat, mat);
    bad = {};
    bad = unless(bad, 'load', isequal(q, z));
    for k = 1:numel(places)
        tag = '';
        if k > 1, tag = '_shm'; end
        raw = fullfile(places{k}, sprintf('mlb_copy_%d.bin', feature('getpid')));
        t.(['matlab_fwrite' tag]) = best(@put_raw, raw, z);
        [t.(['matlab_fread' tag]), q] = best(@get_raw, raw, n);
        bad = unless(bad, ['fread' tag], isequal(q, z(:)));
        t.(['matlab_map_write' tag]) = best(@put_map, raw, -z);
        [t.(['matlab_map_read' tag]), q] = best(@get_map, raw, size(z));
        bad = unless(bad, ['map read' tag], isequal(q, -z));
        t.(['matlab_map_read_part' tag]) = best(@get_map_part, raw, size(z));
        if python
            [s, p] = best(@call_once, 'demo/copy_probe', {mat, raw, size(z)}); %#ok<ASGLU>
            if isstruct(p)
                f = fieldnames(p);
                for i = 1:numel(f)
                    t.(['python_' f{i} tag]) = p.(f{i});
                end
            else
                bad = unless(bad, ['python probe' tag], false);
            end
        end
        delete(raw);
    end
    delete(mat);
    t.matlab_sum = best(@total, z);
    if usejava('jvm')
        t.matlab_md5 = best(@md5, z);
        if python
            [t.socket_put, q] = best(@put_socket, port{1}, z);
            bad = unless(bad, 'socket put', isequal(size(q), [1 1]) && abs(q - sum(z(:))) < 1e-6);
            [t.socket_get, q] = best(@get_socket, port{1}, n);
            bad = unless(bad, 'socket get', isequal(q, (0:n - 1)'));
        end
    end
    if python
        if exist('tcpclient', 'file')
            [t.tcpclient_put, q] = best(@put_client, port{1}, z);
            bad = unless(bad, sprintf('tcpclient put (%.17g against %.17g)', q, sum(z(:))), isnan(t.tcpclient_put) || (isequal(size(q), [1 1]) && abs(q - sum(z(:))) < 1e-6));
            [t.tcpclient_get, q] = best(@get_client, port{1}, n);
            bad = unless(bad, sprintf('tcpclient get (%d of %d values)', numel(q), n), isnan(t.tcpclient_get) || isequal(q(:), (0:n - 1)'));
        end
        t.call_small = best(@call_once, 'demo/echo', {1});
        [t.call_in, q] = best(@call_once, 'demo/total', {z});
        bad = unless(bad, 'call in', isequal(size(q), [1 1]) && abs(q - sum(z(:))) < 1e-6);
        [t.call_both, q] = best(@call_once, 'demo/echo', {z});
        bad = unless(bad, 'call there and back', isequal(q, z));
        clear q
    end
    names = fieldnames(t);
    failed = {};
    for i = 1:numel(names)
        fprintf(log, '%d\t%s\t%.6f\n', mb, names{i}, t.(names{i}));
        if isnan(t.(names{i})) && isempty(strfind(names{i}, 'tcpclient')), failed{end + 1} = names{i}; end %#ok<AGROW,STREMP>
    end
    if python
        check(sprintf('%d MB: every way moves the data intact', mb), isempty(bad) && isempty(failed), sprintf( ...
            'ms: fwrite %.1f, fread %.1f, map write %.1f, map read %.1f, call in %.1f, call there and back %.1f, small call %.1f; failed: %s; wrong data: %s', ...
            1000 * [t.matlab_fwrite, t.matlab_fread, t.matlab_map_write, t.matlab_map_read, t.call_in, t.call_both, t.call_small], sprintf('%s ', failed{:}), sprintf('%s, ', bad{:})));
    else
        check(sprintf('%d MB: every way moves the data intact', mb), isempty(bad) && isempty(failed), sprintf( ...
            'ms: fwrite %.1f, fread %.1f, map write %.1f, map read %.1f; failed: %s; wrong data: %s', ...
            1000 * [t.matlab_fwrite, t.matlab_fread, t.matlab_map_write, t.matlab_map_read], sprintf('%s ', failed{:}), sprintf('%s, ', bad{:})));
    end
end
if python
    t = struct();
    if usejava('jvm')
        t.ping_socket = best(@ping_socket, port{1}, 200) / 200;
    end
    if exist('tcpclient', 'file')
        t.ping_tcpclient = best(@ping_client, port{1}, 200) / 200;
    end
    t.ping_call = best(@ping_call, 200) / 200;
    setenv('MLB_CONNECTION', 'url');
    mlb.reset();
    fresh(home);
    mlb.call('demo/echo', 1, {1});
    t.ping_call_url = best(@ping_call, 200) / 200;
    setenv('MLB_CONNECTION', '');
    mlb.reset();
    names = fieldnames(t);
    note = '';
    for i = 1:numel(names)
        fprintf(log, '0\t%s\t%.6f\n', names{i}, t.(names{i}));
        note = [note sprintf('%s %.3f, ', names{i}, 1000 * t.(names{i}))]; %#ok<AGROW>
    end
    check('ms for one small exchange, by kind of connection', ~isnan(t.ping_call) && ~isnan(t.ping_call_url), ...
        sprintf('%sJava %d (%s)', note, usejava('jvm'), regexprep(version('-java'), '\s+', ' ')));
end
fclose(log);
end

function q = ping_socket(port, count)
s = java.net.Socket('127.0.0.1', port);
s.setTcpNoDelay(true);
to = s.getOutputStream();
from = s.getInputStream();
ask = uint8(sprintf('get 8\n'));
q = 0;
for k = 1:count
    to.write(ask);
    for i = 1:8
        q = q + from.read();
    end
end
s.close();
end

function q = ping_client(port, count)
c = tcpclient('127.0.0.1', port);
ask = uint8(sprintf('get 8\n'));
q = 0;
for k = 1:count
    write(c, ask);
    q = q + read(c, 1, 'double');
end
clear c
end

function q = ping_call(count)
for k = 1:count
    q = mlb.call('demo/echo', 1, {k});
end
q = q{1};
end

function q = put_client(port, z)
c = tcpclient('127.0.0.1', port, 'Timeout', 60);
write(c, uint8(sprintf('put %d\n', 8 * numel(z))));
write(c, z(:)');
line = '';
while isempty(line) || line(end) ~= 10
    line = [line char(read(c, 1, 'uint8'))]; %#ok<AGROW>
end
q = str2double(line);
clear c
end

function q = get_client(port, n)
c = tcpclient('127.0.0.1', port, 'Timeout', 60);
write(c, uint8(sprintf('get %d\n', 8 * n)));
q = read(c, n, 'double');
clear c
end

function bad = unless(bad, name, fine)
if ~fine
    bad{end + 1} = name;
end
end

function [s, q] = best(f, varargin)
s = Inf;
q = [];
for k = 1:2
    try
        t = tic; q = f(varargin{:}); s = min(s, toc(t));
    catch e
        fprintf('      %s failed: %s\n', func2str(f), regexprep(e.message, '\s+', ' '));
        s = NaN;
        q = [];
        return
    end
end
end

function q = put_mat(mat, z) %#ok<INUSD>
save('-v6', mat, 'z');
q = 0;
end

function q = get_mat(mat)
q = load(mat);
q = q.z;
end

function q = put_raw(name, z)
f = fopen(name, 'w');
q = fwrite(f, z, 'double');
fclose(f);
end

function q = get_raw(name, n)
f = fopen(name);
q = fread(f, n, 'double=>double');
fclose(f);
end

function q = put_map(name, z)
m = memmapfile(name, 'Format', {'double', size(z), 'x'}, 'Writable', true);
m.Data.x = z;
q = 0;
end

function q = get_map(name, sz)
m = memmapfile(name, 'Format', {'double', sz, 'x'});
q = m.Data.x;
end

function q = get_map_part(name, sz)
m = memmapfile(name, 'Format', {'double', sz, 'x'});
q = m.Data.x(1:1000);
end

function q = total(z)
q = sum(z(:));
end

function q = md5(z)
d = java.security.MessageDigest.getInstance('MD5');
step = 2^20;
for a = 1:step:numel(z)
    d.update(typecast(z(a:min(end, a + step - 1)), 'int8'));
end
q = d.digest();
end

function q = put_socket(port, z)
s = java.net.Socket('127.0.0.1', port);
s.setTcpNoDelay(true);
to = s.getOutputStream();
from = java.io.BufferedReader(java.io.InputStreamReader(s.getInputStream()));
to.write(uint8(sprintf('put %d\n', 8 * numel(z))));
step = 2^20;
for a = 1:step:numel(z)
    to.write(typecast(z(a:min(end, a + step - 1)), 'int8'));
end
to.flush();
q = str2double(char(from.readLine()));
s.close();
end

function q = get_socket(port, n)
s = java.net.Socket('127.0.0.1', port);
s.setTcpNoDelay(true);
to = s.getOutputStream();
to.write(uint8(sprintf('get %d\n', 8 * n)));
to.flush();
ch = java.nio.channels.Channels.newChannel(s.getInputStream());
step = 2^20;
buf = java.nio.ByteBuffer.allocate(8 * step);
q = zeros(n, 1);
for a = 1:step:n
    b = min(n, a + step - 1);
    buf.clear();
    buf.limit(8 * (b - a + 1));
    while buf.hasRemaining()
        if ch.read(buf) < 0
            error('copy:closed', 'The connection closed after %d of %d values.', a - 1, n);
        end
    end
    bytes = buf.array();
    q(a:b) = typecast(bytes(1:8 * (b - a + 1)), 'double');
end
s.close();
end

function q = call_once(id, in)
q = mlb.call(id, 1, in);
q = q{1};
end
