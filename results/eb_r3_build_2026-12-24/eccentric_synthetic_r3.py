"""Round 3 build check: the round-2 eccentric synthetic cases with every switch on, including FIX_R3."""
import sys, runpy
sys.path.insert(0, "/Users/julienrequa/code/exoplanet-search/scripts")
import eb_search as E
_orig = E.search
def search(*a, **k):
    E.SPLIT_SINGLE = E.FLAT_MASK = True; E.FIX_R2 = E.FB_LEE = E.FB_REPEAT = E.SCAN_CLEAR = True; E.TWIN_ONE = False
    E.FIX_R3 = True
    return _orig(*a, **k)
E.search = search
src = open("/Users/julienrequa/code/exoplanet-search/results/eb_r2_build_2026-12-24/eccentric_synthetic.py").read()
src = src.replace("E.SPLIT_SINGLE=E.FLAT_MASK=True; E.FIX_R2=E.FB_LEE=E.FB_REPEAT=E.SCAN_CLEAR=E.TWIN_ONE=True", "")
exec(compile(src, "eccentric_synthetic", "exec"), {"__name__": "__main__", "E": E})
