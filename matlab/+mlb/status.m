function status()
%STATUS Show how each listed function runs.
s = mlb.state();
fprintf('Bridge folder: %s\n', s.home);
for k = 1:numel(s.ids)
    fprintf('  %-8s %s', s.modes{k}, s.ids{k});
    if ~isempty(s.globals{k})
        fprintf('  (globals:%s)', sprintf(' %s', s.globals{k}{:}));
    end
    fprintf('\n');
end
end
