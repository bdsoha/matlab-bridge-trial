function probe()
ports = sscanf(fileread(fullfile('out', 'ports.txt')), '%d');
names = {'1.0 buffered (as now)', '1.0 unbuffered', '1.1 unbuffered'};
fprintf('PROBE %s %s\n', version, computer);
q = {'token', repmat('a', 1, 32), 'request', '/some/path/in.mat', 'reply', '/some/path/out.mat'};
for k = 1:3
    u = sprintf('http://127.0.0.1:%d/', ports(k));
    for m = {'post', 'get'}
        for i = 1:4, tic; r = urlread(u, m{1}, q); t(i) = toc * 1000; end %#ok<AGROW>
        fprintf('PROBE %-22s urlread %-4s %7.1f %7.1f %7.1f %7.1f ms\n', names{k}, m{1}, t);
        if k == 1, fprintf('PROBE   %s\n', r); end
    end
    for i = 1:4, tic; webread(u); t(i) = toc * 1000; end
    fprintf('PROBE %-22s webread      %7.1f %7.1f %7.1f %7.1f ms\n', names{k}, t);
end
r = struct('x', randn(17500, 1)); f = [tempname '.mat'];
tic; for i = 1:20, save('-v6', f, 'r'); end; a = toc; tic; for i = 1:20, load(f); end
fprintf('PROBE save %.2f ms, load %.2f ms\n', a / 20 * 1000, toc / 20 * 1000);
delete(f);
end
