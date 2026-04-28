# Canonical Preflop CSV Format

## Purpose

The canonical preflop CSV format is a normalized bridge format used to import preflop strategy data into this project's `PreflopChart` JSON schema.

This format is intended to sit between upstream tooling (such as HRC Pro exports or solver exports) and the internal chart JSON files consumed by the preflop engine.

## Shape

This CSV is **row-per-hand-action-frequency**:
- each row represents one hand (`hand`), one action (`action`), and the action frequency (`frequency`) for a specific chart context.

## Required columns

- `players`
- `stack_bucket_bb`
- `spot_type`
- `hero_position`
- `hand`
- `action`
- `frequency`

## Optional metadata columns

- `villain_position`
- `facing_action`
- `open_size_bb`
- `three_bet_size_bb`
- `four_bet_size_bb`
- `squeeze_size_bb`
- `sizing_rule`
- `in_position`
- `number_of_cold_callers`

## Example (RFI)

```csv
players,stack_bucket_bb,spot_type,hero_position,villain_position,facing_action,open_size_bb,three_bet_size_bb,four_bet_size_bb,squeeze_size_bb,sizing_rule,in_position,number_of_cold_callers,hand,action,frequency
6,100,RFI,BTN,,,3.0,,,,BTN_RFI_FIXED_3BB,,0,A5s,raise_3bb,0.90
6,100,RFI,BTN,,,3.0,,,,BTN_RFI_FIXED_3BB,,0,A5s,fold,0.10
6,100,RFI,BTN,,,3.0,,,,BTN_RFI_FIXED_3BB,,0,AA,raise_3bb,1.00
```

## Notes

- Native HRC/solver exports are often not in this exact normalized shape.
- Upstream exports may require manual or scripted transformation before using the canonical CSV importer.
