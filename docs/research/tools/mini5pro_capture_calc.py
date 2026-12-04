#!/usr/bin/env python3
"""DJI Mini 5 Pro 12 MP stills capture calculator (planning values; all outputs are derived [D]).

Geometry source: DJI spec (FOV 84 deg diagonal, 24 mm equiv., 12 MP = 4096x3072, 4:3).
Timed Shot minimum interval 12 MP = 2 s (DJI spec). Rolling-shutter readout is NOT published
for the Mini 5 Pro: default 20 ms (Mini 4 Pro 12 MP proxy, 16-21 ms); ODM's unknown-camera default is 30 ms.

Usage examples:
  python3 mini5pro_capture_calc.py                      # table for 30..120 m, 80/70 and 85/80
  python3 mini5pro_capture_calc.py --agl 60 --front 80 --side 70 --interval 2 --site 200 200
  python3 mini5pro_capture_calc.py --agl 60 --site 200 200 --orbit-radius 40 60 80 --orbit-agl 25 40 60
"""
import argparse, math

W_PX, H_PX = 4096, 3072
DFOV_DEG = 84.0

def geometry(agl):
    diag = 2 * agl * math.tan(math.radians(DFOV_DEG / 2))
    fw = diag * W_PX / math.hypot(W_PX, H_PX)   # across-track (long side)
    fh = diag * H_PX / math.hypot(W_PX, H_PX)   # along-track (short side, nose-forward nadir)
    return fw, fh, fw / W_PX                     # footprint W, H (m), GSD (m/px)

IFOV = 2 * math.atan(math.tan(math.radians(DFOV_DEG / 2)) * W_PX / math.hypot(W_PX, H_PX)) / W_PX  # rad/px, approx

def strip(agl, front, side, interval, readout, shutter):
    fw, fh, gsd = geometry(agl)
    spacing = fh * (1 - front / 100)
    line = fw * (1 - side / 100)
    vmax = spacing / interval
    skew = vmax * readout / gsd
    blur = vmax * shutter / gsd
    v1px = gsd / readout
    return dict(agl=agl, gsd_cm=gsd * 100, fw=fw, fh=fh, spacing=spacing, line=line, vmax=vmax,
                skew_px=skew, blur_px=blur, v_1px=v1px, stop_needed=skew > 1)

def grid(site_x, site_y, agl, front, side, buffer_lines=1):
    r = strip(agl, front, side, 2, 0.02, 0.001)
    n_lines = math.ceil(site_x / r['line']) + 1 + 2 * buffer_lines
    width_used = (n_lines - 1) * r['line']
    n_per_line = math.ceil(site_y / r['spacing']) + 1
    photos = n_lines * n_per_line
    path = n_lines * site_y + (n_lines - 1) * r['line']
    return n_lines, n_per_line, photos, path, r

TURN_S = 8.0  # assumption: s lost per line-end turn in moving capture
JPEG_MB = 10.9  # measured median, Mini 5 Pro 12 MP JPEG, n=951 (Matt1Up HF dataset, Aug 2026)
RAW_MB = 25.0   # planning value (MavicMapper), not measured
WP_CAP = 200   # DJI Fly hard cap per mission (in-app planner refuses more; Skyplanr, Litchi forum)
WP_SOFT = 120  # DroneTM: RC 2 / low-end devices struggle above ~120 waypoints

def stop_leg_time(spacing, v, accel, hold):
    """12 MP stop-and-shoot time for one photo leg: accelerate, cruise, decelerate, hold.
    Trapezoid: t = S/v + v/a + hold; triangular if S < v^2/a: t = 2*sqrt(S/a) + hold.
    hold = waypoint hover + settle (>= 12 MP 2 s camera cycle is satisfied by the leg itself)."""
    if spacing >= v * v / accel:
        t = spacing / v + v / accel
    else:
        t = 2 * math.sqrt(spacing / accel)
    return t + hold

