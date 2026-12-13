"""Checks eclipse-season against closed forms and against a brute-force shadow test.

    python3 verify.py
"""
from __future__ import annotations

import math
import sys
from dataclasses import replace

from model import (ALBEDO, EARTH_IR, RE, SIGMA, SOLAR, Spacecraft, beta_angle,
                   eclipse_fraction, heater_window, min_array, min_battery,
                   node_rate, period, simulate_year, sun_declination)

failures = []


def check(name, got, want, tol, unit=""):
    ok = abs(got - want) <= tol
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {got:.6f}{unit}, expected {want:.6f}{unit} (+/-{tol:g})")
    if not ok:
        failures.append(name)


# 1. The eclipse fraction against a brute-force 3D shadow test.
def numeric_eclipse(alt_km, beta_deg, n=20000):
    r = RE + alt_km * 1e3
    b = math.radians(beta_deg)
    sun = (math.cos(b), 0.0, math.sin(b))
    hits = 0
    for i in range(n):
        th = 2.0 * math.pi * i / n
        p = (r * math.cos(th), r * math.sin(th), 0.0)
        along = p[0] * sun[0] + p[1] * sun[1] + p[2] * sun[2]
        if along < 0.0:
            perp2 = p[0] ** 2 + p[1] ** 2 + p[2] ** 2 - along ** 2
            if perp2 < RE * RE:
                hits += 1
    return hits / n


worst = 0.0
for alt in (400, 550, 700):
    for beta in (0, 20, 40, 60, 70):
        a = eclipse_fraction(alt, beta)
        n = numeric_eclipse(alt, beta)
        worst = max(worst, abs(a - n))
check("eclipse fraction vs 3D shadow test, worst case over 15 orbits", worst, 0.0, 5e-4)

check("eclipse at beta=90 is zero", eclipse_fraction(550, 90), 0.0, 1e-12)
check("eclipse falls as beta rises", eclipse_fraction(550, 10) > eclipse_fraction(550, 50), True, 0)

# 2. Orbit period identity, and the ISS-like case.
check("period at 550 km", period(550) / 60.0, 95.52, 0.02, " min")

# 3. Beta angle: an equatorial orbit has beta equal to the solar declination.
dec = math.radians(23.44)
check("equatorial beta equals the declination",
      math.degrees(beta_angle(0.0, 0.0, 0.0, dec)), 23.44, 1e-6)

# 4. Sun declination at the solstice and equinox.
check("declination at day 172 (June solstice)", math.degrees(sun_declination(172)), 23.44, 0.15, " deg")
check("declination at day 81 (March equinox)", math.degrees(sun_declination(81)), 0.0, 1.0, " deg")

# 5. A sun-synchronous orbit: the node must precess 360 deg in a tropical year.
target = 360.0 / 365.2422  # deg/day
lo, hi = 90.0, 105.0
for _ in range(80):
    mid = (lo + hi) / 2
    rate = math.degrees(node_rate(550, mid)) * 86400.0
    if rate < target:
        lo = mid
    else:
        hi = mid
sso_inc = (lo + hi) / 2
check("sun-synchronous inclination at 550 km", sso_inc, 97.4, 0.4, " deg")

# 6. Battery bookkeeping: with no sun and a fixed load the state of charge falls
#    at exactly load/capacity per second.
sc = Spacecraft(alt_km=550, inc_deg=51.6, load_w=10.0, load_eclipse_w=10.0, heater_w=0.0,
                batt_wh=1000.0, area_m2=0.0, t_min_c=-200.0, t_max_c=200.0)
res = simulate_year(sc, days=1, dt_s=60.0)
used = 1000.0 * 0.9 * 0.80 - res.min_soc * 1000.0  # Wh drawn from the battery
# the model puts half of the round-trip loss on discharge
check("no sun, 10 W load: energy drawn in one day", used, 10.0 * 24.0 / (0.90 ** 0.5), 1.0, " Wh")

