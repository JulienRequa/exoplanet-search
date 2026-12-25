"""Round 4 simulation (§15): rotators, pulsators, noise, contact binaries, planets (must not gain binary calls) and
detached binaries (should). 2-min data, 1–3 sectors, mid-sector gap, white + red noise. Counts only."""
import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
from collections import Counter, defaultdict
import numpy as np
from r4_common import E, BIN, both
SEED = 20261226
N = dict(rotator_harm=100, rotator_spots=100, pulsator=30, noise=140, contact=40, planet=80,
         det_wave=60, det_weak_second=50, det_big_shallow=50)


def times(rng):
    out = []
    s0 = 0
    for k in range(rng.integers(1, 4)):
        a = s0; s0 += 27.4 * rng.integers(1, 4)
        t = np.arange(a, a + 26.4, 2 / 1440)
        out.append(t[(t < a + 12.7) | (t > a + 13.9)])
    return out


def red(rng, t, amp, tau):
    n = t.size; a = np.exp(-(2 / 1440) / tau)
    from scipy.signal import lfilter
    return lfilter([1], [1, -a], rng.normal(0, amp * np.sqrt(1 - a * a), n))


def dip(t, P, t0, depth, T, tf):
    x = ((t - t0 + 0.5 * P) % P) - 0.5 * P
    return E.trapezoid(x, depth, T, tf * T)


