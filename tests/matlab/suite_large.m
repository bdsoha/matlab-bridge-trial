function suite_large(out)
%SUITE_LARGE Large arrays, very many elements, very many calls and long calls.
if ~has_python(), check('skipped: needs Python', true, ''); return, end
mlb.call('demo/echo', 1, {1});
for mb = [1 32 128 512 1024 2200]
    z = randn(1024, mb * 128);
    t = tic; q = mlb.call('demo/echo', 1, {z}); a = toc(t);
    check(sprintf('%d MB array', mb), isequal(q{1}, z), sprintf('%.2f s there and back', a));
    clear q z
end
z = zeros(2^31 + 8, 1, 'uint8'); z(end) = 7;
q = mlb.call('demo/echo', 1, {z});
check('more than 2^31 elements', isequal(size(q{1}), size(z)) && q{1}(end) == 7 && sum(q{1}(end-9:end)) == 7);
clear q z
z = complex(randn(4096, 4096), 1);
q = mlb.call('demo/echo', 1, {z});
check('256 MB complex array', isequal(q{1}, z));
clear q
s.big = zeros(1024, 260 * 1024); %#ok<STRNU>
expect_error('a struct above 1.9 GB is refused', 'more than 1.9 GB', @() mlb.call('demo/echo', 1, {s}));
clear s
n = 5000;
t = tic;
for i = 1:n
    q = mlb.call('demo/echo', 1, {i});
    if q{1} ~= i, break, end
end
a = toc(t);
check(sprintf('%d calls in a row', n), i == n && q{1} == n, sprintf('%.2f ms per call', a / n * 1000));
v = num2cell(randn(1, 300));
check('300 inputs and 300 outputs', isequal(mlb.call('demo/echo', 300, v), v));
c = repmat({struct('name', 'abc', 'value', 1)}, 5000, 1);
t = tic; q = mlb.call('demo/echo', 1, {c});
check('cell with 5000 structs', isequal(q{1}, c), sprintf('%.2f s', toc(t)));
t = tic; q = mlb.call('demo/sleep', 1, {30});
check('a call that takes 30 seconds', isequal(q{1}, 30), sprintf('%.1f s', toc(t)));
check('no data files left behind', isempty(dir(fullfile(out, 'large', 'io_*'))));
end
