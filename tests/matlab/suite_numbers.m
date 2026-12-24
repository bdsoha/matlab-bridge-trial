function suite_numbers(out)
%SUITE_NUMBERS The same calculation in MATLAB and in NumPy: how far apart are they?
%   Distance is counted in units in the last place (ulp). Names ending in _naive show a
%   NumPy habit that gives another answer; the same name without it uses mlcompat.
randn('state', 1); rand('state', 1); %#ok<RAND>
d.x = randn(1000, 1); d.y = randn(1000, 1); d.p = abs(d.x) + 0.01;
d.big = d.x * 1e300; d.tiny = d.x * 1e-310; d.mixed = [1e16; 1; -1e16; d.x];
d.large = rand(1000, 1) * 1e15; d.A = randn(60) + 10 * eye(60); d.b = randn(60, 1); d.H = hilb(8);
d.many = randn(1e6, 1); d.f = [0.5 1 0.25]; d.v = [3 1 NaN 2];
r = reference(d);
fingerprints(fullfile(out, 'fingerprint_numbers_inputs.txt'), d);
fingerprints(fullfile(out, 'fingerprint_numbers.txt'), r);
save('-v6', fullfile(out, 'numbers_reference.mat'), '-struct', 'r');
if has_python()
    q = mlb.call('demo/numbers', 1, {d}); q = q{1};
    names = fieldnames(q);
    f = fopen(fullfile(out, 'numbers.txt'), 'w');
    for k = 1:numel(names)
        n = names{k};
        naive = numel(n) > 6 && strcmp(n(end-5:end), '_naive');
        ref = n;
        if naive, ref = n(1:end-6); end
        [text, close] = distance(r.(ref), q.(n));
        fprintf(f, '%s\t%s\t%d\n', n, text, close);
        if naive
            fprintf('      %s  |  %s\n', n, text);
        else
            check(n, close, text);
        end
    end
    fclose(f);
    missing = setdiff(fieldnames(r), regexprep(names, '_naive$', ''));
    check('every calculation has a NumPy version', isempty(missing), sprintf('%s ', missing{:}));
else
    check('skipped: the comparison with NumPy needs Python', true, '');
end
end

function [text, close] = distance(a, b)
close = false;
if ~strcmp(class(a), class(b)), text = sprintf('type: MATLAB %s, NumPy %s', class(a), class(b)); return, end
if ~isequal(size(a), size(b)), text = sprintf('size: MATLAB [%s], NumPy [%s]', num2str(size(a)), num2str(size(b))); return, end
a = a(:); b = b(:);
if isempty(a), close = true; text = 'same (empty)'; return, end
odd = ~isfinite(a) | ~isfinite(b);
if ~isequalwithequalnans(a(odd), b(odd)) %#ok<DISEQN>
    k = find(odd & ~(a == b | (isnan(a) & isnan(b))), 1);
    if isempty(k), k = 1; end
    text = sprintf('element %d: MATLAB %s, NumPy %s', k, num2str(a(k)), num2str(b(k))); return
end
a = a(~odd); b = b(~odd);
if isempty(a) || isequal(a, b), close = true; text = 'same'; return, end
if isinteger(a) || islogical(a)
    k = find(a ~= b, 1);
    text = sprintf('element %d: MATLAB %s, NumPy %s', k, num2str(a(k)), num2str(b(k))); return
end
e = abs(a - b); u = max(e ./ eps(max(abs(a), realmin(class(a)))));
w = max(e) / max(abs(a));
close = w < 1e-6;
text = sprintf('worst %.3g ulp, error/largest %.1e', u, w);
end

function r = reference(d)
x = d.x; y = d.y; p = d.p; A = d.A;
r.sum = sum(x); r.sum_big = sum(d.big); r.sum_tiny = sum(d.tiny); r.sum_mixed = sum(d.mixed); r.sum_many = sum(d.many);
r.sum_single = sum(single(d.many)); r.cumsum = cumsum(x); r.prod = prod(1 + x * 1e-3); r.mean = mean(x); r.var = var(x);
r.std = std(x); r.norm = norm(x); r.norm_big = norm(d.big); r.dot = x' * y; r.median = median(x(1:10)); r.trapz = trapz(x);
r.matmul = A * A; r.solve = A \ d.b; r.solve_hilbert = d.H \ ones(8, 1); r.inv = inv(A); r.det = det(A / 10);
r.eig = eig(A + A'); r.svd = svd(A); r.expm = expm(A / 10); r.fft = fft(x); r.fft_pad = fft(x, 4096); r.ifft = real(ifft(fft(x)));
r.conv = conv(x, y); r.filter = filter(d.f, 1, x); r.filter_iir = filter(1, [1 -0.9], x);
r.exp = exp(x); r.expm1 = expm1(x * 1e-9); r.log = log(p); r.log1p = log1p(p * 1e-9); r.log2 = log2(p); r.log10 = log10(p);
r.sin = sin(x); r.sin_large = sin(d.large); r.cos_large = cos(d.large); r.tan = tan(x); r.atan2 = atan2(x, y); r.tanh = tanh(x);
r.sqrt = sqrt(p); r.power = p .^ x; r.cube = x .^ 3; r.gamma = gamma(p); r.erf = erf(x); r.hypot = hypot(d.big, d.big);
r.tiny_times = d.tiny * 3; r.polyfit = polyfit(x, y, 3); r.polyval = polyval([1 -2 3 4], x);
r.interp1 = interp1(1:1000, x, (1:0.37:999)'); r.linspace = linspace(0, 1, 7); r.colon = 0:0.1:1; r.flint = 2^53 + 1; r.overflow = realmax * 2;
r.round_half = round([-2.5 -1.5 -0.5 0.5 1.5 2.5]);
r.mod = mod([-7 7 -7 5.5 5 -1], [3 -3 -3 0 Inf Inf]); r.mod_tenth = mod([0.3 1 -0.3], 0.1);
r.rem = rem([-7 7 -7 5.5 5 -1], [3 -3 -3 0 Inf Inf]);
r.max_nan = max(d.v); r.sort_nan = sort(d.v); [~, r.sort_ties] = sort([1 2 1 2 1], 'descend');
r.std_single = std(5); r.sum_empty = sum([]); r.mean_empty = mean([]); r.max_empty = max([]);
r.sqrt_negative = sqrt([-1 4]); r.log_negative = log([-1 1]); r.root_negative = (-8) ^ (1/3); r.zero_powers = [0^0 Inf^0 NaN^0];
r.nan_powers = [1^NaN NaN^1];
r.int_round = int32([2.5 3.5 -2.5 0.49]); r.int_limits = int32([3e9 -3e9 NaN Inf]); r.int_add = int8(100) + int8(100);
r.int_divide = int32([7 -7 1 5]) / int32(2); r.uint_subtract = uint8(3) - uint8(5); r.int_scale = int32(10) * 2.65;
r.int_sum = sum(int8([100 100])); r.single_double = single(1) / 3 * 0.1; r.int_from_large = int64(2^53) + int64(1);
r.logical_sum = sum([true true false]); r.logical_add = true + true; r.reshape = reshape(1:6, 2, 3); r.flatten = reshape([1 2; 3 4], [], 1);
r.find = find([0 1 0 1]); [~, r.unique] = unique([3 1 3 2 1]); r.diff = diff(x); r.kron = kron([1 2], [1; 3]); r.cross = cross([1 2 3], [4 5 6]);
r.bitshift = bitshift(uint8(200), 1); r.char_add = 'a' + 1; r.floor_divide = floor(-7 / 2); r.fix = fix([-2.7 2.7]);
end
