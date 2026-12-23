function setting(name, field, value)
%SETTING Change one setting of a function and save them all for the next session.
s = mlb.state();
k = find(strcmp(name, s.ids));
if isempty(k)
    k = numel(s.ids) + 1;
    s.ids{k} = name;
    s.modes{k} = 'matlab';
    s.globals{k} = {};
    s.counts(k) = 0;
end
s.(field){k} = value;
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
mlb.state(s);
end
