"""Look-up fix (Julien 2026-12-26): a VizieR error page or an answer without its column header is a server failure
("network", one re-run), never "no catalogue match". No search rule, threshold or star order changes.
    python lookup_patch.py test OUT.py | apply"""
import os, sys, re, hashlib
os.chdir(os.path.expanduser("~/code/exoplanet-search"))
EDITS = [('''def cone(source, ra, dec, cols, cache):
''', '''def complete(t):
    """A whole VizieR answer? Outages return HTTP 200 with an error page, or a reply without the column header
    (2026-12-26: both were read as "no rows"). Every row must have as many fields as the header."""
    if "QUERY_STATUS=ERROR" in t or "#Column" not in t:
        return False
    L = [l for l in t.splitlines() if l and not l.startswith("#")]
    return not L or (len(L) >= 3 and all(l.count("\\t") == L[0].count("\\t") for l in L[3:]))


def cone(source, ra, dec, cols, cache):
'''), ('''    if os.path.exists(key):
        return read_tsv(open(key).read())
    q = urllib''', '''    if os.path.exists(key) and complete(open(key).read()):
        return read_tsv(open(key).read())
    q = urllib'''), ('''    t = fetch(f"{VIZ}?{q}")
    os.makedirs(cache''', '''    t = fetch(f"{VIZ}?{q}")
    if not complete(t):
        raise NetworkError(f"VizieR error or incomplete answer ({source})")
    os.makedirs(cache''')]
P, L = "scripts/eb_xmatch.py", "docs/eb_search.lock"
md5 = lambda b: hashlib.md5(b).hexdigest()
s = open(P).read(); old = md5(s.encode())
assert old == "211131b4f85d6378886b193eaa6760d5", "unexpected starting file"
for a, b in EDITS:
    assert s.count(a) == 1; s = s.replace(a, b)
compile(s, "eb_xmatch", "exec")
if sys.argv[1] == "test":
    open(sys.argv[2], "w").write(s)
else:
    t, n = re.subn(r"(?m)^scripts/eb_xmatch\.py [0-9a-f]{32}$", f"scripts/eb_xmatch.py {md5(s.encode())}", open(L).read()); assert n == 1
    t = t.rstrip("\n") + ("\n# 2026-12-26 catalogue look-up (Julien): VizieR error pages and incomplete answers are network failures (one re-run), not\n"
                          f"#   \"no match\". No search rule, threshold or star order changed. Old eb_xmatch.py md5 {old}.\n")
    for p, x in ((P, s), (L, t)):
        open(p + ".new", "w").write(x); os.replace(p + ".new", p)
