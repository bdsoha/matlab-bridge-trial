function bad = echo_types()
%ECHO_TYPES Send values of every type to Python and back, small and large.
b = {randn(600, 300), complex(randn(500, 400), 1), single(randn(700, 500)), randn(1200, 1000) > 0, int16(randn(1000, 900) * 100), ...
    int64(ones(400, 400)), randn(40, 60, 80), zeros(0, 3), 'text', {1, 'a', [1 2; 3 4]}, struct('a', randn(500, 400)), sparse(eye(500)), true, 1 + 2i, int8([1 -2])};
bad = {};
for k = 1:numel(b)
    o = mlb.call('demo/echo', 1, b(k));
    if ~isequal(o{1}, b{k}) || ~strcmp(class(o{1}), class(b{k})), bad{end+1} = sprintf('echo %d (%s)', k, class(b{k})); end %#ok<AGROW>
end
o = mlb.call('demo/echo', numel(b), b);
if ~isequal(o, b), bad{end+1} = 'echo all'; end
end
