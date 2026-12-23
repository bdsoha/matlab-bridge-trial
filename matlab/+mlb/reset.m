function reset()
%RESET Stop the Python service and read the settings again. The next call starts it.
s = mlb.state();
if ~isempty(s.url)
    try
        urlread(s.url, 'get', {'token', s.token, 'stop', '1'});
    catch
    end
end
mlb.state([]);
end
