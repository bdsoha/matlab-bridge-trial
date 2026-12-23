function out = state(new)
%STATE Modes and service connection, kept for this session.
persistent s
if nargin
    s = new;
elseif isempty(s)
    s = struct('home', getenv('MLB_HOME'), 'ids', {{}}, 'modes', {{}}, 'counts', [], 'url', '', 'token', '', 'n', 0, 'failed', 0, ...
        'java', false, 'socket', [], 'to', [], 'from', [], 'busy', false);
    if isempty(s.home)
        s.home = fullfile(tempdir, 'mlb');
    end
    file = fullfile(s.home, 'modes.txt');
    if exist(file, 'file')
        fid = fopen(file);
        c = textscan(fid, '%s %s');
        fclose(fid);
        s.ids = c{1}';
        s.modes = c{2}';
        s.counts = zeros(1, numel(s.ids));
    end
end
out = s;
end
