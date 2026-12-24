function s = start(s)
%START Start the Python service for this session.
%   A folder name outside ASCII is not passed on the command line, which damages it on Windows.
%   Without Java, urlread gives up on a long call unless it is told to wait; a release that does not know the option keeps its default.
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
logfile = fullfile(s.home, ['service_' s.session '.log']);
if all(s.home < 128)
    args = sprintf('-m mlbridge.serve --home "%s" --info "%s" --parent %d', s.home, info, pid);
    target = ['"' logfile '"'];
else
    args = sprintf('-m mlbridge.serve --home . --info service_%s.txt --parent %d', s.session, pid);
    target = ['service_' s.session '.log'];
    old = cd(s.home);
    back = onCleanup(@() cd(old));
end
if ispc
    system(sprintf('start "" /b "%s" %s > %s 2>&1', python, args, target));
else
    system(sprintf('env -u LD_LIBRARY_PATH "%s" %s > %s 2>&1 &', python, args, target));
end
clear back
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
s.wait = {};
if ~s.java
    try
        urlread(s.url, 'get', {'token', s.token, 'ping', '1'}, 'Timeout', 86400);
        s.wait = {'Timeout', 86400};
    catch
    end
end
end
