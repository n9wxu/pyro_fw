# Sonic Boom flight log

A supersonic flight of Sonic Boom, a scratch-built 38 mm minimum-diameter
rocket, on a J435. A barometric flight logger with no accelerometer wrote it
to its `DATA47.TXT`, about 12 times a second.

| File | Motor | What it holds | Flight Data Explorer |
|---|---|---|---|
| `sonic_boom_J435_supersonic_baro.csv` | J435 | launch detect to landing, 3177 m above the pad at 21.05 s. Supersonic: 1084 m in its first 3.0 s (see below) | [open](https://n9wxu.github.io/pyro_fw/flight_explorer.html?file=test_data/data47/sonic_boom_J435_supersonic_baro.csv) |

The table is `time (s)`, `Pressure (Pa)`, `Height (m)` and `event`, time zero
at the logger's launch detect. Pressure is the logged hPa in pascals. Height
is the logged altitude less the logged pad elevation, 1142.31 m.

## Supersonic

The rocket climbed 1084 m in the first 3.0 s after the logger's launch detect,
an average of 361 m/s. The speed of sound there is about 332 m/s (standard
atmosphere; about 350 m/s even on a 35 °C day). The rocket started that span
slow, so its peak speed was well above its average: over Mach 1. Reaching
3177 m in 21 s tells the same story.

Mach also shows in the barometer. From 0.8 to 1.4 s its climb rate drops
to about 75 m/s, then returns above 600 m/s: the pressure around the vent holes
changing through the transonic region, not the rocket slowing.

## What the logger did

Kept as it logged it:

- It began at its own launch detect, already about 21 m up, so there is no
  pad data.
- About 15% of rows repeat the previous pressure: a reading not yet refreshed.
- On some rows the logged altitude lags its pressure by one row.
- 1.4 s of rows are missing after 132.2 s.
- One chute: about 17 m/s from apogee to the ground.
