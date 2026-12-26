"""Stage-B stars already filed as "error" whose stored message is a server/connection failure → "network", so the stage's
own re-run pass retries them once (Julien 2026-12-26). The old filing is kept in the record. Counts only."""
import json, glob, os, time
os.chdir(os.path.expanduser("~/code/exoplanet-search")); n = other = 0
for p in glob.glob("private/eb_search/B/stars/*.json"):
    d = json.load(open(p))
    if d["status"] != "error": continue
    if not d["error"].startswith("RemoteServiceError"): other += 1; continue
    d.update(status="network", refiled=f"error → network {time.strftime('%Y-%m-%d %H:%M')}"); json.dump(d, open(p + ".new", "w")); os.replace(p + ".new", p); n += 1
print(f"refiled {n}; other errors left alone {other}")
