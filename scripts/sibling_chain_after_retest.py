"""Start the sibling search when the phase-1c re-test ends, by the locked run order (Julien, 2026-12-21:
docs/design_sibling_search_run_2026-12-20.md §7; design_sibling_B3b §5):
  all of B-S2, B-S3, B-H pass (B-H does not block)  → sibling search with B3b;
  any fails                                         → sibling search with frozen v3, with a dated S3 deviation note
                                                      in DEVLOG (the density-only tag is applied by the driver);
  anything off (errors, crash, mismatch with a lock) → start nothing; write CHAIN_HELD with the reasons; exit 10.
Counts only; no star is named. Commits the re-test's public results (and the deviation note) locally; never pushes.

    nohup python scripts/sibling_chain_after_retest.py &
"""
import os, sys, json, time, subprocess, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "results/sibling_injtest_1c")
OUT = os.path.join(ROOT, "results/sibling_search")
PY = sys.executable
LOCK_1C = os.path.join(ROOT, "docs/sibling_injection_test_1c.lock")
GIT_TAIL = "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"


def log(m):
    os.makedirs(OUT, exist_ok=True)
    line = f"{time.strftime('%Y-%m-%d %H:%M')} chain: {m}"
    print(line, flush=True)
    open(os.path.join(OUT, "chain.log"), "a").write(line + "\n")


def retest_running():
    return subprocess.run(["pgrep", "-f", "sibling_injtest_1c.py run"], capture_output=True).returncode == 0


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def checks():
    """→ (list of 'off' reasons, rules dict or None)."""
    off = []
    rf = os.path.join(R, "rules_final.json")
    if not os.path.exists(rf):
        return ["no rules_final.json (the re-test did not reach its scorer: crash or early exit)"], None
    res = json.load(open(rf))
    fin, stp = os.path.exists(os.path.join(R, "FINISHED")), os.path.exists(os.path.join(R, "STOPPED"))
    if fin == stp:
        off.append(f"FINISHED={fin} STOPPED={stp} (exactly one expected)")
    if stp and not open(os.path.join(R, "STOPPED")).read().split(" ", 2)[-1].startswith("a re-test rule failed"):
        off.append("STOPPED for a reason other than a rule result")
    if res.get("failed_items", 1) != 0:
        off.append(f"failed injection items: {res.get('failed_items')}")
    if res["B_S3"].get("errors", 1) != 0:
        off.append(f"B3b vetting errors: {res['B_S3'].get('errors')}")
    if res["B_H"]["frozen_S3"].get("errors", 1) != 0:
        off.append(f"frozen v3 vetting errors: {res['B_H']['frozen_S3'].get('errors')}")
    if res.get("stars") != 100 or res.get("injections") != 6000:
        off.append(f"stars {res.get('stars')} (100 expected), injections {res.get('injections')} (6000 expected)")
    sel = json.load(open(os.path.join(R, "selection.json"))) if os.path.exists(os.path.join(R, "selection.json")) else {}
    if sel.get("selected") != 100:
        off.append(f"selection {sel.get('selected')}")
    lock = {}
    for line in open(LOCK_1C):
        w = line.split()
        if len(w) >= 2 and len(w[1]) == 32:
            lock[w[0]] = w[1]
    for line in open(os.path.join(R, "RUN_STARTED")):
        d = json.loads(line.split(" ", 2)[2].replace("'", '"'))
        for f, h in d.items():
            if f in lock and lock[f] != h:
                off.append(f"re-test ran {f} with md5 {h[:8]}, lock says {lock[f][:8]}")
    g = subprocess.run([PY, "-c", "import sys; sys.path.insert(0,'scripts'); import sibling_search_run as S; S.guards()"],
                       cwd=ROOT, capture_output=True, text=True)
    if g.returncode != 0:
        off.append("md5 guards: " + (g.stderr or g.stdout).strip()[-300:])
    return off, res


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True)


def main():
    log("waiting for the re-test driver to end")
    while retest_running():
        time.sleep(60)
    time.sleep(30)
    off, res = checks()
    if off:
        open(os.path.join(OUT, "CHAIN_HELD"), "w").write(time.strftime("%Y-%m-%d %H:%M") + "\n" + "\n".join(off) + "\n")
        log("HELD (anything off): " + " | ".join(off))
        sys.exit(10)
    ok = bool(res["B_S2"]["PASS"] and res["B_S3"]["PASS"] and not res["B_H"]["blocks"])
    clf = "b3b" if ok else "frozen"
    summ = (f"B-S2 {'PASS' if res['B_S2']['PASS'] else 'FAIL'} ({res['B_S2']['value']:.4f}, n {res['B_S2']['n']}); "
            f"B-S3 {'PASS' if res['B_S3']['PASS'] else 'FAIL'} ({res['B_S3']['value']:.4f}, n {res['B_S3']['n']}); "
            f"B-H {'blocks' if res['B_H']['blocks'] else 'does not block'} (frozen S3 {res['B_H']['frozen_S3']['value']:.4f})")
    log(summ + f" → classifier {clf}")
    git("add", "results/sibling_injtest_1c")
    git("commit", "-q", "-m", f"phase 1c re-test results (counts only): {summ}" + GIT_TAIL)
    if not ok:
        note = (f"\n## {time.strftime('%Y-%m-%d %H:%M')} — S3 deviation (sibling search runs with frozen v3)\n\n"
                f"Written by scripts/sibling_chain_after_retest.py from the locked order, before any search result.\n"
                f"- Phase-1c re-test: {summ}. Not all of B-S2, B-S3, B-H passed, so B3b is dropped and the sibling search\n"
                f"  runs with frozen v3 (design_sibling_B3b §5; design_sibling_search_run §2, §7).\n"
                f"- Deviation: S3 failed under frozen v3 in phase 1 (10.05% > 10%). With frozen v3, about 1 in 10 real\n"
                f"  shallow planets in the search may be called \"likely false positive\". Reported as a limitation, not fixed.\n"
                f"- Density-only tag on: frozen v3 \"likely false positive\" whose only strong failure is \"density FAIL\" →\n"
                f"  \"density-only, re-vet with v4\" (bookkeeping, private/; verdicts unchanged).\n")
        open(os.path.join(ROOT, "DEVLOG.md"), "a").write(note)
        git("add", "DEVLOG.md")
        git("commit", "-q", "-m", "DEVLOG: S3 deviation note; sibling search runs with frozen v3 (locked order)" + GIT_TAIL)
    os.makedirs(OUT, exist_ok=True)
    lf = open(os.path.join(OUT, "driver.out"), "a")
    p = subprocess.Popen(["caffeinate", "-i", PY, "scripts/sibling_search_run.py", "run", clf], cwd=ROOT,
                         stdout=lf, stderr=subprocess.STDOUT, start_new_session=True)
    time.sleep(60)
    if p.poll() is not None:
        log(f"search driver exited at once (code {p.returncode}); see results/sibling_search/driver.out")
        sys.exit(11)
    open(os.path.join(OUT, "CHAIN_STARTED"), "w").write(f"{time.strftime('%Y-%m-%d %H:%M')} {clf} pid {p.pid}\n")
    log(f"sibling search started with {clf} (pid {p.pid})")


if __name__ == "__main__":
    main()
