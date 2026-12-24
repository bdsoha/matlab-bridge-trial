function varargout = run(f, varargin)
%RUN Call a function in MATLAB, in Python, or both, depending on its mode.
%   [y1, y2] = mlb.run(@fn, x1, x2)
s = mlb.state();
id = mlb.id(f);
k = strcmp(id, s.ids);
varargout = cell(1, nargout);
if ~any(k)
    [varargout{:}] = f(varargin{:});
    return
end
g = s.globals{k};
switch s.modes{k}
    case 'record'
        varargout = mlb.record(id, f, nargout, varargin, g);
    case 'shadow'
        before = mlb.getglobal(g);
        [varargout{:}] = f(varargin{:});
        try
            mlb.call(id, nargout, [varargin, before], g, [varargout, mlb.getglobal(g)]);
        catch e
            mlb.problem(id, e.message);
        end
    case 'python'
        try
            [out, changed] = mlb.call(id, nargout, [varargin, mlb.getglobal(g)], g);
        catch e
            if ~strcmp(e.identifier, 'mlb:type')
                rethrow(e);
            end
            [varargout{:}] = f(varargin{:});
            mlb.problem(id, e.message);
            s = mlb.state();
            if ~any(strcmp(id, s.warned))
                s.warned{end+1} = id;
                mlb.state(s);
                warning('mlb:fallback', '%s ran in MATLAB, not in Python: %s', id, e.message);
            end
            return
        end
        n = numel(out) - numel(changed);
        mlb.setglobal(changed, out(n+1:end));
        varargout = out(1:n);
    otherwise
        [varargout{:}] = f(varargin{:});
end
end
