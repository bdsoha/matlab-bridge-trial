function yes = has_python(set)
%HAS_PYTHON Say whether the suites may use Python; has_python(false) turns it off.
persistent flag
mlock
if isempty(flag), flag = true; end
if nargin, flag = logical(set); end
yes = flag;
end
