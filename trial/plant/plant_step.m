function [y, info] = plant_step(u, handle)
%PLANT_STEP One file, many inner functions, shared globals: the shape of a legacy monolith.
global PLANT_GAIN PLANT_COUNT PLANT_LOG
u = mlb.run(@limit, u, -2, 2);
y = mlb.run(@apply_gain, u);
[info.mean, info.peak] = mlb.run(@stats, y);
mlb.run(@log_step, info.peak);
info.id = mlb.run(@next_id);
info.area = mlb.run(@area_under, handle, 0, 1);
info.count = PLANT_COUNT;
info.gain = PLANT_GAIN;
info.logged = numel(PLANT_LOG);
end

function y = limit(u, lo, hi)
y = min(max(u, lo), hi);
end

function y = apply_gain(u)
global PLANT_GAIN PLANT_COUNT
y = u * PLANT_GAIN;
PLANT_COUNT = PLANT_COUNT + numel(u);
end

function [m, p] = stats(y)
m = sum(y) / numel(y);
p = max(abs(y));
end

function log_step(p)
global PLANT_LOG
PLANT_LOG(end+1) = p;
end

function n = next_id()
persistent id
if isempty(id), id = 0; end
id = id + 1;
n = id;
end

function a = area_under(f, lo, hi)
x = lo:0.25:hi;
a = sum(f(x)) * 0.25;
end
