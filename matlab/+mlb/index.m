function s = index(s)
%INDEX Build the table from a function's name to the listed functions with that name.
s.lookup = containers.Map('KeyType', 'char', 'ValueType', 'any');
for k = 1:numel(s.ids)
    name = s.ids{k};
    j = find(name == '/', 1, 'last');
    if ~isempty(j)
        name = name(j+1:end);
    end
    if isKey(s.lookup, name)
        s.lookup(name) = [s.lookup(name) k];
    else
        s.lookup(name) = k;
    end
end
mlb.state(s);
end
