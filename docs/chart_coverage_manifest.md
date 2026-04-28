# Chart Coverage Manifest

## Why coverage validation matters

Coverage validation answers a structural question: *do we have the expected chart files for the spots we claim to support?*

This protects the preflop engine from silent gaps in offline precomputed data. If expected chart keys are missing, validation reports exactly which keys are absent. If unexpected chart keys are present, validation reports those as extras.

Coverage validation is about chart presence and key metadata only. It does **not** evaluate poker quality, EV quality, exploitability, or strategy soundness.

## Current first target: RFI coverage only

The first manifest target is **RFI** (raise first in) spots.

Expected RFI coverage currently includes:

- Table sizes: **2-max through 8-max**
- Positions: **all valid positions for each table size**
- Stack buckets (bb): **30, 50, 75, 100, 150, 200**
- Spot metadata:
  - `spot_type = "RFI"`
  - `villain_position = None`
  - `number_of_cold_callers = 0`
  - open size derived from fixed sizing rules (`3.0` for BTN/SB/SB_BTN, otherwise `2.5`)

Position combinations across 2-8 players total **35**. With 6 stack buckets, expected RFI chart count is:

- **35 × 6 = 210 charts**

## Future coverage targets

Future manifests are expected to add coverage targets for:

- Facing RFI
- Facing 3-bet
- Facing 4-bet
- Blind defense
- SB vs BB
- Squeeze
- Cold 4-bet
- Jam/call spots

As above, coverage validation should remain a key-level/file-level check. It is not solver logic and not a strategy evaluator.
