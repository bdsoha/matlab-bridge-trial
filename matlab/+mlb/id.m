function id = id(f)
%ID Name a function by file and function, because files reuse inner names.
if ischar(f)
    id = f;
    return
end
if iscell(f)
    s = functions(f{1});
else
    s = functions(f);
end
if isempty(s.function) || s.function(1) == '@'
    error('mlb:handle', 'mlb.run needs a named function, not an anonymous one.');
end
name = s.function;
k = find(name == '>' | name == '/', 1, 'last');
if ~isempty(k)
    name = name(k+1:end);
end
file = '';
if isfield(s, 'file')
    file = s.file;
    k = find(file == '/' | file == '\', 1, 'last');
    if ~isempty(k)
        file = file(k+1:end);
    end
    k = find(file == '.', 1, 'last');
    if ~isempty(k)
        file = file(1:k-1);
    end
end
if isempty(file) || strcmp(file, name)
    id = name;
else
    id = [file '/' name];
end
end
