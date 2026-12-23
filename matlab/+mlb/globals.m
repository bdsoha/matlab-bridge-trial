function globals(name, names)
%GLOBALS List the global variables a function reads or changes.
%   mlb.globals('file/function', {'GAIN', 'COUNT'})
for k = 1:numel(names)
    if ~isvarname(names{k})
        error('mlb:globals', '%s is not a variable name.', names{k});
    end
end
mlb.setting(name, 'globals', names(:)');
end
