function fresh(home)
%FRESH Start with an empty bridge folder and no settings.
s = mlb.state();
s.home = home;
s.ids = {}; s.modes = {}; s.globals = {}; s.counts = []; s.warned = {}; s.lookup = [];
s.url = ''; s.socket = []; s.failed = 0;
mlb.state(s);
if ~exist(home, 'dir'), mkdir(home); end
end
