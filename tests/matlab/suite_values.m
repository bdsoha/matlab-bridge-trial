function suite_values(out) %#ok<INUSD>
%SUITE_VALUES Every kind of value goes to Python and comes back with the same bits.
if has_python()
    v = {};
    for c = {'int8', 'int16', 'int32', 'int64', 'uint8', 'uint16', 'uint32', 'uint64'}
        t = c{1};
        v(end+1, :) = {[t ' limits'], [intmin(t) intmax(t) 0 1]}; %#ok<AGROW>
        v(end+1, :) = {[t ' large array'], repmat(cast([0 1; 100 127], t), 1100, 500)}; %#ok<AGROW>
    end
    odd = [0 -0 realmin realmax eps NaN Inf -Inf 2^-1074 -2^-1074 2^53 2^53+2 pi 1e300 1e-300];
    v = [v; {
        'double, special numbers', odd
        'double, special numbers, large', repmat(odd, 10000, 1)
        'double scalar', 0.1
        'double column', (1:5)'
        'double, all exponents', 2 .^ (-1074:1023)
        'integers above 2^53', int64(9007199254740993) + int64(0:3)
        'uint64 above 2^63', intmax('uint64') - uint64(0:3)
        'single, special numbers', single([0 -0 NaN Inf -Inf])
        'single, smallest and largest', [realmin('single') realmax('single') single(2^-149)]
        'single, large', single(randn(700, 500))
        '3-D', reshape(1:24, 2, 3, 4)
        '3-D, large', randn(40, 60, 80)
        '5-D', randn(2, 3, 1, 2, 2)
        'complex', [1+2i, 3-4i; NaN+1i, complex(1, Inf)]
        'complex with zero imaginary part', complex([1 2], 0)
        'complex, large', complex(randn(500, 400), randn(500, 400))
        'complex single, large', complex(single(randn(500, 400)), single(1))
        'logical scalar', true
        'logical', [true false; false true]
        'logical, large', randn(1200, 1000) > 0
        'empty 0x0', []
        'empty 0x3', zeros(0, 3)
        'empty 3x0x2', zeros(3, 0, 2)
        'empty int8', zeros(0, 2, 'int8')
        'empty logical', false(1, 0)
        'just below 1 MB', randn(124999, 1)
        'just above 1 MB', randn(131073, 1)
        'text', 'hello'
        'text with end spaces', '  a  '
        'text with line breaks', sprintf('a\nb\tc')
        'text in Hebrew and accents', char([1513 1500 1493 1501 32 233 8364])
        'text with an emoji', char([55357 56832])
        'text, two rows', ['ab '; 'cde']
        'text column', ['a'; 'b'; 'c']
        'empty text', ''
        'empty text 1x0', char(zeros(1, 0))
        'text, two rows, Hebrew', [char([1513 1500 1493]); 'abc']
        'cell of Hebrew texts', {char([1513 1500 1493 1501]), char([1488 32 233])}
        'struct with Hebrew text in a nested cell', struct('a', {{1, {char([1513 1500 1493 1501])}}})
        'cell row', {1, 'a', [1 2; 3 4]}
        'cell column', {1; 'a'}
        'cell matrix', {1, 'a'; [], {2, 'b'}}
        'empty cell', {}
        'empty cell 1x0', cell(1, 0)
        'struct', struct('a', 1, 'b', 'text')
        'struct, nested', struct('a', struct('b', struct('c', {{1, true, 1+2i}})))
        'struct array', struct('a', {1, 'x', []})
        'struct array, column', struct('a', {1; 2; 3})
        'struct array, empty', struct('a', {})
        'struct without fields', struct()
        'struct without fields, 2x3', repmat(struct(), 2, 3)
        'struct without fields, 0x0', struct([])
        'struct without fields inside a struct', struct('a', struct(), 'b', {{struct(), 1}})
        'struct, long field name', struct(repmat('a', 1, 63), 1)
        'struct with a large array', struct('a', randn(500, 400), 'n', 3)
        'struct field order', struct('z', 1, 'a', 2, 'M', 3)
        'sparse', sparse([1 3], [2 4], [0.1 -5], 6, 7)
        'sparse, all zero', sparse(5, 5)
        'sparse, complex', sparse([1 2], [1 2], [1+2i 3])
        'sparse, large', sprandn(5000, 5000, 0.01)}];
    for k = 1:size(v, 1)
        try
            r = mlb.call('demo/echo', 1, v(k, 2));
            [ok, why] = same_bits(v{k, 2}, r{1});
        catch e
            ok = false; why = e.message;
        end
        check(v{k, 1}, ok, why);
    end
    try
        r = mlb.call('demo/echo', size(v, 1), v(:, 2)');
        check('all of them in one call', numel(r) == size(v, 1));
    catch e
        check('all of them in one call', false, e.message);
    end
else
    check('skipped: sending values needs Python', true, '');
end
refuse('function handle', @sin);
refuse('sparse logical', sparse([true false; false true]));
refuse('containers.Map', containers.Map());
refuse('function handle inside a struct', struct('f', {{1, @cos}}));
if exist('string', 'builtin') || exist('string', 'file') %#ok<EXIST>
    refuse('string', feval('string', 'abc'));
    refuse('table', feval('table', [1; 2]));
    refuse('datetime', feval('datetime', 2020, 1, 1));
end
end

function refuse(name, v)
expect_error(['refused: ' name], 'cannot be sent to Python', @() mlb.call('demo/echo', 1, {1, v}));
end
