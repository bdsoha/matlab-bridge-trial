function setting(names, field, values)
%SETTING Change one setting of a function, or of a cell of functions, and save them all for the next session.
%   For a cell of functions, VALUES is one value for all or a cell with one value each.
s = mlb.state();
if ~iscell(names)
    names = {names};
    values = {values};
elseif ischar(values)
    values = repmat({values}, size(names));
end
[found, k] = ismember(names, s.ids);
for i = find(~found(:)')
    j = find(strcmp(names{i}, s.ids), 1);
    if isempty(j)
        j = numel(s.ids) + 1;
        s.ids{j} = names{i};
        s.modes{j} = 'matlab';
        s.globals{j} = {};
        s.counts(j) = 0;
    end
    k(i) = j;
end
for i = 1:numel(names)
    s.(field){k(i)} = values{i};
end
if ~exist(s.home, 'dir')
    [~, ~] = mkdir(s.home);
end
fid = fopen(fullfile(s.home, 'modes.txt'), 'w');
if fid < 0
    error('mlb:disk', 'Cannot write to the bridge folder %s. Set MLB_HOME to a folder you can write to.', s.home);
end
for i = 1:numel(s.ids)
    fprintf(fid, '%s %s %s\n', s.ids{i}, s.modes{i}, sprintf('%s,', s.globals{i}{:}, ''));
end
fclose(fid);
s.lookup = [];
mlb.state(s);
end
