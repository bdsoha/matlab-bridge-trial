function check(v, where)
%CHECK Refuse values that cannot be sent to Python, and say which one.
switch class(v)
    case {'double', 'single', 'logical', 'char', 'int8', 'int16', 'int32', 'int64', 'uint8', 'uint16', 'uint32', 'uint64'}
    case 'cell'
        for k = 1:numel(v)
            mlb.check(v{k}, sprintf('%s{%d}', where, k));
        end
    case 'struct'
        f = fieldnames(v);
        for i = 1:numel(v)
            for k = 1:numel(f)
                mlb.check(v(i).(f{k}), sprintf('%s.%s', where, f{k}));
            end
        end
    otherwise
        hint = 'Keep this function in MATLAB, or pass plain arrays, text, cells or structs.';
        switch class(v)
            case 'string', hint = 'Use char(x) or cellstr(x).';
            case 'table', hint = 'Use table2struct(t, ''ToScalar'', true).';
            case 'gpuArray', hint = 'Use gather(x).';
            case 'function_handle', hint = 'Cut the function where only data goes in and out.';
        end
        error('mlb:type', '%s is a %s, which cannot be sent to Python. %s', where, class(v), hint);
end
end
