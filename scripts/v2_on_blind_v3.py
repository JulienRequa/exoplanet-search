"""Frozen v2 (tag v2-freeze) on blind_v3 — run once, after the v3 freeze, on the same 200 stars.

Runs the v2-freeze code itself (pipeline.py, regression.row_for, dev_set.run) from a git
worktree of the tag; nothing of v2 is changed. The only new parts are:
  * the star list: data/blind_v3.csv (md5 checked against scripts/v3_frozen.py), labelled
    "blind FP" / "blind planet" so v2's own dev_set.summary() reads it;
  * two notes around v2's row_for (not inside it): the star being worked on is written to
    OUT/current.txt, and a star the driver lists in OUT/skip.txt (only after it hung the run
    twice) gets an error row "skipped: hung twice" instead of being run.

    python scripts/v2_on_blind_v3.py WORKTREE OUT.csv
"""
import hashlib
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import v3_frozen as F  # noqa: E402  (constants only)


def main(worktree, out):
    out = os.path.abspath(out)
    raw = open(os.path.join(ROOT, F.BLIND_FILE), "rb").read()
    if hashlib.md5(raw).hexdigest() != F.BLIND_MD5:
        sys.exit("Refusing: blind_v3 md5 does not match the lock")
    worktree = os.path.abspath(worktree)
    os.chdir(worktree)                       # v2 reads its own data/ files relative to cwd
    sys.path.insert(0, worktree)
    import pandas as pd
    import dev_set                           # v2-freeze's runner
    b = pd.read_csv(io.BytesIO(raw))
    assert len(b) == F.BLIND_ROWS

    def targets():
        return [(f"TIC {int(r['TIC ID'])}", r["Period (days)"],
                 "blind FP" if r["group"] == "FP" else "blind planet", r["TOI"], r["Comments"])
                for _, r in b.iterrows()]

    d = os.path.dirname(out)
    real = dev_set.row_for

    def noted(star, n, P, hint=False):
        open(os.path.join(d, "current.txt"), "w").write(star + "\n")
        skip = os.path.join(d, "skip.txt")
        if os.path.exists(skip) and star in open(skip).read().split("\n"):
            return {"star": star, "sectors_requested": n, "error": "skipped: hung twice (driver)"}
        return real(star, n, P, hint=hint)

    dev_set.row_for = noted
    dev_set.run(out, which=targets)
    open(os.path.join(d, "current.txt"), "w").write("DONE\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
