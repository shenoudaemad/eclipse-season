"""eclipse-season: a year of a small satellite's power and temperature.

Physics, in order:

  orbit       period from the semi-major axis (circular)
  beta angle  the angle between the orbit plane and the sun, from the sun's
              declination and the node drift (J2 regression)
  eclipse     fraction of each orbit in Earth's shadow, closed form
  power       solar array output, loads, battery state of charge
  thermal     one lumped node: absorbed solar, albedo, Earth IR, internal
              dissipation and heater in; radiation to space out

Units: metres, seconds, watts, joules, kelvin.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

MU = 3.986004418e14
RE = 6371.0e3
J2 = 1.08263e-3
SIGMA = 5.670374419e-8
SOLAR = 1361.0          # W/m^2 at 1 AU
EARTH_IR = 237.0        # W/m^2 average outgoing longwave at the top of the atmosphere
ALBEDO = 0.30


def period(alt_km: float) -> float:
    r = RE + alt_km * 1e3
    return 2.0 * math.pi * math.sqrt(r ** 3 / MU)


def eclipse_fraction(alt_km: float, beta_deg: float) -> float:
    """Fraction of a circular orbit in the cylindrical Earth shadow."""
    h = alt_km * 1e3
    r = RE + h
    x = math.sqrt(h * h + 2.0 * RE * h) / (r * math.cos(math.radians(beta_deg)))
    if x >= 1.0:
        return 0.0
    return (1.0 / math.pi) * math.acos(x)


def sun_declination(day: float) -> float:
    """Solar declination in radians, day 1..365 (approximate, +/-0.2 deg)."""
    n = 2.0 * math.pi * (day - 1.0) / 365.2422
    return math.radians(23.44) * math.sin(n - 2.0 * math.pi * 80.0 / 365.2422)


def sun_ra(day: float) -> float:
    """Solar right ascension in radians (approximate)."""
    n = 2.0 * math.pi * (day - 1.0) / 365.2422
    # declination-based approximation good to a few degrees, enough for beta
    lam = n + math.radians(1.915) * math.sin(n) + math.radians(0.020) * math.sin(2 * n) - 2.0 * math.pi * 80.0 / 365.2422
    eps = math.radians(23.44)
    return math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))


def node_rate(alt_km: float, inc_deg: float) -> float:
    """RAAN regression from J2, rad/s (negative for prograde)."""
    r = RE + alt_km * 1e3
    n = math.sqrt(MU / r ** 3)
    return -1.5 * n * J2 * (RE / r) ** 2 * math.cos(math.radians(inc_deg))


def beta_angle(inc_deg: float, raan: float, ra: float, dec: float) -> float:
    i = math.radians(inc_deg)
    return math.asin(math.cos(dec) * math.sin(i) * math.sin(raan - ra) + math.sin(dec) * math.cos(i))


@dataclass
class Spacecraft:
    alt_km: float = 550.0
    inc_deg: float = 51.6
    ltan_h: float = 12.0          # local time of ascending node at day 1
    # power
    area_m2: float = 0.14         # solar array area
    eff: float = 0.30             # beginning-of-life cell efficiency
    degrade: float = 0.02         # fraction lost by end of year
    load_w: float = 9.0           # payload + bus load while in sunlight
    load_eclipse_w: float = 6.0   # reduced load in eclipse
    batt_wh: float = 10.0
    batt_roundtrip: float = 0.90
    dod_limit: float = 0.80       # usable fraction of capacity
    # thermal
    mass_kg: float = 8.0
    cp: float = 900.0             # J/kg/K
    area_rad: float = 0.20        # radiating area, m^2
    emissivity: float = 0.80
    absorptivity: float = 0.30    # solar absorptivity of the body
    heater_w: float = 4.0
    heater_on_c: float = 0.0      # heater keeps the node at or above this
    t_min_c: float = -10.0        # survival lower limit
    t_max_c: float = 45.0         # survival upper limit


@dataclass
class Result:
    days: list
    beta_deg: list
    eclipse_frac: list
    soc_frac: list
    temp_c: list
    min_soc: float
    min_soc_day: float
    max_temp_c: float
    min_temp_c: float
    min_temp_day: float
    survives: bool
    reasons: list


def simulate_year(sc: Spacecraft, days: int = 365, dt_s: float = 60.0, start_day: int = 1, trace: bool = False) -> Result:
    r = RE + sc.alt_km * 1e3
    T_orb = period(sc.alt_km)
    n_rate = node_rate(sc.alt_km, sc.inc_deg)
    # RAAN at day 1 from the requested local time of ascending node
    raan0 = sun_ra(1.0) + math.radians((sc.ltan_h - 12.0) * 15.0)

    cap_j = sc.batt_wh * 3600.0
    usable_j = cap_j * sc.dod_limit
    soc = usable_j * 0.9                      # start the year nearly full
    temp = 293.15                             # start at 20 C
    heat_cap = sc.mass_kg * sc.cp
    t_space4 = 3.0 ** 4                       # ~3 K background, negligible but keep it

    out = Result([], [], [], [], [], 1e9, 0.0, -1e9, 1e9, 0.0, True, [])
    out.trace = []
    t = 0.0
    steps_per_day = int(round(86400.0 / dt_s))
    soc_track = soc
    temp_track = temp

    for day in range(start_day, start_day + days):
        dec = sun_declination(day)
        ra = sun_ra(day)
        raan = raan0 + n_rate * (day - 1) * 86400.0
        beta = beta_angle(sc.inc_deg, raan, ra, dec)
        f_ecl = eclipse_fraction(sc.alt_km, math.degrees(beta))

        # mean solar incidence on the array over the sunlit part
        cos_inc = max(0.0, math.cos(beta))
        p_sa = SOLAR * sc.area_m2 * sc.eff * (1.0 - sc.degrade * (day - 1) / 365.0) * cos_inc

        for k in range(steps_per_day):
            phase = (k * dt_s) / T_orb
            # eclipse centred on phase 0.5 for simplicity
            in_eclipse = abs(((phase + 0.5) % 1.0) - 0.5) < (f_ecl / 2.0)
            if in_eclipse:
                p_in = 0.0
                load = sc.load_eclipse_w
                q_solar = 0.0
                q_albedo = 0.0
                q_ir = EARTH_IR * sc.area_rad * sc.emissivity * 0.5
            else:
                p_in = p_sa
                load = sc.load_w
                q_solar = SOLAR * sc.absorptivity * sc.area_rad * 0.5 * cos_inc
                q_albedo = SOLAR * ALBEDO * sc.absorptivity * sc.area_rad * 0.5 * 0.3
                q_ir = EARTH_IR * sc.area_rad * sc.emissivity * 0.5

            net = p_in - load
            if net > 0.0:
                soc = min(usable_j, soc + net * dt_s * math.sqrt(sc.batt_roundtrip))
            else:
                soc = max(0.0, soc + net * dt_s / math.sqrt(sc.batt_roundtrip))

            # heater: keeps the node at heater_on_c if it can
            heater = 0.0
            if temp < sc.heater_on_c + 273.15:
                heater = sc.heater_w
                soc = max(0.0, soc - heater * dt_s)

            # all electrical power drawn ends up as heat inside the body
            q_internal = load + heater
            q_out = sc.emissivity * SIGMA * sc.area_rad * (temp ** 4 - t_space4)
            dtemp = (q_solar + q_albedo + q_ir + q_internal - q_out) * dt_s / heat_cap
            temp = max(50.0, temp + dtemp)

            if soc <= 0.0:
                out.reasons.append(f"battery empty on day {day}") if "battery empty" not in " ".join(out.reasons) else None
                out.survives = False
            if temp < sc.t_min_c + 273.15:
                if not any("too cold" in s for s in out.reasons):
                    out.reasons.append(f"too cold on day {day} ({temp - 273.15:.1f} C)")
                out.survives = False
            if temp > sc.t_max_c + 273.15:
                if not any("too hot" in s for s in out.reasons):
                    out.reasons.append(f"too hot on day {day} ({temp - 273.15:.1f} C)")
                out.survives = False

            if trace:
                out.trace.append((day, k * dt_s, soc / cap_j, temp - 273.15, 1.0 if in_eclipse else 0.0))

            if soc < out.min_soc:
                out.min_soc, out.min_soc_day = soc, day
            if temp - 273.15 > out.max_temp_c:
                out.max_temp_c = temp - 273.15
            if temp - 273.15 < out.min_temp_c:
                out.min_temp_c, out.min_temp_day = temp - 273.15, day

        out.days.append(day)
        out.beta_deg.append(math.degrees(beta))
        out.eclipse_frac.append(f_ecl)
        out.soc_frac.append(soc / cap_j)
        out.temp_c.append(temp - 273.15)
        t += 86400.0

    out.min_soc = out.min_soc / cap_j
    return out


def min_battery(sc: Spacecraft, lo: float = 2.0, hi: float = 400.0) -> float | None:
    """Smallest battery capacity (Wh) that survives the year."""
    if not simulate_year(replace(sc, batt_wh=hi), days=365, dt_s=180).survives:
        return None
    if simulate_year(replace(sc, batt_wh=lo), days=365, dt_s=180).survives:
        return lo
    for _ in range(18):
        mid = (lo + hi) / 2
        if simulate_year(replace(sc, batt_wh=mid), days=365, dt_s=180).survives:
            hi = mid
        else:
            lo = mid
    return hi


def min_array(sc: Spacecraft, lo: float = 0.01, hi: float = 1.0) -> float | None:
    """Smallest solar array area (m^2) that survives the year."""
    if not simulate_year(replace(sc, area_m2=hi), days=365, dt_s=180).survives:
        return None
    if simulate_year(replace(sc, area_m2=lo), days=365, dt_s=180).survives:
        return lo
    for _ in range(18):
        mid = (lo + hi) / 2
        if simulate_year(replace(sc, area_m2=mid), days=365, dt_s=180).survives:
            hi = mid
        else:
            lo = mid
    return hi


def heater_window(sc: Spacecraft, lo: float = 0.0, hi: float = 40.0, step: float = 1.0) -> tuple:
    """Range of heater power (W) that survives the year: too little freezes, too much drains."""
    good = []
    h = lo
    while h <= hi + 1e-9:
        if simulate_year(replace(sc, heater_w=h), days=365, dt_s=180).survives:
            good.append(h)
        h += step
    if not good:
        return (None, None)
    return (min(good), max(good))


if __name__ == "__main__":
    sc = Spacecraft()
    res = simulate_year(sc)
    print(f"orbit period      {period(sc.alt_km)/60:.1f} min")
    print(f"beta range        {min(res.beta_deg):.1f} .. {max(res.beta_deg):.1f} deg")
    print(f"eclipse fraction  {min(res.eclipse_frac)*100:.1f}% .. {max(res.eclipse_frac)*100:.1f}%")
    print(f"lowest state of charge {res.min_soc*100:.1f}% on day {res.min_soc_day}")
    print(f"temperature       {res.min_temp_c:.1f} .. {res.max_temp_c:.1f} C")
    print("survives:", res.survives, res.reasons)
    print(f"smallest battery that survives  {min_battery(sc)}")
    print(f"smallest array that survives    {min_array(sc)}")
    print(f"heater window that survives     {heater_window(sc)}")