def one(a):
    kind, i = a
    rng = np.random.default_rng([SEED, list(N).index(kind), i])
    ts = times(rng); star = dict(R=1.0, logg=4.438, teff=5800.0)
    sig = 10 ** rng.uniform(-3.3, -2.3); ramp = sig * rng.uniform(0, 0.3); tau = 10 ** rng.uniform(-1.3, 0)
    ph0 = rng.uniform(0, 1)
    if kind.startswith("rotator"):
        P = 10 ** rng.uniform(np.log10(0.25), np.log10(13)); amp = 10 ** rng.uniform(-2.7, -1); td = rng.uniform(10, 200)
        c = rng.normal(0, 1, (4, 2)) / np.arange(1, 5)[:, None] ** rng.uniform(0.7, 2); drift = rng.normal(0, 1, (4, 2))
        spots = [(rng.uniform(0, 1), rng.uniform(0.2, 1), rng.uniform(1, 3), rng.normal(0, .3)) for _ in range(rng.integers(1, 5))]
    elif kind == "pulsator":
        P = 10 ** rng.uniform(np.log10(0.25), np.log10(0.9)); amp = 10 ** rng.uniform(-2, -0.5); rise = rng.uniform(.12, .5)
    elif kind == "contact":
        P = rng.uniform(0.25, 0.8); a1 = 10 ** rng.uniform(-2, -0.4); r21 = rng.uniform(0.7, 1); 
    else:
        P = 10 ** rng.uniform(np.log10(1.0), np.log10(12)); aR = 4.2 * P ** (2 / 3)
        if kind == "planet":
            Rs = rng.uniform(0.7, 2.2); star = dict(teff=5800.0, R=Rs, logg=4.438 + np.log10(1 / Rs)); rp = rng.uniform(0.6, 2.1) * 0.10276
            d1 = 1.1 * (rp / Rs) ** 2; aR /= Rs; occ = min(3e-4, 0.05 * d1) * rng.uniform(0, 1)
            T = P / np.pi * min(1 / aR, 1) * rng.uniform(.6, 1); tf = rng.uniform(.5, .85); d2 = occ; wave = 0
        elif kind == "det_wave":
            d1 = 10 ** rng.uniform(-2, -0.5); d2 = d1 * rng.uniform(.1, 1); wave = d1 * rng.uniform(.1, .8)
            P = 10 ** rng.uniform(np.log10(0.5), np.log10(4)); T = P * rng.uniform(.05, .15); tf = rng.uniform(0, .5)
        elif kind == "det_weak_second":
            d1 = 10 ** rng.uniform(-3, -1.5); T = P * rng.uniform(.03, .08); tf = rng.uniform(.2, .7); wave = 0
            d2 = d1 * rng.uniform(.03, .2)
        else:
            Rs = rng.uniform(1.4, 2.6); r2 = rng.uniform(0.2, 0.45); star = dict(teff=5800.0, R=Rs, logg=4.438 + np.log10(1.3 / Rs ** 2))
            d1 = (r2 / Rs) ** 2 * 1.1; aR /= Rs; T = P / np.pi * min(1 / aR, 1) * rng.uniform(.6, 1); tf = rng.uniform(.3, .7)
            d2 = d1 * rng.uniform(0, .02); wave = 0
    raw = []
    for k, t in enumerate(ts):
        f = 1 + rng.normal(0, sig, t.size) + red(rng, t, ramp, tau)
        if kind == "rotator_harm":
            x = 2 * np.pi * (t / P + ph0); e = np.sin(2 * np.pi * t / td)
            f = f + amp * sum((c[j, 0] + .4 * drift[j, 0] * e) * np.cos((j + 1) * x) + (c[j, 1] + .4 * drift[j, 1] * e) * np.sin((j + 1) * x) for j in range(4)) / 2
        elif kind == "rotator_spots":
            for p, s, w, dr in spots:
                f = f - amp * s * (1 + dr * np.sin(2 * np.pi * t / td)) * np.clip(np.cos(2 * np.pi * (t / P + p)), 0, None) ** w
        elif kind == "pulsator":
            x = (t / P + ph0) % 1; f = f + amp * (np.where(x < rise, x / rise, (1 - x) / (1 - rise)) - .5)
        elif kind == "contact":
            x = 2 * np.pi * (t / P + ph0); f = f - a1 * (np.abs(np.cos(x)) ** 1.6) * np.where(np.cos(x) > 0, 1, r21) + a1 / 2
        elif kind != "noise":
            t0 = ph0 * P; f = f - dip(t, P, t0, d1, T, tf) - dip(t, P, t0 + P / 2, d2, T, tf)
            if wave:
                f = f - wave / 2 * np.cos(4 * np.pi * (t - t0) / P)
        raw.append(dict(sector=k + 1, t=t, f=f / np.median(f), e=np.full(t.size, sig)))
    try:
        b, a_ = both(raw, star)
        return kind, b, a_, P if kind != "noise" else None, None
    except Exception as ex:
        import traceback
        return kind, None, None, None, traceback.format_exc()[-600:]


if __name__ == "__main__":
    t0 = time.time(); jobs = [(k, i) for i in range(max(N.values())) for k in N if i < N[k]]
    res = defaultdict(list)
    out = open(sys.argv[1], "w") if len(sys.argv) > 1 else None
    with Pool(4, maxtasksperchild=20) as p:
        for r in p.imap_unordered(one, jobs):
            res[r[0]].append(r)
            if out: out.write(json.dumps(r, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n"); out.flush()
    print(f"{'population':18s} {'n':>4s} {'binary before':>14s} {'after':>6s} {'EW-like before':>15s} {'after':>6s} {'errors':>7s}  detections changed by fix")
    for k in N:
        ok = [r for r in res[k] if r[4] is None]
        n = lambda j, cl: sum(any(d["cls"] in cl for d in r[j]) for r in ok)
        ch = Counter(d["fix"] for r in ok for d in r[2] if d["fix"] and d["cls"] in BIN)
        print(f"{k:18s} {len(ok):4d} {n(1, BIN):14d} {n(2, BIN):6d} {n(1, ('EW-like',)):15d} {n(2, ('EW-like',)):6d} {len(res[k]) - len(ok):7d}  {dict(ch)}")
    print(f"{time.time() - t0:.0f} s")
    for k in N:
        for r in res[k]:
            if r[4]: print(k, r[4]); break
