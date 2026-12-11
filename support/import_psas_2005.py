#!/usr/bin/env python3
"""PSAS LV2, 2005-08-20: pressure (10 Hz) and IMU Z (about 100 Hz) from the
team's Gnumeric sheets into the AltOS CSV layout of pyro_fw test_data/altos.

Raw values only; every derived number uses the sheets' own constants:
  pressure kPa = 0.0224468 * (470.734 + ADC)
  IMU Z: pad bias = mean of the first 20 readings; 77 counts per g;
         up is a falling count, so acceleration = -(ADC - bias) / 77 * g
Time zero is the start of boost, 1867.42 s on the flight computer clock
(PSAS timeline). States follow that timeline: boost to burnout at 1872.08,
coast to the first apogee pyro at 1899.90, then drogue: the drogue never
slowed the rocket, and the last packet is at 1936.91, at impact.
"""
import gzip, re, sys, math

T0, BURNOUT, APOGEE_PYRO = 1867.42, 1872.08, 1899.90
G = 9.80665

def cells(path):
    x = gzip.open(path).read().decode()
    rows = {}
    for c, r, attrs, v in re.findall(r'<gnm:Cell Col="(\d+)" Row="(\d+)"([^>]*)>([^<]*)</gnm:Cell>', x):
        rows.setdefault(int(r), {})[int(c)] = v
    return rows

def pa_to_alt(p):
    return 44330.769 * (1.0 - (p / 101325.0) ** 0.190263)

src = sys.argv[1]
P = cells(f'{src}/rocket-pressure.gnumeric')
I = cells(f'{src}/rocket-imu-z.gnumeric')
pres = [(float(r[0]), 0.0224468 * (470.734 + float(r[2])) * 1000.0)
        for k, r in sorted(P.items()) if k > 0 and 0 in r and 2 in r]
imu = [(float(r[0]), float(r[2])) for k, r in sorted(I.items()) if k > 0 and 0 in r and 2 in r]
bias = sum(v for _, v in imu[:20]) / 20.0
acc = [(t, -(v - bias) / 77.0 * G) for t, v in imu]

ground_pa = sum(p for t, p in pres if t < T0 - 1) / max(1, sum(1 for t, p in pres if t < T0 - 1))
ground_alt = pa_to_alt(ground_pa)

rows = []; j = 0; speed = 0.0; last = None
for i, (t, p) in enumerate(pres):
    lo = pres[i - 1][0] if i else t - 0.1
    window = [a for ta, a in acc if lo < ta <= t]
    a = sum(window) / len(window) if window else float('nan')
    tt = t - T0
    st = 'pad' if tt < 0 else 'boost' if t < BURNOUT else 'coast' if t < APOGEE_PYRO else 'drogue'
    if last is not None and tt >= 0 and st in ('boost', 'coast') and not math.isnan(a):
        speed += a * (tt - last)
    last = tt
    alt = pa_to_alt(p)
    rows.append([tt, st, a, p, alt, alt - ground_alt, speed])
for i, r in enumerate(rows):
    k = max(0, i - 5)
    r.append((r[5] - rows[k][5]) / (r[0] - rows[k][0]) if r[0] > rows[k][0] else 0.0)

num = {'pad': 2, 'boost': 3, 'fast': 4, 'coast': 5, 'drogue': 6, 'main': 7, 'landed': 8}
with open(sys.argv[2], 'w') as o:
    o.write('# Comments\n')
    o.write('# PSAS LV2, 2005-08-20, Black Rock NV. Supersonic (pressure-derived peak about 716 m/s); '
            'recovery failed and the rocket came in ballistic. Source: archive.psas.pdx.edu/news/2005-08-20/data/\n')
    o.write('# Pressure 10 Hz, 11 packets dropped in flight. acceleration: IMU Z averaged over each pressure '
            'interval. accel_speed and baro_speed computed in conversion. States from the PSAS timeline, '
            'not a flight computer state log\n')
    o.write('# Product: PSAS LV2 flight computer\n')
    o.write('#version,serial,flight,call,time,clock,rssi,lqi,state,state_name,acceleration,pressure,'
            'altitude,height,accel_speed,baro_speed,temperature,battery_voltage,drogue_voltage,main_voltage\n')
    for t, st, a, p, alt, h, sp, bs in rows:
        a_s = 'nan' if math.isnan(a) else f'{a:.2f}'
        o.write(f'1,0,1,PSAS,{t:.2f},{t:.2f},0,0,{num[st]},{st},{a_s},{p:.2f},{alt:.2f},{h:.2f},{sp:.2f},{bs:.2f},,,,\n')
print('rows', len(rows), 'ground Pa %.0f' % ground_pa, 'imu bias %.1f' % bias)
