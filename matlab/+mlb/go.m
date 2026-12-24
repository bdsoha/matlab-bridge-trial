function out = go(c, in, n)
%GO Run the function held in the cell C in MATLAB, in Python, or both, depending on its mode.
%   The handle travels in a cell: MATLAB R2023b and newer slow a function down for every different handle given to it directly.
s = mlb.state();
f = c{1};
out = cell(1, n);
k = [];
if ~isempty(s.ids)
    if ~isa(s.lookup, 'containers.Map')
        s = mlb.index(s);
    end
    name = func2str(f);
    j = find(name == '/' | name == '>', 1, 'last');
    if ~isempty(j)
        name = name(j+1:end);
    end
    if isKey(s.lookup, name)
        id = mlb.id(c);
        at = s.lookup(name);
        k = at(strcmp(id, s.ids(at)));
    end
end
if isempty(k)
    [out{:}] = f(in{:});
    return
end
g = s.globals{k};
switch s.modes{k}
    case 'record'
        out = mlb.record(id, c, n, in, g, k);
    case 'shadow'
        before = mlb.getglobal(g);
        [out{:}] = f(in{:});
        try
            mlb.call(id, n, [in, before], g, [out, mlb.getglobal(g)]);
        catch e
            mlb.problem(id, e.message);
        end
    case 'python'
        try
            [got, changed] = mlb.call(id, n, [in, mlb.getglobal(g)], g);
        catch e
            if ~strcmp(e.identifier, 'mlb:type')
                rethrow(e);
            end
            [out{:}] = f(in{:});
            mlb.problem(id, e.message);
            s = mlb.state();
            if ~any(strcmp(id, s.warned))
                s.warned{end+1} = id;
                mlb.state(s);
                warning('mlb:fallback', '%s ran in MATLAB, not in Python: %s', id, e.message);
            end
            return
        end
        own = numel(got) - numel(changed);
        mlb.setglobal(changed, got(own+1:end));
        out = got(1:own);
    otherwise
        [out{:}] = f(in{:});
end
end
