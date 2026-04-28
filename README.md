# Preflop Engine (V1 Scaffold)

This repository currently covers **only the preflop module** of a poker decision engine.

## Scope (What this project is and is not)

### Included in v1 scaffold
- Offline **precomputed preflop chart lookup** workflow scaffolding.
- Preflop spot identification module scaffold.
- Effective/contextual stack modeling module scaffold.
- Stack-bucket interpolation module scaffold.
- Decision orchestration module scaffold.
- Decision logging module scaffold.

### Explicitly excluded in v1 scaffold
- No postflop logic.
- No full poker bot behavior.
- No real-time solver logic or solver integrations.
- No real strategy chart data yet.

## Runtime Concept (target flow)

Runtime input is expected to eventually flow like this:

`game state -> identify preflop spot -> calculate relevant effective/contextual stack -> select nearest stack-bucket charts -> interpolate action frequencies -> return recommended mixed strategy -> log decision`

## Core Assumptions

- Strategies are assumed to be **precomputed offline**.
- Runtime does **not solve poker hands**.
- Runtime only identifies spots, chooses/interpolates charts, and returns frequencies.
- V1 uses **169-hand matrix notation** (not 1,326 exact combos).

Examples of valid hand classes:
- `AA`
- `KK`
- `AKs`
- `AKo`
- `A5s`
- `KQo`
- `76s`
- `22`

## V1 Supported Table Sizes and Positions

Supported table sizes: **2 through 8 players**.

- 2 players: `SB_BTN`, `BB`
- 3 players: `BTN`, `SB`, `BB`
- 4 players: `CO`, `BTN`, `SB`, `BB`
- 5 players: `HJ`, `CO`, `BTN`, `SB`, `BB`
- 6 players: `LJ`, `HJ`, `CO`, `BTN`, `SB`, `BB`
- 7 players: `UTG`, `LJ`, `HJ`, `CO`, `BTN`, `SB`, `BB`
- 8 players: `UTG`, `UTG1`, `LJ`, `HJ`, `CO`, `BTN`, `SB`, `BB`

## V1 Stack Buckets

- `30bb`
- `50bb`
- `75bb`
- `100bb`
- `150bb`
- `200bb`

Runtime interpolation target:
- Clamp below `30bb` to `30bb`.
- Clamp above `200bb` to `200bb`.
- Otherwise linearly interpolate between nearest lower and upper buckets.

## Preflop Chart Families Planned for V1

1. RFI / unopened pot
2. Facing RFI
3. Facing 3-bet
4. Facing 4-bet
5. Blind defense
6. SB vs BB
7. Squeeze spots
8. Cold 4-bet spots
9. Short-stack jam/call spots

## Hard Simplifications

- No postflop.
- No limping strategy.
- No small blind limp strategy.
- If action folds to the small blind, SB plays raise-or-fold only.
- In heads-up, SB is also the button and plays raise-or-fold only.
- All 5-bets are treated as 5-bet all-in.
- No 5-bet non-all-in branches.
- No 6-bet branches.
- No variable sizing trees.

## Fixed Sizing Rules

### RFI sizing
- Button opens to `3bb`.
- Small blind opens to `3bb`.
- Every other position opens to `2.5bb`.

### 3-bet sizing
- In-position 3-bet size is `9bb`.
- Out-of-position 3-bet size is `12bb`.

### Squeeze sizing
- In-position squeeze = `(3 + number_of_cold_callers) × original_open_size_bb`.
- Out-of-position squeeze = `(4 + number_of_cold_callers) × original_open_size_bb`.

### 4-bet sizing
- In-position 4-bet = `2.3 × facing_3bet_size_bb`.
- Out-of-position 4-bet = `2.8 × facing_3bet_size_bb`.

### 5-bet sizing
- All 5-bets are all-in.

## Stack Logic (Planned)

For heads-up or when facing one main villain:

`effective_stack_bb = min(hero_stack_bb, villain_stack_bb)`

For unopened RFI spots with multiple players left to act, planned contextual stack formula:

`context_stack =`
- `0.45 × effective stack vs BB`
- `+ 0.25 × effective stack vs SB`
- `+ 0.20 × average effective stack vs players left behind`
- `+ 0.10 × shortest dangerous stack behind`

## Repository Structure

```text
preflop_engine/
  __init__.py
  charts/
    .gitkeep
  chart_schema.py
  chart_loader.py
  spot_identifier.py
  stack_model.py
  interpolator.py
  decision_engine.py
  logger.py

data/
  charts/
    .gitkeep

tests/
  __init__.py

main.py
requirements.txt
README.md
.gitignore
```

## Python Version

- Python 3.11+

## Future Module Implementations

Future iterations will implement chart loading, spot identification, stack modeling, interpolation, decision engine behavior, and structured logging.
