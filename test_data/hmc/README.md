# Harvey Mudd flight logs

Off-nominal flights from the flight data of Harvey Mudd College's E178
high-power rocketry course (pages.hmc.edu/spjut/AdvRoc/FlightData.md.html),
with one nominal flight of the same rocket to compare.

| File | Flown | Motor | What it holds | Flight Data Explorer |
|---|---|---|---|---|
| `hmc_topshot_2017-12-14_E9-6_CATO_raven.csv` | 2017-12-14 | E9-6 | Estes Top Shot, Featherweight Raven. The motor failed (a CATO): about 4 m up and back | [open](https://n9wxu.github.io/pyro_fw/flight_explorer.html?file=test_data/hmc/hmc_topshot_2017-12-14_E9-6_CATO_raven.csv) |
| `hmc_topshot_2017-12-14_E12-6_nominal_raven.csv` | 2017-12-14 | E12-6 | the same rocket and Raven, a nominal flight to 308 m | [open](https://n9wxu.github.io/pyro_fw/flight_explorer.html?file=test_data/hmc/hmc_topshot_2017-12-14_E12-6_nominal_raven.csv) |
| `hmc_minidx3_2021-04-10_G138T_shred_maxQ_ms5611.csv` | 2021-04-10 | G138T-14 | Madcow Mini DX3, a Teensy logger with an MS5611. The rocket broke up at max-Q; the log ends 1 s after launch, still climbing, after 64 s on the pad | [open](https://n9wxu.github.io/pyro_fw/flight_explorer.html?file=test_data/hmc/hmc_minidx3_2021-04-10_G138T_shred_maxQ_ms5611.csv) |

Each is a plain table: `time (s)`, `Pressure (Pa)`, `Height (m)`,
`Acceleration (m/s²)` and `event`, time zero at launch. Pressure is the
logger's own reading. Height is worked out from it with the standard
atmosphere, since the Raven's own baro altitude column holds its peak.
Acceleration is the axial accelerometer less its pad reading, as AltOS logs
it. `support/import_raven_teensy.py` made them from the course's Raven `.csv`
exports and the logger's `.TXT`.

## Licence

The course pages state no licence for these logs.
