# PSAS flight logs

Supersonic flights of the Portland State Aerospace Society's LV2 rockets, from
the logs PSAS published at archive.psas.pdx.edu. These are the only real
supersonic flights in `test_data/`.

| File | Flown | Motor | What it holds | Flight Data Explorer |
|---|---|---|---|---|
| `psas_lv2c_2010-06-27_N2000W_mach1.1.csv` | 2010-06-27 | Aerotech N2000W | TeleMetrum v1.0, 100 Hz, pad to landing. Mach 1.1: the barometer reads 1200 m falling to 866 m at 4.0 to 4.5 s while the rocket climbs | [open](https://n9wxu.github.io/pyro_fw/flight_explorer.html?file=test_data/psas/psas_lv2c_2010-06-27_N2000W_mach1.1.csv) |
| `psas_lv2c_2010-06-27_N2000W_mach1.1_ARTS2.csv` | 2010-06-27 | Aerotech N2000W | the same flight's second flight computer, a G-Wiz ARTS2: heights only, the same dip | [open](https://n9wxu.github.io/pyro_fw/flight_explorer.html?file=test_data/psas/psas_lv2c_2010-06-27_N2000W_mach1.1_ARTS2.csv&file=test_data/psas/psas_lv2c_2010-06-27_N2000W_mach1.1.csv) |
| `psas_lv2.3_2010-10-17_N2850_mach1.2.csv` | 2010-10-17 | CTI N2850 | the same TeleMetrum (serial 221), pad to landing. A dip entering Mach at 4.5 to 5.0 s and another leaving it at 7.0 to 7.5 s | [open](https://n9wxu.github.io/pyro_fw/flight_explorer.html?file=test_data/psas/psas_lv2.3_2010-10-17_N2850_mach1.2.csv) |
| `psas_lv2_2005-08-20_supersonic_ballistic.csv` | 2005-08-20 | | the PSAS flight computer, pressure at 10 Hz and IMU Z. About 700 m/s; the pyros fired but recovery failed, and the log ends at a ballistic impact near 210 m/s | [open](https://n9wxu.github.io/pyro_fw/flight_explorer.html?file=test_data/psas/psas_lv2_2005-08-20_supersonic_ballistic.csv) |

The three TeleMetrum-style files are laid out as `test_data/altos/` is, column
for column, so `test_altos_flights.c` reads them; the ARTS2 file is a plain
table. Time zero is boost in each.

## How they were made

- The two 2010 files are decoded from the raw `.eeprom` dumps by
  `support/import_telemetrum_v1.py`. AltOS 0.6 counts ticks in 16 bits, which
  wrap every 655.36 s; AltosUI 1.9.17 reads the wrap in the October log as a
  jump back in time, so the script reads the records itself. On the June log
  it agrees with AltosUI on every state change, and on apogee within 0.3 m.
  The June dump has no accelerometer calibration, so it uses October's from
  the same board. `accel_speed` and `baro_speed` are worked out in the
  conversion, not logged.
- The 2005 file is the raw pressure and IMU counts from PSAS's spreadsheets,
  through their own constants, by `support/import_psas_2005.py`. Its state
  names follow PSAS's published timeline; that flight computer logged none.

## Against AltOS's apogee

AltOS 0.6 fired its drogue about 2.5 s after the barometer's peak on both 2010
flights, so the first drogue row is not a good reference apogee for them:
`test_altos_flights.c`'s window would fail a board that is right. Their
accelerometer is no better reference either: its calibration and mounting are
uncertain, and its speed reaches zero 5 to 8 s early.

## Licence

PSAS publishes its work as open source. Its pages state no licence for these
logs.
