# v3 hunt, list C — comparison and false-positive fraction (docs/v3_hunt_plan.md §4–5)

Targets 306. v3 classes: {'likely false positive': 136, 'needs follow-up': 79, 'planet candidate': 58, 'NOT_TESTABLE': 33}.

## False-positive fraction (blind_v3 rates; same model as paper 1 R4)

r = 136/273 scored targets called likely FP; c = 43/79; planets called likely FP = 9/98.

- f (false-positive fraction of the list) = 0.898 (median 0.898; 68% 0.779–1.045; 95% 0.682–1.229)
- expected false-positive share among v3 planet candidates = 0.646 (median 0.660; 68% 0.423–1.000; 95% 0.287–1.000)
- expected false-positive share among needs follow-up = 0.939 (median 0.940; 68% 0.856–1.000; 95% 0.765–1.000)

Assumption: blind_v3's planets and fakes are TOIs TFOPWG already resolved; open and ambiguous (APC) candidates may be harder, so these rates may not carry over — for list C this is the least certain estimate.