def split_flights(blocks, cap_s, wp_cap=WP_CAP):
    """blocks: list of (name, n_photos, sec_per_photo, fixed_s). Greedy split, never mixing blocks.
    Returns list of (block, waypoints, minutes)."""
    out = []
    for name, n, spp, fixed in blocks:
        per_flight = max(1, min(wp_cap, int((cap_s - fixed) // spp)))
        k = math.ceil(n / per_flight)
        base = n // k; extra = n % k
        for i in range(k):
            m = base + (1 if i < extra else 0)
            out.append((name, m, (m * spp + fixed) / 60))
    return out

def grid_time(path, photos, mode, v, interval, stop_s, transit_v, n_lines=0):
    if mode == 'moving':
        return path / v + n_lines * TURN_S
    # stop-per-photo: transit between stops + per-photo stop overhead
    return path / transit_v + photos * stop_s

def orbit(radius, agl, n, interval, readout, stop_s):
    circ = 2 * math.pi * radius
    v = circ / (n * interval)
    slant = math.hypot(radius, agl)
    skew = v * readout / (slant * IFOV)
    return dict(radius=radius, agl=agl, n=n, v=v, t_moving=n * interval, slant=slant, skew_px=skew,
                t_stop=n * stop_s + circ / 3.0)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--agl', type=float, nargs='*', default=[30, 40, 60, 80, 100, 120])
    ap.add_argument('--front', type=float, default=None)
    ap.add_argument('--side', type=float, default=None)
    ap.add_argument('--interval', type=float, default=2.0, help='s (12 MP Timed Shot min = 2)')
    ap.add_argument('--readout', type=float, default=0.020, help='rolling-shutter readout s (assumption)')
    ap.add_argument('--shutter', type=float, default=1/1000)
    ap.add_argument('--stop-s', type=float, default=None, help='OLD flat per-stop overhead (6 s ~ 50 MP-era figure); if set, overrides the 12 MP leg model')
    ap.add_argument('--transit-v', type=float, default=5.0, help='cruise m/s between stops (assumption)')
    ap.add_argument('--accel', type=float, default=2.0, help='m/s^2 accel/decel in waypoint legs (ASSUMPTION)')
    ap.add_argument('--hold', type=float, default=1.5, help='s hover+settle at each 12 MP photo waypoint (ASSUMPTION: 1 s hover + 0.5 s settle)')
    ap.add_argument('--site', type=float, nargs=2, default=None, metavar=('X', 'Y'))
    ap.add_argument('--oblique-grids', type=int, default=2)
    ap.add_argument('--orbit-radius', type=float, nargs='*', default=[])
    ap.add_argument('--orbit-agl', type=float, nargs='*', default=[])
    ap.add_argument('--orbit-n', type=int, default=36)
    ap.add_argument('--batt-min', type=float, default=20.0, help='usable mission minutes per battery')
    ap.add_argument('--overhead-min', type=float, default=3.0, help='takeoff/climb/RTH/land per flight')
    a = ap.parse_args()
    overlaps = [(a.front, a.side)] if a.front else [(80, 70), (85, 80)]

    print(f"interval={a.interval}s readout={a.readout*1000:.0f}ms shutter=1/{round(1/a.shutter)}")
    print("AGL  GSDcm  FPw  FPh | ovl   spacing line  vmax  skew@vmax blur@vmax v(1px skew) stop?")
    for agl in a.agl:
        for f, s in overlaps:
            r = strip(agl, f, s, a.interval, a.readout, a.shutter)
            print(f"{agl:4.0f} {r['gsd_cm']:5.2f} {r['fw']:5.1f} {r['fh']:5.1f} | {f:.0f}/{s:.0f} {r['spacing']:6.1f} {r['line']:5.1f} "
                  f"{r['vmax']:5.2f} {r['skew_px']:7.1f}px {r['blur_px']:6.2f}px {r['v_1px']:6.2f} {'YES' if r['stop_needed'] else 'no'}")

    if a.site:
        agl = a.agl[0] if len(a.agl) == 1 else 60
        f, sd = overlaps[0]
        cap_s = (a.batt_min - a.overhead_min) * 60
        nl, npl, ph, path, r = grid(a.site[0], a.site[1], agl, f, sd)
        if a.stop_s is not None:
            spp_grid = r['spacing'] / a.transit_v + a.stop_s
            model = f"flat {a.stop_s:.1f} s/stop + transit (old 50 MP-era figure)"
        else:
            spp_grid = stop_leg_time(r['spacing'], a.transit_v, a.accel, a.hold)
            model = f"12 MP leg model: S/v + v/a + hold, v={a.transit_v} a={a.accel} hold={a.hold}"
        turn_fixed = nl * TURN_S  # line-end turns per grid
        print(f"\nSite {a.site[0]:.0f} x {a.site[1]:.0f} m at {agl:.0f} m AGL, {f:.0f}/{sd:.0f} (+1 line buffer each side)")
        print(f"  grid: {nl} lines x {npl} = {ph} photos/grid; stop-per-photo {spp_grid:.1f} s/photo [{model}]")
        orbits = []
        for rad, oagl in zip(a.orbit_radius, a.orbit_agl):
            o = orbit(rad, oagl, a.orbit_n, a.interval, a.readout, 6.0)
            arc = 2 * math.pi * rad / a.orbit_n
            spp_o = (arc / 3.0 + a.stop_s) if a.stop_s is not None else stop_leg_time(arc, 3.0, a.accel, a.hold)
            orbits.append((rad, oagl, o, spp_o))
        # moving option
        t_move_grid = path / r['vmax'] + turn_fixed
        # hybrid nadir: moving at 85% front
        rh = strip(agl, 85, sd, a.interval, a.readout, a.shutter)
        nph_h = nl * (math.ceil(a.site[1] / rh['spacing']) + 1)
        t_h_nadir = path / rh['vmax'] + turn_fixed
        grids = 1 + a.oblique_grids
        plans = {
            'moving (timed 2 s)': [(f'grid{g}', ph, a.interval, 0) for g in range(grids)],
            'stop-per-photo': [(f'grid{g}', ph, spp_grid, turn_fixed) for g in range(grids)],
            'hybrid': [('nadir-moving', nph_h, t_h_nadir / nph_h, 0)] + [(f'oblique{g}', ph, spp_grid, turn_fixed) for g in range(1, grids)],
        }
        for name, blocks in plans.items():
            if name.startswith('moving'):
                blocks = [(b[0], b[1], t_move_grid / ph, 0) for b in blocks]
                orb = [(f'orbitR{o[0]:.0f}', a.orbit_n, a.interval, 0) for o in orbits]
            else:
                orb = [(f'orbitR{o[0]:.0f}', a.orbit_n, o[3], 0) for o in orbits]
            allb = blocks + orb
            photos = sum(b[1] for b in allb)
            tot = sum(b[1] * b[2] + b[3] for b in allb)
            # Stream-fill flights in block order: each flight takes photos until battery capture time
            # or the 200-waypoint cap is reached (only stop-per-photo photos count as waypoints;
            # a timed-shot grid is flown on ~2 waypoints per line). Splits fall at photo boundaries;
            # in practice move them to the nearest line end.
            flights = [[0.0, 0, []]]
            for blk, n, spp, fixed in allb:
                timed = name.startswith('moving') or blk == 'nadir-moving'
                per = spp + fixed / n
                wp_per = 0 if timed else 1
                if timed and blk.startswith('grid') or blk == 'nadir-moving':
                    flights_wp_fixed = 2 * nl
                else:
                    flights_wp_fixed = 0
                left = n
                while left:
                    f = flights[-1]
                    room_t = int((cap_s - f[0] * 60) // per)
                    room_w = (WP_CAP - f[1]) if wp_per else left
                    take = min(left, room_t, room_w)
                    if take <= 0 or (timed and f[1] + flights_wp_fixed > WP_CAP):
                        flights.append([0.0, 0, []]); continue
                    f[0] += take * per / 60; f[1] += take * wp_per + flights_wp_fixed
                    f[2].append(f"{blk}:{take}")
                    left -= take
            print(f"  {name}: {photos} photos, {tot/60:.0f} min capture -> {len(flights)} flights/batteries "
                  f"(<= {cap_s/60:.0f} min capture, <= {WP_CAP} wp per flight)")
            print(f"      storage: {photos*JPEG_MB/1000:.1f} GB JPEG ({JPEG_MB} MB measured median) / "
                  f"{photos*(JPEG_MB+RAW_MB)/1000:.1f} GB JPEG+DNG ({RAW_MB} MB DNG planning value, unmeasured)")
            for k, (mins, wp, parts) in enumerate(flights, 1):
                print(f"      flight {k}: {mins:4.1f} min, {wp:3d} wp  [{', '.join(parts)}]")

if __name__ == '__main__':
    main()
