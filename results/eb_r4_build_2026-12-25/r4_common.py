"""Round 4 build: one star searched before (round 3 with the period clean-up off) and after (+ §15 b, c2)."""
import os, sys, warnings
ROOT = os.path.expanduser("~/code/exoplanet-search"); sys.path[:0] = [ROOT + "/scripts", ROOT]
warnings.filterwarnings("ignore")
import numpy as np
import eb_search as E
BIN = ("EB-2", "EB-T", "EB-1")


def flags(r4):
    E.SPLIT_SINGLE = E.FLAT_MASK = True; E.FIX_R2 = E.FB_LEE = E.FB_REPEAT = E.SCAN_CLEAR = True; E.TWIN_ONE = False
    E.FIX_R3 = True; E.PERIOD_CLEANUP = False
    E.FIX_R4B = E.FIX_R4C2 = r4; E.FIX_R4C1 = False


def which(c):
    r = c.get("r4") or {}
    if "c1)" in c["why"]: return "c1"
    if "c2)" in c["why"]: return "c2"
    return "b" if (r.get("b") or {}).get("used") else None


def pack(o):
    return [dict(cls=d["cls"]["cls"], P=d["cls"]["P_adopt"], twin=d["cls"]["twin_ambiguous"], fix=which(d["cls"]),
                 r4=d["cls"].get("r4"), snr=d["snr"], d1=d["cls"]["depth1"]) for d in o["detections"]]


def both(raw, star, flip=False):
    """After first; before is only searched when a round-4 fix acted (otherwise the two are the same by construction)."""
    flags(True); a = pack(E.search(raw, star, flip=flip))
    if not any(d["fix"] for d in a):
        return a, a
    flags(False); b = pack(E.search(raw, star, flip=flip))
    return b, a
