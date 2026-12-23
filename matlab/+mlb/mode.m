function mode(name, value)
%MODE Set how a function runs: 'matlab', 'record', 'shadow' or 'python'.
if ~any(strcmp(value, {'matlab', 'record', 'shadow', 'python'}))
    error('mlb:mode', 'Mode must be matlab, record, shadow or python, not %s.', value);
end
s = mlb.state();
k = find(strcmp(name, s.ids));
if isempty(k)
    k = numel(s.ids) + 1;
    s.ids{k} = name;
    s.counts(k) = 0;
end
s.modes{k} = value;
if ~exist(s.home, 'dir')
    mkdir(s.home);
end
fid = fopen(fullfile(s.home, 'modes.txt'), 'w');
for i = 1:numel(s.ids)
    fprintf(fid, '%s %s\n', s.ids{i}, s.modes{i});
end
fclose(fid);
mlb.state(s);
end
