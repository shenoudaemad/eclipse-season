# changelog

## v1.0.0 — 2026-12-13

First release.

- A year of a small satellite: circular orbit period, J2 node drift, the sun's
  declination and right ascension, the closed-form eclipse fraction, battery
  state of charge, and one lumped thermal node with solar, albedo, Earth IR,
  internal dissipation, a thermostat heater and radiation to space.
- The page leads with the verdict: survives the year or not, the lowest state
  of charge and the day it happens, the coldest and hottest points.
- Sizing solvers: the smallest battery and array that survive, and the heater
  window that survives (too little freezes, too much drains the battery).
- A year chart with eclipse-season bands, and a beta-angle chart that shows why
  the seasons start and end abruptly.
- `model.py` runs the same model from the command line; `verify.py` checks the
  eclipse closed form against a brute-force 3D shadow test, the thermal steady
  state, battery bookkeeping, monotonicity and the solvers.
