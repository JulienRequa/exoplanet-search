# Phase 1b (rule B3) — errata (written 2026-12-19)

docs/design_sibling_B3_2026-12-19.md is locked (600bc24) and is **not** edited. This note lists where the code that
runs does something the locked text says differently. **The code is what runs**, so the report follows the code.

| # | Topic | Locked text says | Code does | Code |
|---|---|---|---|---|
| E1 | B-E1 eclipsing-binary seeds | Seeds 280,000,000 + N·1,000,000 + i (§2, B-E1 row). | EB seeds are 280,000,000 + N·1,000,000 **+ 1,000,000** + i; planet seeds are as written. The extra 1,000,000 is the EB offset built into the reused simulation, so EBs and planets never share a seed. | `sims/density_v3b_sim.py:131` (`seed0 + (0 if kind == "planet" else 1_000_000) + i`), unchanged since 82ea684 (2026-12-04, before the lock); `scripts/sibling_b3_eb.py:159` |

## How it was found
Julien asked (2026-12-19, about 22:45) to check the B-E1 and B-E2 counts against the lock before any results came in.
The counts match (B-E1: 4,000 EBs gated plus 4,000 planets reported; B-E2: 125 of 218 dev fakes redone, drop scored
out of 218). Reading the seed line for that check showed the offset. The EB process was stopped at 4,872 of 8,000
B-E1 stars; nothing was scored and no rule result was computed. B-E2 had not started.

## Results seen
None scored. The only output looked at was the tail of the last written line while confirming the stop was clean
(one simulated star's record), which says nothing about the rule.

## Decision
Julien, 2026-12-19: "Keep the code's seeds." The 4,872 finished simulations are kept and B-E1 resumes from there;
B-E2 then runs as locked.

## Effect on reported numbers
None: the seeds are still fresh draws fixed before the run, from code committed before the lock. Only the description
of the seeds changes.
