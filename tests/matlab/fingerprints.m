function fingerprints(file, s)
%FINGERPRINTS Write one line per field of S, to compare releases and machines with each other.
names = fieldnames(s);
f = fopen(file, 'w');
for k = 1:numel(names)
    fprintf(f, '%s\t%s\n', names{k}, fingerprint(s.(names{k})));
end
fclose(f);
end
