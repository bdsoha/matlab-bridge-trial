function setglobal(mlb_names, mlb_values)
%SETGLOBAL Write global variables by name.
for mlb_k = 1:numel(mlb_names)
    eval(sprintf('global %s; %s = mlb_values{mlb_k};', mlb_names{mlb_k}, mlb_names{mlb_k}));
end
end
