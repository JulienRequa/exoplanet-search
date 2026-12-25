"""Adapter: the simulation calls the BUILT round-3 functions in scripts/eb_search.py (period_cleanup, refine_fine).
(The first run used a scratch prototype of the same rules; this file now points the simulation at the built code.)"""
import sys
sys.path.insert(0, "/Users/julienrequa/code/exoplanet-search/scripts")
import eb_search as E
def cleanup(t, f, sec, P, t0, D, depth):
    return E.period_cleanup(t, f, sec, P, t0, D, depth)
def refine_fine(t, f, sec, P, t0, D):
    return E.refine_fine(t, f, sec, P, t0, D)
