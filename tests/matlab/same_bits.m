function [ok, why] = same_bits(a, b, varargin)
%SAME_BITS True when two values have the same class, size and exact bits.
%   same_bits(a, b, 'any NaN') accepts every kind of NaN for another.
why = '';
if ~strcmp(class(a), class(b)), why = sprintf('class %s became %s', class(a), class(b)); end
if isempty(why) && ~isequal(size(a), size(b)), why = sprintf('size [%s] became [%s]', num2str(size(a)), num2str(size(b))); end
if isempty(why) && issparse(a) ~= issparse(b), why = 'sparse or full changed'; end
ok = isempty(why);
if ~ok, return, end
switch class(a)
    case 'cell'
        for k = 1:numel(a)
            [ok, why] = same_bits(a{k}, b{k}, varargin{:});
            if ~ok, why = sprintf('{%d}: %s', k, why); return, end
        end
    case 'struct'
        f = fieldnames(a);
        if ~isequal(f, fieldnames(b)), ok = false; why = 'field names or their order changed'; return, end
        for i = 1:numel(a)
            for k = 1:numel(f)
                [ok, why] = same_bits(a(i).(f{k}), b(i).(f{k}), varargin{:});
                if ~ok, why = sprintf('(%d).%s: %s', i, f{k}, why); return, end
            end
        end
    case {'double', 'single'}
        if isreal(a) ~= isreal(b), ok = false; why = 'real or complex changed'; return, end
        t = 'uint64';
        if isa(a, 'single'), t = 'uint32'; end
        a = full(a(:)); b = full(b(:));
        ra = real(a); ia = imag(a); rb = real(b); ib = imag(b);
        if nargin > 2
            ra(isnan(ra)) = NaN; ia(isnan(ia)) = NaN; rb(isnan(rb)) = NaN; ib(isnan(ib)) = NaN;
        end
        ok = isequal(typecast(ra, t), typecast(rb, t)) && isequal(typecast(ia, t), typecast(ib, t));
        if ~ok, why = 'values changed'; end
    otherwise
        ok = isequal(a, b);
        if ~ok, why = 'values changed'; end
end
end
