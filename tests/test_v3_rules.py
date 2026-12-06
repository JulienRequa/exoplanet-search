"""docs/v3_rules.md settings block equals the code, and every behaviour sentence holds (scripts/v3_rules_check.py)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))


def test_v3_rules_match_code():
    import v3_rules_check as R
    doc = open(R.DOC).read()
    assert doc[doc.index(R.BEGIN):doc.index(R.END) + len(R.END)] == R.table()


def test_v3_rules_behaviour():
    import v3_rules_check as R
    assert len(R.behaviour()) >= 30
