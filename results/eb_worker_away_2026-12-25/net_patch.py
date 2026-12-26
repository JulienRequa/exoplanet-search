"""Error filing fix (Julien 2026-12-26): a failure on the server or connection side is always filed as "network", so the
stage's own re-run pass retries it once. Filing only; no search rule, threshold, order or data choice.
    python net_patch.py test OUT.py | apply"""
import os, sys, re, hashlib
os.chdir(os.path.expanduser("~/code/exoplanet-search"))
OLD = '''def is_net(e):
    s = f"{type(e).__name__}: {e}"
    return any(m in s for m in NET_MARKS)
'''
NEW = '''NET_TYPES = ("RemoteServiceError", "RequestException", "URLError", "HTTPException", "ConnectionError", "TimeoutError",
             "SSLError", "gaierror", "ProtocolError", "HTTPError")


def is_net(e):
    """Server or connection failure? By message (NET_MARKS) or by type, also for an error raised while handling one
    (2026-12-26: MAST's RemoteServiceError was filed as "error" and so never retried). A 4xx reply other than 408 or 429
    means the request itself was refused: not a network failure."""
    seen = 0
    while e is not None and seen < 10:
        code = getattr(e, "code", None) or getattr(getattr(e, "response", None), "status_code", None)
        refused = isinstance(code, int) and 400 <= code < 500 and code not in (408, 429)
        if not refused:
            if any(m in f"{type(e).__name__}: {e}" for m in NET_MARKS):
                return True
            if any(k.__name__ in NET_TYPES for k in type(e).__mro__):
                return True
        e, seen = e.__cause__ or e.__context__, seen + 1
    return False
'''
md5 = lambda f: hashlib.md5(open(f, "rb").read()).hexdigest()
s = open("scripts/eb_run.py").read(); assert s.count(OLD) == 1
new = s.replace(OLD, NEW); compile(new, "eb_run", "exec")
if sys.argv[1] == "test":
    open(sys.argv[2], "w").write(new)
else:
    old = md5("scripts/eb_run.py"); L = "docs/eb_search.lock"; t = open(L).read()
    m = hashlib.md5(new.encode()).hexdigest()
    t, n = re.subn(r"(?m)^scripts/eb_run\.py [0-9a-f]{32}$", f"scripts/eb_run.py {m}", t); assert n == 1
    t = t.rstrip("\n") + ("\n# 2026-12-26 error filing (Julien): server/connection failures always filed as network, so they get the stage's one\n"
                          f"#   re-run. Filing only. Old eb_run.py md5 {old}.\n")
    for p, x in (("scripts/eb_run.py", new), (L, t)):          # replaced in one step: stars start from this file
        open(p + ".new", "w").write(x); os.replace(p + ".new", p)
