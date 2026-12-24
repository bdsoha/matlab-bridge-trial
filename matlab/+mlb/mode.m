function mode(name, value)
%MODE Set how a function runs: 'matlab', 'record', 'shadow' or 'python'.
%   mlb.mode('file/function', 'python')
%   mlb.mode({'file/one', 'file/two'}, 'shadow')
if ~any(strcmp(value, {'matlab', 'record', 'shadow', 'python'}))
    error('mlb:mode', 'Mode must be matlab, record, shadow or python, not %s.', value);
end
mlb.setting(name, 'modes', value);
end
