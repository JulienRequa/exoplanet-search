"""v3 (f): catalogue cross-match within 2′ for the neighbour-EB label and the new-EB list.
VSX (B/vsx/vsx), Gaia DR3 eclipsing binaries (I/358/veb) and the TESS EB catalogue (J/ApJS/258/16), via
the VizieR mirror vizier.cfa.harvard.edu (as scripts/report_cards.py), plus TIC stars within 2′ for
brightness. Each catalogue row is tied to the nearest TIC star within 5″ to get its Tmag, and
needed_depth = depth × 10^(0.4 (Tmag_row − Tmag_target)) (≤ 1 = bright enough, the report-card NEB test).
Every query result is saved as a dated snapshot (CLAUDE.md rule 6): SNAPDIR/<star>.json. A saved snapshot
is reused, never re-queried.
"""
import os, json, socket
import numpy as np

socket.setdefaulttimeout(120)
CATS = ["B/vsx/vsx", "I/358/veb", "J/ApJS/258/16"]
MIRROR = "vizier.cfa.harvard.edu"
TIE_ARCSEC = 5.0


def _period(cat, tab, r):
    if cat == "B/vsx/vsx":
        return float(r["Period"]) if "Period" in tab.colnames and r["Period"] else np.nan
    if cat == "I/358/veb":
        fq = float(r["Freq"]) if "Freq" in tab.colnames and r["Freq"] else np.nan
        return 1 / fq if fq else np.nan
    for c in ("Per", "period", "P"):
        if c in tab.colnames and r[c]:
            return float(r[c])
    return np.nan


def target(star):
    """TIC id, position and Tmag of the target ("TIC n" by ID; a name through MAST's resolver)."""
    import astropy.units as u
    from astroquery.mast import Catalogs
    if star.startswith("TIC "):
        tt = Catalogs.query_criteria(catalog="TIC", ID=int(star[4:]))
    else:
        tt = Catalogs.query_object(star, radius=2 * u.arcsec, catalog="TIC")
        tt.sort("Tmag")
    r = tt[0]
    return dict(tic=int(r["ID"]), ra=float(r["ra"]), dec=float(r["dec"]), tmag=float(r["Tmag"]))


def query(star):
    import astropy.units as u
    from astropy.coordinates import SkyCoord
    from astroquery.vizier import Vizier
    from astroquery.mast import Catalogs
    tg = target(star)
    ra, dec = tg["ra"], tg["dec"]
    c = SkyCoord(ra, dec, unit="deg")
    v = Vizier(columns=["**", "+_r", "_RAJ2000", "_DEJ2000"], row_limit=200, vizier_server=MIRROR)
    rows, errs = [], []
    for cat in CATS:
        try:
            res = v.query_region(c, radius=2 * u.arcmin, catalog=cat)
        except Exception as e:
            errs.append(f"{cat}: {type(e).__name__}")
            continue
        for tab in res:
            for r in tab:
                typ = str(r["Type"]) if cat == "B/vsx/vsx" else "EB (Gaia DR3)" if cat == "I/358/veb" else "EB (TESS EB cat.)"
                name = (str(r["Name"]) if cat == "B/vsx/vsx" else f"Gaia {r['Source']}" if cat == "I/358/veb"
                        else f"TIC {r['TIC']}" if "TIC" in tab.colnames else "")
                rows.append(dict(cat=cat, name=name, type=typ, period=_period(cat, tab, r),
                                 ra=float(r["_RAJ2000"]), dec=float(r["_DEJ2000"]),
                                 sep_arcsec=float(r["_r"]) * 60 if "_r" in tab.colnames else np.nan))
    tic = []
    try:
        tt = Catalogs.query_region(c, radius=2 * u.arcmin, catalog="TIC")
        tic = [dict(tic=int(r["ID"]), ra=float(r["ra"]), dec=float(r["dec"]), tmag=float(r["Tmag"])) for r in tt]
    except Exception as e:
        errs.append(f"TIC: {type(e).__name__}")
    return dict(target=tg, rows=rows, tic=tic, errors=errs)


def tie(snap, depth, tmag_target):
    """Add tmag and needed_depth to each catalogue row from the nearest TIC star within 5″."""
    out = []
    tic = snap.get("tic", [])
    for r in snap.get("rows", []):
        r = dict(r)
        best, bd = None, TIE_ARCSEC
        for t in tic:
            d = np.hypot((t["ra"] - r["ra"]) * np.cos(np.radians(r["dec"])), t["dec"] - r["dec"]) * 3600
            if d <= bd:
                best, bd = t, d
        r["tmag"] = best["tmag"] if best else np.nan
        r["needed_depth"] = (depth * 10 ** (0.4 * (r["tmag"] - tmag_target))
                             if best and np.isfinite(tmag_target) and depth > 0 else np.nan)
        out.append(r)
    return out


def rows_for(star, depth, snapdir):
    """→ (catalogue rows with needed_depth, target dict, errors). Uses the saved snapshot if present."""
    os.makedirs(snapdir, exist_ok=True)
    f = os.path.join(snapdir, star.replace(" ", "_") + ".json")
    if os.path.exists(f):
        snap = json.load(open(f))
    else:
        snap = query(star)
        json.dump(snap, open(f, "w"), default=float)
    tg = snap["target"]
    return tie(snap, depth, tg["tmag"]), tg, snap.get("errors", [])
