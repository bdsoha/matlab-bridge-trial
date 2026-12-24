function suite_faults(out)
%SUITE_FAULTS Things that go wrong, and unusual places to run.
home = fullfile(out, 'faults');
python = has_python();
if python
    echo = @(x) mlb.call('demo/echo', 1, {x});
    t = tic; q = echo(1); check('first call starts the service', q{1} == 1, sprintf('%.1f s', toc(t)));
    expect_error('a Python error shows its message', 'broken on purpose', @() mlb.call('demo/fail', 1, {'broken on purpose'}));
    word = char([1513 1500 1493 1501 32 233]);
    expect_error('a Python error in another language', word, @() mlb.call('demo/fail', 1, {word}));
    expect_error('no Python version', 'has no Python version', @() mlb.call('none/none', 1, {1}));
    expect_error('too few outputs', 'asked demo/echo for 2 outputs', @() mlb.call('demo/echo', 2, {1}));
    expect_error('a value MATLAB has no type for', 'MATLAB has no', @() mlb.call('demo/odd', 1, {}));
    q = mlb.call('demo/noisy', 1, {2}); check('Python printing text does no harm', q{1} == 2);
    q = echo(3); check('works after errors', q{1} == 3);

    s = mlb.state();
    if s.java
        s.busy = true; mlb.state(s);
        s.to.write(uint8(sprintf('GET /?token=%s&call=none HTTP/1.1\r\n\r\n', s.token)));
        q = echo(4); check('the reply of an interrupted call is not mixed up', q{1} == 4);
    end
    expect_error('Python stops during a call', 'stopped answering', @() mlb.call('demo/exit', 1, {}));
    q = echo(5); check('the next call starts it again', q{1} == 5);
    [text, ok] = deal('', true);
    s = mlb.state();
    try
        text = urlread(s.url, 'get', {'token', 'wrong', 'call', 'x'}); %#ok<URLRD>
        ok = false;
    catch
    end
    check('a wrong token is refused', ok, text);
    check('no data files left behind', isempty(dir(fullfile(home, 'io_*'))));

    n = s.n;
    evalin('base', 'clear all'); %#ok<CLALL>
    q = echo(6); s2 = mlb.state();
    check('"clear all" in a script keeps the connection', q{1} == 6 && s2.n == n + 1 && strcmp(s.url, s2.url));

    setenv('MLB_CONNECTION', 'url'); mlb.reset(); fresh(home);
    q = echo(randn(600)); s = mlb.state();
    check('works without Java', isequal(size(q{1}), [600 600]) && ~s.java);
    t = tic;
    why = '';
    try
        q = mlb.call('demo/sleep', 1, {20});
    catch e
        q = {[]};
        why = e.message;
    end
    check('a call that takes 20 seconds, without Java', isequal(q{1}, 20), sprintf('%.1f s; urlread told to wait: %d %s', toc(t), ~isempty(s.wait), why));
    setenv('MLB_CONNECTION', ''); mlb.reset();

    odd = fullfile(out, ['with space ' word]);
    fresh(odd);
    q = mlb.call('demo/echo', 2, {7, randn(600)});
    check('folder with spaces and other languages', q{1} == 7 && isequal(size(q{2}), [600 600]));
    mlb.reset();

    old = getenv('MLB_PYTHON');
    setenv('MLB_PYTHON', 'no_such_python'); fresh(home);
    t = tic; expect_error('Python is missing', 'Cannot run Python', @() echo(1)); a = toc(t);
    check('a missing Python is reported quickly', a < 10, sprintf('%.1f s', a));
    t = tic; expect_error('the next call does not wait again', 'mlb.reset', @() echo(1));
    check('and fails at once', toc(t) < 1);
    setenv('MLB_PYTHON', old); mlb.reset(); fresh(home);
    q = echo(8); check('works after setting the right Python', q{1} == 8);
else
    check('skipped: calls into Python need Python', true, '');
    fresh(home);
end

blocked = fullfile(home, 'modes.txt', 'below_a_file');
mlb.mode('demo/x', 'matlab');
s = mlb.state(); s.home = blocked; mlb.state(s);
expect_error('a folder that cannot be written', 'MLB_HOME', @() mlb.mode('demo/x', 'python'));
mlb.reset(); fresh(home);

if python && exist('parpool', 'file') && license('test', 'Distrib_Computing_Toolbox')
    started = false;
    try
        pool = parpool(2);
        started = true;
    catch e
        why = e.message;
        for k = 1:numel(e.cause)
            why = [why ' | ' e.cause{k}.message]; %#ok<AGROW>
        end
        check('parfor: skipped, MATLAB could not start a pool', true, why);
    end
    if started
        x = zeros(1, 40);
        parfor i = 1:40
            q = mlb.call('demo/echo', 1, {i}); x(i) = q{1};
        end
        check('parfor with two workers', isequal(x, 1:40));
        delete(pool);
    end
end
end
