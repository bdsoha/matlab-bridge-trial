function v = encode(v)
%ENCODE Replace text outside ASCII and empty text that is not 0x0 by UTF-16 codes, and a struct without fields by its size.
if ischar(v)
    if any(v(:) > 127) || (isempty(v) && ~isequal(size(v), [0 0]))
        v = struct('mlb_text', uint16(v));
    end
elseif iscell(v)
    for k = 1:numel(v)
        v{k} = mlb.encode(v{k});
    end
elseif isstruct(v)
    f = fieldnames(v);
    if isempty(f)
        v = struct('mlb_struct', size(v));
        return
    end
    for i = 1:numel(v)
        for k = 1:numel(f)
            v(i).(f{k}) = mlb.encode(v(i).(f{k}));
        end
    end
end
end
