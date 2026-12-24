function text = fingerprint(v)
%FINGERPRINT A short text that changes when any bit of a value changes. Every NaN counts as the same NaN.
b = bytes(v);
n = numel(b);
w = mod((0:n - 1)', 65521) + 1;
text = sprintf('%d:%08x%08x', n, mod(sum(b), 4294967291), mod(sum(b .* w), 4294967291));
end

function b = bytes(v)
head = [double(class(v)), size(v)]';
if iscell(v)
    parts = cell(numel(v), 1);
    for k = 1:numel(v)
        parts{k} = bytes(v{k});
    end
    b = [head; vertcat(parts{:})];
elseif isstruct(v)
    f = fieldnames(v);
    parts = cell(numel(v), numel(f));
    for i = 1:numel(v)
        for k = 1:numel(f)
            parts{i, k} = [double(f{k})'; bytes(v(i).(f{k}))];
        end
    end
    b = [head; vertcat(parts{:})];
elseif ischar(v) || islogical(v)
    b = [head; double(full(v(:)))];
elseif isnumeric(v)
    v = full(v(:));
    head(end + 1) = isreal(v);
    if ~isreal(v)
        v = [real(v); imag(v)];
    end
    if isfloat(v)
        v(isnan(v)) = NaN;
    end
    v = double(typecast(v, 'uint8'));
    b = [head; v(:)];
else
    b = head;
end
end
