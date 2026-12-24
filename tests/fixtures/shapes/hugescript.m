load inputs
rate = 10;
eval(['v' num2str(rate) ' = 1;']);
out = signal * rate;
plot(out)
