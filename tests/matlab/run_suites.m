function varargout = run_suites(varargin)
%RUN_SUITES Run the named test suites, for example run_suites('values', 'faults').
%   With an output, returns the number of failed checks instead of stopping with an error.
%   Uses only functions that also exist in R2012a, so the same files can run there.
here = fileparts(mfilename('fullpath'));
root = fileparts(fileparts(here));
out = fullfile(root, 'out');
if ~exist(out, 'dir'), mkdir(out); end
addpath(fullfile(root, 'matlab'));
fprintf('MATLAB %s on %s\n', version, computer);
failed = 0;
for k = 1:numel(varargin)
    name = varargin{k};
    fprintf('\n=== %s ===\n', name);
    fresh(fullfile(out, name));
    check();
    t = tic;
    try
        feval(['suite_' name], out);
    catch e
        w = '';
        if ~isempty(e.stack), w = sprintf(' (%s line %d)', e.stack(1).name, e.stack(1).line); end
        check('suite ran to its end', false, [e.message w]);
    end
    r = check();
    f = fopen(fullfile(out, ['results_' name '.txt']), 'w', 'n', 'UTF-8');
    for i = 1:size(r, 1)
        fprintf(f, '%d\t%s\t%s\n', r{i, 2}, r{i, 1}, regexprep(r{i, 3}, '\s+', ' '));
    end
    fclose(f);
    bad = sum(~[r{:, 2}]);
    failed = failed + bad;
    fprintf('--- %s: %d checks, %d failed, %.0f s\n', name, size(r, 1), bad, toc(t));
end
if nargout
    varargout{1} = failed;
elseif failed
    error('tests:failed', '%d checks failed.', failed);
end
end
