"""Worker rules §16 + §17 on made-up readings, one per minute. Usage: python away_test.py PATCHED_eb_run.py"""
import sys, os, importlib.util
sys.path[:0] = [os.path.expanduser("~/code/exoplanet-search/scripts")]
sp = importlib.util.spec_from_file_location("w6", sys.argv[1]); R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
print("real readings: memory", R.vm(), "idle s", round(R.user_idle_s(), 1))
R.cfg = lambda: dict(workers=4, workers_away=6, away_after_s=600, min_mem_extra_gb=1.1, min_free_mem_gb=0.8, max_swap_gb_per_min=1.0)
log = []; R.say = lambda m: log.append(m); clock = [1000.0]; R.time = type("T", (), dict(monotonic=staticmethod(lambda: clock[0])))
def seq(rows):
    R._W.update(n=None, t=0.0, swap=None, ok=0); log.clear(); out = []; tot = 100.0
    for mem, sw, idle in rows:
        tot += sw; R.vm = lambda: (mem, tot if mem is not None else None); R.user_idle_s = lambda: idle
        out.append(R.n_workers()); clock[0] += 60.01
    return out
U, A = (1.2, .1, 5), (1.3, .1, 900); H, L = (1.2, 1.5, 900), (.7, .1, 900)
for name, rows, want in (
    ("in use: stays 4", [U] * 8, [4] * 8),
    ("in use: heavy swap then recovers (§16)", [U, (1.2, 1.5, 5), U, U, U], [4, 3, 3, 3, 4]),
    ("in use: low memory then recovers (§16)", [U, (.7, .1, 5), U, U, U, U], [4, 3, 3, 3, 4, 4]),
    ("away: climbs to 6 and stops", [A] * 11, [4, 4, 5, 5, 5, 6, 6, 6, 6, 6, 6]),
    ("user comes back", [A] * 6 + [U, U], [4, 4, 5, 5, 5, 6, 4, 4]),
    ("away: heavy swap steps down one at a time", [A] * 6 + [H, H, H, H, A, A, A], [4, 4, 5, 5, 5, 6, 5, 4, 3, 3, 3, 3, 4]),
    ("away: low memory goes straight to 3", [A] * 6 + [L, A, A, A], [4, 4, 5, 5, 5, 6, 3, 3, 3, 4]),
    ("away: not enough memory for a 5th", [(1.0, .1, 900)] * 6, [4] * 6),
    ("cannot read memory", [A, (None, 0, 900), A, A, A], [4, 3, 3, 3, 4]),
    ("cannot read input: counts as in use", [(1.3, .1, 0.0)] * 6, [4] * 6)):
    got = seq(rows); print("OK " if got == want else "BAD", name, got, list(log)); assert got == want
