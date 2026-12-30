
| Session | Goal | Steps | Input | Output | Cost (USD) | Stop |
|---|---|---|---|---|---|---|
| S2 | Line counts for app/* and sample.csv | 3 | 876 | 124 | 0.00057 | done |
| S2 | Two counts, both results sent | 2 | 502 | - | 0.00031 | done |
| S2 | Same, one result lost | 3 | 792 | - | 0.00045 | done |
## S4: the run survives failures

| Folder | Branch | Stop | Steps | Calls (errors) | USD | Covered | Fixed |
|---|---|---|---|---|---|---|---|
| runs | chore/reports-refactor | done | 3 | 3 (0) | 0.00287 | 2/2 | 1 |
| s4-fail-first | feat/coupon-stacking | done | 3 | 2 (1) | 0.00287 | 4/4 | 0 |
| s4-fail-every | feat/coupon-stacking | done | 3 | 2 (2) | 0.00098 | 0/4 | 0 |
| s4-tiny-budget | fix/stock-race | token budget of 500 spent | 1 | 1 (0) | 0.00022 | 0/4 | 0 |
