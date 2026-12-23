function c = unpack(c, base)
%UNPACK Read back arrays that Python wrote to raw files.
for k = 1:numel(c)
    m = c{k};
    if ~isstruct(m) || ~isfield(m, 'mlb_raw')
        continue
    end
    type = m.mlb_raw;
    if strcmp(type, 'logical')
        type = 'uint8';
    end
    name = sprintf('%s_%d.bin', base, k);
    f = fopen(name);
    v = fread(f, double(prod(m.size)), [type '=>' type]);
    if m.complex
        v = complex(v, fread(f, double(prod(m.size)), [type '=>' type]));
    end
    fclose(f);
    delete(name);
    if strcmp(m.mlb_raw, 'logical')
        v = logical(v);
    end
    c{k} = reshape(v, double(m.size));
end
end
