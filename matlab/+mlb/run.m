function varargout = run(f, varargin)
%RUN Call a function in MATLAB, in Python, or both, depending on its mode.
%   [y1, y2] = mlb.run(@fn, x1, x2)
varargout = mlb.go({f}, varargin, nargout);
end
