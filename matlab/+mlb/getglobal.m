function mlb_values = getglobal(mlb_names)
%GETGLOBAL Read global variables by name.
mlb_values = cell(1, numel(mlb_names));
for mlb_k = 1:numel(mlb_names)
    eval(sprintf('global %s; mlb_values{mlb_k} = %s;', mlb_names{mlb_k}, mlb_names{mlb_k}));
end
end
