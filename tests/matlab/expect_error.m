function expect_error(name, text, f)
%EXPECT_ERROR Check that F fails with a message that contains TEXT.
try
    f();
    check(name, false, 'no error');
catch e
    ok = ~isempty(strfind(e.message, text)); %#ok<STREMP>
    line = regexp(strtrim(e.message), '\n', 'split');
    check(name, ok, line{end});
end
end