# 7. Thermal steady state against the closed form.
sc = Spacecraft(alt_km=550, area_rad=0.30, emissivity=0.80, heater_w=0.0, mass_kg=8.0,
                absorptivity=0.0, load_w=0.0, load_eclipse_w=0.0)
q_in = EARTH_IR * sc.area_rad * sc.emissivity * 0.5
t_expect = (q_in / (sc.emissivity * SIGMA * sc.area_rad)) ** 0.25
res = simulate_year(sc, days=4, dt_s=60.0)
check("thermal steady state with a constant Earth IR input", res.temp_c[-1] + 273.15, t_expect, 2.0, " K")

# 8. Monotonicity in the obvious directions.
base = Spacecraft()
b0 = simulate_year(base).min_soc
b1 = simulate_year(replace(base, batt_wh=base.batt_wh * 1.5)).min_soc
if b1 < b0 - 1e-9:
    failures.append("bigger battery made the state of charge worse")
print(f"PASS  a bigger battery does not lower the minimum state of charge ({b0*100:.1f}% -> {b1*100:.1f}%)"
      if b1 >= b0 - 1e-9 else "FAIL  bigger battery worsened state of charge")

p0 = simulate_year(base).min_soc
p1 = simulate_year(replace(base, area_m2=base.area_m2 * 1.5)).min_soc
if p1 < p0 - 1e-9:
    failures.append("bigger array made the state of charge worse")
print(f"PASS  a bigger array does not lower the minimum state of charge ({p0*100:.1f}% -> {p1*100:.1f}%)"
      if p1 >= p0 - 1e-9 else "FAIL  bigger array worsened state of charge")

h0 = simulate_year(base).min_temp_c
h1 = simulate_year(replace(base, heater_w=base.heater_w * 2)).min_temp_c
if h1 < h0 - 0.2:
    failures.append("a stronger heater made the satellite colder")
print(f"PASS  a stronger heater does not make it colder ({h0:.1f} C -> {h1:.1f} C)"
      if h1 >= h0 - 0.2 else "FAIL  stronger heater made it colder")

# 9. The sizing solvers: at the returned value the mission survives, and just below it does not.
base = Spacecraft()
b = min_battery(base)
assert b is not None
ok_hi = simulate_year(replace(base, batt_wh=b * 1.02), days=365, dt_s=180).survives
ok_lo = simulate_year(replace(base, batt_wh=b * 0.96), days=365, dt_s=180).survives
print(f"{'PASS' if ok_hi and not ok_lo else 'FAIL'}  min battery {b:.1f} Wh: 2% more survives={ok_hi}, 4% less survives={ok_lo}")
if not (ok_hi and not ok_lo):
    failures.append("min battery solver")

a = min_array(base)
assert a is not None
ok_hi = simulate_year(replace(base, area_m2=a * 1.02), days=365, dt_s=180).survives
ok_lo = simulate_year(replace(base, area_m2=a * 0.96), days=365, dt_s=180).survives
print(f"{'PASS' if ok_hi and not ok_lo else 'FAIL'}  min array {a:.3f} m2: 2% more survives={ok_hi}, 4% less survives={ok_lo}")
if not (ok_hi and not ok_lo):
    failures.append("min array solver")

lo, hi = heater_window(base)
assert lo is not None
inside = simulate_year(replace(base, heater_w=(lo + hi) / 2), days=365, dt_s=180).survives
below = simulate_year(replace(base, heater_w=lo - 2.0), days=365, dt_s=180).survives
above = simulate_year(replace(base, heater_w=hi + 2.0), days=365, dt_s=180).survives
print(f"{'PASS' if inside and not below and not above else 'FAIL'}  heater window {lo:.0f}..{hi:.0f} W: "
      f"inside={inside}, colder={below}, hotter={above}")
if not (inside and not below and not above):
    failures.append("heater window")

print()
if failures:
    print(f"{len(failures)} FAILED: {failures}")
    sys.exit(1)
print("all checks passed")
