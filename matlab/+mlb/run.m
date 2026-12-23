function varargout = run(f, varargin)
%RUN Call a function in MATLAB, in Python, or both, depending on its mode.
%   [y1, y2] = mlb.run(@fn, x1, x2)
s = mlb.state();
id = mlb.id(f);
k = strcmp(id, s.ids);
if ~any(k)
    [varargout{1:nargout}] = f(varargin{:});
    return
end
switch s.modes{k}
    case 'record'
        varargout = mlb.record(id, f, nargout, varargin);
    case 'shadow'
        [varargout{1:nargout}] = f(varargin{:});
        try
            mlb.call(id, nargout, varargin, varargout);
        catch e
            mlb.problem(id, e.message);
        end
    case 'python'
        varargout = mlb.call(id, nargout, varargin);
    otherwise
        [varargout{1:nargout}] = f(varargin{:});
end
end
