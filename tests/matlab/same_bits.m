function [ok, why] = same_bits(a, b)
%SAME_BITS True when two values have the same class, size and exact bits.
why = '';
if ~strcmp(class(a), class(b)), why = sprintf('class %s became %s', class(a), class(b)); end
if isempty(why) && ~isequal(size(a), size(b)), why = sprintf('size [%s] became [%s]', num2str(size(a)), num2str(size(b))); end
if isempty(why) && issparse(a) ~= issparse(b), why = 'sparse or full changed'; end
ok = isempty(why);
if ~ok, return, end
switch class(a)
    case 'cell'
        for k = 1:numel(a)
            [ok, why] = same_bits(a{k}, b{k});
            if ~ok, why = sprintf('{%d}: %s', k, why); return, end
        end
    case 'struct'
        f = fieldnames(a);
        if ~isequal(f, fieldnames(b)), ok = false; why = 'field names or their order changed'; return, end
        for i = 1:numel(a)
            for k = 1:numel(f)
                [ok, why] = same_bits(a(i).(f{k}), b(i).(f{k}));
                if ~ok, why = sprintf('(%d).%s: %s', i, f{k}, why); return, end
            end
        end
    case {'double', 'single'}
        if isreal(a) ~= isreal(b), ok = false; why = 'real or complex changed'; return, end
        t = 'uint64';
        if isa(a, 'single'), t = 'uint32'; end
        a = full(a(:)); b = full(b(:));
        ok = isequal(typecast(real(a), t), typecast(real(b), t)) && isequal(typecast(imag(a), t), typecast(imag(b), t));
        if ~ok, why = 'values changed'; end
    otherwise
        ok = isequal(a, b);
        if ~ok, why = 'values changed'; end
end
end
