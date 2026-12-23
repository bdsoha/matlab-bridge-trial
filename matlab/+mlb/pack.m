function [c, any_big] = pack(c, base)
%PACK Write arrays of 1 MB or more to raw files, which Python reads faster and with less memory.
any_big = false;
for k = 1:numel(c)
    v = c{k};
    if ~(isnumeric(v) || islogical(v)) || issparse(v) || isobject(v) || numel(v) < 131072
        continue
    end
    w = whos('v');
    if w.bytes < 1e6
        continue
    end
    any_big = true;
    m = struct('mlb_raw', class(v), 'size', size(v), 'complex', ~isreal(v));
    f = fopen(sprintf('%s_%d.bin', base, k), 'w');
    if f < 0
        error('mlb:disk', 'Cannot write to %s.', base);
    end
    type = class(v);
    if islogical(v)
        type = 'uint8';
    end
    if isreal(v)
        n = fwrite(f, v, type);
    else
        n = fwrite(f, real(v), type);
        n = min(n, fwrite(f, imag(v), type));
    end
    fclose(f);
    if n < numel(v)
        error('mlb:disk', 'The disk is full: %s', base);
    end
    c{k} = m;
end
end
