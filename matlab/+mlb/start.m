function s = start(s)
%START Start the Python service for this session.
if ~exist(s.home, 'dir')
    [made, why] = mkdir(s.home);
    if ~made
        error('mlb:disk', 'Cannot make the bridge folder %s (%s). Set MLB_HOME to a folder you can write to.', s.home, why);
    end
end
pid = feature('getpid');
s.session = sprintf('%d_%d', pid, round(rem(now, 1) * 1e8));
info = fullfile(s.home, ['service_' s.session '.txt']);
python = getenv('MLB_PYTHON');
if isempty(python)
    python = 'python';
end
[bad, text] = system(sprintf('"%s" -V', python));
if bad
    error('mlb:start', 'Cannot run Python. Check MLB_PYTHON (%s).\n%s', python, text);
end
args = sprintf('-m mlbridge.serve --home "%s" --info "%s" --parent %d', s.home, info, pid);
logfile = fullfile(s.home, ['service_' s.session '.log']);
if ispc
    system(sprintf('start "" /b "%s" %s > "%s" 2>&1', python, args, logfile));
else
    system(sprintf('env -u LD_LIBRARY_PATH "%s" %s > "%s" 2>&1 &', python, args, logfile));
end
for i = 1:300
    if exist(info, 'file')
        break
    end
    pause(0.1);
    if i == 30
        [bad, text] = system(sprintf('"%s" -c "import mlbridge.serve"', python));
        if bad
            error('mlb:start', 'Python cannot load the bridge. Check MLB_PYTHON (%s) and PYTHONPATH.\n%s', python, text);
        end
    end
end
if ~exist(info, 'file')
    error('mlb:start', 'The Python service did not start. See %s', logfile);
end
fid = fopen(info);
s.url = fgetl(fid);
s.token = fgetl(fid);
fclose(fid);
s.java = usejava('jvm') && ~strcmp(getenv('MLB_CONNECTION'), 'url');
s.socket = [];
s.busy = false;
end
