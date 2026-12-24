function out = check(name, ok, note)
%CHECK Note one result. Without inputs, return all results so far and start again.
persistent all
mlock
if isempty(all), all = cell(0, 3); end
out = [];
if nargin == 0
    out = all;
    all = cell(0, 3);
    return
end
if nargin < 3, note = ''; end
all(end+1, :) = {name, logical(ok), note};
word = 'ok  ';
if ~ok, word = 'FAIL'; end
fprintf('%s  %s', word, name);
if ~isempty(note), fprintf('  |  %s', note); end
fprintf('\n');
end
