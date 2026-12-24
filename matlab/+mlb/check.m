function high = check(v, where)
%CHECK Refuse values that cannot be sent to Python, and say which one. True if V holds text to encode.
high = false;
what = '';
switch class(v)
    case {'double', 'single', 'logical', 'char', 'int8', 'int16', 'int32', 'int64', 'uint8', 'uint16', 'uint32', 'uint64'}
        if islogical(v) && issparse(v)
            what = 'sparse logical';
            hint = 'Use double(x) and compare with zero on the other side.';
        elseif ischar(v)
            high = any(v(:) > 127) || (isempty(v) && ~isequal(size(v), [0 0]));
        end
    case 'cell'
        for k = 1:numel(v)
            high = mlb.check(v{k}, sprintf('%s{%d}', where, k)) || high;
        end
    case 'struct'
        f = fieldnames(v);
        if isempty(f)
            what = 'struct without fields';
            hint = 'Add a field or pass [].';
        end
        for i = 1:numel(v)
            for k = 1:numel(f)
                high = mlb.check(v(i).(f{k}), sprintf('%s.%s', where, f{k})) || high;
            end
        end
    otherwise
        what = class(v);
        hint = 'Keep this function in MATLAB, or pass plain arrays, text, cells or structs.';
        switch what
            case 'string', hint = 'Use char(x) or cellstr(x).';
            case 'table', hint = 'Use table2struct(t, ''ToScalar'', true).';
            case 'gpuArray', hint = 'Use gather(x).';
            case 'function_handle', hint = 'Cut the function where only data goes in and out.';
        end
end
if ~isempty(what)
    error('mlb:type', '%s is a %s, which cannot be sent to Python. %s', where, what, hint);
end
end
