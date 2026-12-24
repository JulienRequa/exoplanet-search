# EB search round 2: build checks (2026-12-24, before the lock; counts only)

Synthetic light curves and dev stars only. No test or run star was used.

- `fb_simulation.py` / `.out`: F-b as drafted vs corrected (design §12.9a). White noise, 3 sectors.
  Drafted: 126 of 375 correct periods wrongly changed; 127 of 180 sub-multiples fixed.
  Corrected: 0 of 375 wrongly changed; 175 of 180 fixed.
- `eccentric_synthetic.py` / `.out`: the full new search on synthetic binaries (design §12.6, §12.9b). Three
  eccentric binaries (secondaries at φ 0.35, 0.62 and 0.71, longer, shorter and shallow) → EB-2, right P and φ2.
  Circular unequal → EB-2. Equal twins → EB-T. Noise → nothing.
- Dev stars (24 from dev_v3; 21 with data: 9 TFOPWG FPs, 12 planets), all switches on, vs round 1:

  | | round 1 | round 2 build |
  |---|---|---|
  | planets classed EB-2/EB-T/EB-1 | 1 of 12 | 0 of 12 |
  | FPs classed EB-2/EB-T/EB-1 | 5 of 9 | 3 of 9 |

  The two FPs no longer called binary were EB-2 only through period doubling. Time per star was unchanged.
