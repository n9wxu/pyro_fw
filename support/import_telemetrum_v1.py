#!/usr/bin/env python3
"""Decode a TeleMetrum v1.0 (AltOS 0.6) .eeprom dump into an AltOS-style CSV
laid out like pyro_fw's test_data/altos files.

Records used:  F tick ground_accel flight   (boost; time zero)
               A tick accel_raw pres_raw    (sensor sample)
               S tick state 0               (state change)
Ticks are 1/100 s in a 16-bit counter; it wraps every 655.36 s, so ticks are
unwrapped in log order (the log is written in time order).
"""
import sys, math, re

STATES = {0: 'startup', 1: 'idle', 2: 'pad', 3: 'boost', 4: 'fast', 5: 'coast',
          6: 'drogue', 7: 'main', 8: 'landed', 9: 'invalid'}
G = 9.80665

def pres_pa(raw):
    # MP3H6115A on an 11-bit-effective ADC, as AltOS converts it.
    return ((raw / 16.0) / 2047.0 + 0.095) / 0.009 * 1000.0

def pa_to_alt(p):
    # International Standard Atmosphere, troposphere (all of these flights).
    return 44330.769 * (1.0 - (p / 101325.0) ** 0.190263)

def main(src, dst, cal_plus=None, cal_minus=None, title=''):
    lines = open(src).read().splitlines()
    cfg = {}
    for l in lines:
        m = re.match(r'Accel cal \+1g: (\d+) -1g: (\d+)', l)
        if m: cal_plus, cal_minus = int(m[1]), int(m[2])
        for key in ('Main deploy', 'Apogee delay', 'Callsign', 'Config version'):
            if l.startswith(key + ':'): cfg[key] = l.split(':', 1)[1].strip()
        m = re.match(r'(manufacturer|product|serial-number|software-version)\s+(.*)', l)
        if m: cfg[m[1]] = m[2]
    if cal_plus is None:
        sys.exit('no accel calibration in the file; pass one')
    recs = [l.split() for l in lines if re.match(r'^[AFS] +[0-9a-f]+ ', l)]

    # unwrap ticks in log order
    prev = None; base = 0; out = []
    for r in recs:
        t = int(r[1], 16)
        # The F record and the pad buffer are written a little out of order,
        # so only a large drop is a wrap of the counter.
        if prev is not None and t < prev - 32768: base += 65536
        prev = t
        out.append((r[0], base + t, r[2:]))
    f = next(o for o in out if o[0] == 'F')
    t0, ground_accel, flight = f[1], int(f[2][0], 16), int(f[2][1])
    cpg = (cal_minus - cal_plus) / 2.0

    samples = [(tk, int(v[0], 16), int(v[1], 16)) for k, tk, v in out if k == 'A']
    states = [(tk, int(v[0], 16)) for k, tk, v in out if k == 'S']
    samples.sort(key=lambda s: s[0])
    pad = [pres_pa(p) for tk, a, p in samples if tk < t0]
    ground_pa = sum(pad) / len(pad)
    ground_alt = pa_to_alt(ground_pa)

    rows = []; speed = 0.0; last_t = None; si = 0; state = 'pad'
    h_hist = []
    for tk, a, p in samples:
        t = (tk - t0) / 100.0
        while si < len(states) and states[si][0] <= tk:
            state = STATES.get(states[si][1], 'invalid'); si += 1
        if tk < t0: state_now = 'pad'
        else: state_now = state
        acc = (ground_accel - a) / cpg * G
        pa = pres_pa(p); alt = pa_to_alt(pa); h = alt - ground_alt
        if last_t is not None and t >= 0 and state_now in ('boost', 'fast', 'coast'):
            speed += acc * (t - last_t)
        last_t = t
        rows.append([t, state_now, acc, pa, alt, h, speed])
    # baro speed: slope of height over a 0.5 s window
    ts = [r[0] for r in rows]; hs = [r[5] for r in rows]
    j0 = 0
    for i, r in enumerate(rows):
        while ts[i] - ts[j0] > 0.5: j0 += 1
        r.append((hs[i] - hs[j0]) / (ts[i] - ts[j0]) if ts[i] > ts[j0] else 0.0)

    head = ('version,serial,flight,call,time,clock,rssi,lqi,state,state_name,acceleration,'
            'pressure,altitude,height,accel_speed,baro_speed,temperature,battery_voltage,'
            'drogue_voltage,main_voltage')
    num = {v: k for k, v in STATES.items()}
    with open(dst, 'w') as o:
        o.write('# Comments\n')
        if title: o.write(f'# {title}\n')
        o.write(f'# Converted from {src.split("/")[-1]} by support/import_telemetrum_v1.py (raw A/F/S records; '
                f'ticks unwrapped; accel cal +1g {cal_plus} -1g {cal_minus})\n')
        o.write(f'# accel_speed integrates acceleration from boost; baro_speed is a 0.5 s height slope; '
                f'both computed in conversion, not logged\n')
        o.write(f'# Config version: {cfg.get("Config version", "")}\n')
        o.write(f'# Main deploy: {cfg.get("Main deploy", "").split()[0] if cfg.get("Main deploy") else ""}\n')
        o.write(f'# Apogee delay: {cfg.get("Apogee delay", "").split()[0] if cfg.get("Apogee delay") else ""}\n')
        o.write(f'# Callsign: {cfg.get("Callsign", "").strip(chr(34))}\n')
        o.write(f'# Manufacturer: {cfg.get("manufacturer", "")}\n')
        o.write(f'# Product: {cfg.get("product", "")}\n')
        o.write(f'# Serial number: {cfg.get("serial-number", "")}\n')
        o.write(f'# Software version: {cfg.get("software-version", "")}\n')
        o.write('#' + head + '\n')
        ser = cfg.get('serial-number', '0')
        for t, st, acc, pa, alt, h, sp, bs in rows:
            o.write(f'1,{ser},{flight},KD7SQG,{t:.2f},{t:.2f},0,0,{num[st]},{st},{acc:.2f},'
                    f'{pa:.2f},{alt:.2f},{h:.2f},{sp:.2f},{bs:.2f},,,,\n')
    print(dst, 'rows', len(rows), 'ground Pa %.0f' % ground_pa)

if __name__ == '__main__':
    a = sys.argv
    cp = int(a[3]) if len(a) > 4 else None
    cm = int(a[4]) if len(a) > 4 else None
    main(a[1], a[2], cp, cm, title=a[5] if len(a) > 5 else '')
