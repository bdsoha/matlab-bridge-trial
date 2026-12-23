function problem(id, message)
%PROBLEM Note a problem without disturbing the caller.
s = mlb.state();
fid = fopen(fullfile(s.home, 'problems.log'), 'a');
fprintf(fid, '%s\t%s\t%s\n', datestr(now, 31), id, strrep(message, sprintf('\n'), ' | '));
fclose(fid);
end
