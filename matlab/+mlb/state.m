function out = state(new)
%STATE Modes and service connection, kept for this session.
persistent s
mlock
if nargin
    s = new;
    if isempty(new), return, end
end
if isempty(s)
    s = struct('home', getenv('MLB_HOME'), 'ids', {{}}, 'modes', {{}}, 'globals', {{}}, 'counts', [], 'warned', {{}}, 'lookup', [], ...
        'url', '', 'token', '', 'n', 0, 'failed', 0, ...
        'java', false, 'socket', [], 'to', [], 'from', [], 'busy', false, 'wait', {{}});
    if isempty(s.home)
        s.home = fullfile(tempdir, 'mlb');
    end
    file = fullfile(s.home, 'modes.txt');
    if exist(file, 'file')
        fid = fopen(file);
        c = textscan(fid, '%s %s %s');
        fclose(fid);
        s.ids = c{1}';
        s.modes = c{2}';
        s.counts = zeros(1, numel(s.ids));
        for k = 1:numel(s.ids)
            g = regexp(c{3}{k}, ',', 'split');
            s.globals{k} = g(~strcmp(g, ''));
        end
    end
end
out = s;
end
