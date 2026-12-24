function globals(name, names)
%GLOBALS List the global variables a function reads or changes.
%   mlb.globals('file/function', {'GAIN', 'COUNT'})
%   mlb.globals({'file/one', 'file/two'}, {{'GAIN'}, {'GAIN', 'COUNT'}})
lists = names;
if ~iscell(name)
    lists = {names};
end
for i = 1:numel(lists)
    lists{i} = lists{i}(:)';
    for k = 1:numel(lists{i})
        if ~isvarname(lists{i}{k})
            error('mlb:globals', '%s is not a variable name.', lists{i}{k});
        end
    end
end
if ~iscell(name)
    lists = lists{1};
end
mlb.setting(name, 'globals', lists);
end
