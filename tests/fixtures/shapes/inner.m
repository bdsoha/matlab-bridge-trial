function y = inner(x)
% y = eval('comment only')
s = 'global fake';   % it's a comment
y = helper(x') + noisy(x)';
z = [x' x'];  w = {x', 'a b'};
end
function y = helper(x)
global GAIN OFFSET UNUSED
persistent count
if isempty(count), count = 0; end
count = count + 1;
y = GAIN * x;
OFFSET = count;
end
function r = noisy(x)
r = randn(size(x)) + ...  randn in a continued comment
    missingthing;
load settings.mat
disp(r)
q = 3
%{
rand(3)
%}
end
