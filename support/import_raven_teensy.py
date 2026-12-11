#!/usr/bin/env python3
"""Featherweight Raven (FIP .csv export) and HMC Teensy logger (.TXT) flight
logs into plain tables the flight explorer reads:

    time (s), Pressure (Pa), Height (m), Acceleration (m/s²), event

Pressure is the logger's own barometer reading. Height is the standard
atmosphere from the pad pressure. Acceleration is the axial accelerometer with the pad reading taken
away, so it reads about zero at rest, as AltOS does. Time zero is launch.
"""
import sys, bisect, statistics

G = 9.80665

def isa_h(p, p0):
    return 44330.769 * (1 - (p / 101325.0) ** 0.190263) - 44330.769 * (1 - (p0 / 101325.0) ** 0.190263)

def nearest(ts, vs, t):
    i = bisect.bisect_left(ts, t)
    if i == 0: return vs[0]
    if i == len(ts): return vs[-1]
    return vs[i] if ts[i] - t < t - ts[i - 1] else vs[i - 1]

def raven(path):
    lines = open(path, errors='replace').read().splitlines()
    head = lines[0].split(',')
    cols = {}
    for i, h in enumerate(head):
        if h.startswith('Time@'): cols[h[5:]] = (i, i + 1)
    def series(name):
        ti, vi = cols[name]; out = []
        for l in lines[1:]:
            f = l.split(',')
            if len(f) > vi and f[ti] != '' and f[vi] != '':
                try: out.append((float(f[ti]), float(f[vi])))
                except ValueError: pass
        out.sort(); return out
    baro = series('Baro (Atm)'); agl = series('[Altitude (Baro-Ft-AGL)]'); ax = series('Axial Accel (Gs)')
    pad_g = statistics.median(v for t, v in ax[:20])   # the log starts about 0.2 s before liftoff
    launch = next(t for t, v in ax if v - pad_g > 3.0)
    p0 = statistics.median(v for t, v in baro[:3]) * 101325.0
    at, av = [t for t, _ in ax], [v for _, v in ax]
    gt, gv = [t for t, _ in agl], [v for _, v in agl]
    rows = []
    for t, atm in baro:
        # The Raven's bracketed altitude holds its peak, so height comes from pressure.
        rows.append((t - launch, atm * 101325.0, isa_h(atm * 101325.0, p0), (nearest(at, av, t) - pad_g) * G))
    return rows

def teensy(path):
    ms, lis = [], []
    for l in open(path, errors='replace'):
        f = [x.strip() for x in l.split(',')]
        try:
            if f[0] == 'MS5' and len(f) >= 7: ms.append((int(f[2]) / 1e6, float(f[6])))
            elif f[0] == 'LIS' and len(f) >= 9: lis.append((int(f[2]) / 1e6, float(f[6])))  # y: axial
        except ValueError: pass
    pad_g = statistics.median(v for t, v in lis[:500])
    # launch: axial held above 4 g for 20 ms
    launch = None
    for i in range(len(lis)):
        if lis[i][1] - pad_g > 4 and all(lis[j][1] - pad_g > 2 for j in range(i, min(i + 20, len(lis)))):
            launch = lis[i][0]; break
    p0 = statistics.median(p for t, p in ms if launch - 5 < t < launch - 0.2)
    lt, lv = [t for t, _ in lis], [v for _, v in lis]
    return [(t - launch, p, isa_h(p, p0), (nearest(lt, lv, t) - pad_g) * G) for t, p in ms]

def write(rows, dst, notes, events):
    with open(dst, 'w') as o:
        for n in notes: o.write(f'# {n}\n')
        o.write('time (s),Pressure (Pa),Height (m),Acceleration (m/s²),event\n')
        ev = sorted(events)
        for t, p, h, a in rows:
            name = ''
            while ev and ev[0][0] <= t: name = ev.pop(0)[1]
            o.write(f'{t:.4f},{p:.1f},{h:.2f},{a:.2f},{name}\n')
    print(dst, len(rows), 'rows', 'min P %.0f' % min(r[1] for r in rows), 'max h %.1f' % max(r[2] for r in rows))

if __name__ == '__main__':
    kind, src, dst = sys.argv[1:4]
    notes = sys.argv[4].split('|') if len(sys.argv) > 4 else []
    rows = raven(src) if kind == 'raven' else teensy(src)
    write(rows, dst, notes, [(0.0, 'LAUNCH')])
