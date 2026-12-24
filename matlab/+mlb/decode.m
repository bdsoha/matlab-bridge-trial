function v = decode(v)
%DECODE Turn UTF-16 codes from mlb.encode or Python back into text, and a size back into a struct without fields.
if iscell(v)
    for k = 1:numel(v)
        v{k} = mlb.decode(v{k});
    end
elseif isstruct(v)
    f = fieldnames(v);
    if numel(v) == 1 && isequal(f, {'mlb_text'})
        v = char(v.mlb_text);
        return
    end
    if numel(v) == 1 && isequal(f, {'mlb_struct'})
        v = repmat(struct(), double(v.mlb_struct));
        return
    end
    for i = 1:numel(v)
        for k = 1:numel(f)
            v(i).(f{k}) = mlb.decode(v(i).(f{k}));
        end
    end
end
end
