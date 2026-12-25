"""Worker rule §16 on made-up memory readings, one per minute. Usage: python workers4_test.py PATCHED_eb_run.py"""
import sys, os, importlib.util
sys.path[:0] = [os.path.expanduser("~/code/exoplanet-search/scripts")]
sp = importlib.util.spec_from_file_location("w4", sys.argv[1]); R = importlib.util.module_from_spec(sp); sp.loader.exec_module(R)
R.cfg = lambda: dict(workers=4, min_free_mem_gb=0.8, max_swap_gb_per_min=1.0); log = []; R.say = lambda m: log.append(m)
clock = [1000.0]; R.time = type("T", (), dict(monotonic=staticmethod(lambda: clock[0])))
def seq(rows):
    R._W.update(n=None, t=0.0, swap=None, ok=0); log.clear(); out = []; tot = 100.0
    for mem, sw in rows:
        tot += sw; R.vm = lambda: (mem, tot if mem is not None else None); out.append(R.n_workers()); clock[0] += 60.01
    return out, list(log)
G = (1.2, .1)
for name, rows, want in (("normal", [G] * 5, [4] * 5), ("low memory then recovers", [G, (.7, .1), G, G, G, G], [4, 3, 3, 3, 4, 4]),
                         ("heavy swap then recovers", [G, (1.2, 1.5), G, G, G], [4, 3, 3, 3, 4]),
                         ("flapping", [G, (.7, .1), G, (.7, .1), G, G, G], [4, 3, 3, 3, 3, 3, 4]),
                         ("low at start", [(.5, 0), G, G, G], [3, 3, 3, 4]), ("cannot read", [G, (None, 0), G, G, G], [4, 3, 3, 3, 4])):
    got, l = seq(rows); print("OK " if got == want else "BAD", name, got, l); assert got == want
