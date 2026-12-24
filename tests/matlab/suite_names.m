function suite_names(out)
%SUITE_NAMES List which function names this MATLAB and its installed toolboxes know, for the scanner's name list.
root = fileparts(out);
fid = fopen(fullfile(root, 'python', 'mlbridge', 'data', 'known_names.txt'));
c = textscan(fid, '%s %s', 'Delimiter', '\t');
fclose(fid);
candidates = c{1};
base = fullfile(matlabroot, 'toolbox');
folders = regexp(path, pathsep, 'split');
found = {};
for k = 1:numel(folders)
    if strncmp(folders{k}, base, numel(base))
        w = what(folders{k});
        if ~isempty(w)
            found = [found; regexprep([w(1).m; w(1).p; w(1).mex], '\.\w+$', '')]; %#ok<AGROW>
        end
    end
end
every = unique([candidates; found]);
f = fopen(fullfile(out, 'names.txt'), 'w');
known = 0;
for k = 1:numel(every)
    code = exist(every{k}); %#ok<EXIST>
    known = known + (code > 1);
    fprintf(f, '%s\t%d\n', every{k}, code);
end
fclose(f);
check('names listed', known > 1000, sprintf('%d candidates and %d names from the toolbox folders; %d exist here', ...
    numel(candidates), numel(found), known));
end
