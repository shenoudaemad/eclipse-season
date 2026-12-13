/* eclipse-season: a year of a small satellite's power and temperature.
 *
 * Same model as model.py. Circular orbit, J2 node drift, the sun's declination
 * and right ascension, the closed-form eclipse fraction, battery state of
 * charge, and one lumped thermal node.
 */
(function (root) {
  'use strict';

  var MU = 3.986004418e14;
  var RE = 6371.0e3;
  var J2 = 1.08263e-3;
  var SIGMA = 5.670374419e-8;
  var SOLAR = 1361.0;
  var EARTH_IR = 237.0;
  var ALBEDO = 0.30;

  var DEFAULTS = {
    alt_km: 550, inc_deg: 51.6, ltan_h: 12.0,
    area_m2: 0.14, eff: 0.30, degrade: 0.02,
    load_w: 9.0, load_eclipse_w: 6.0,
    batt_wh: 10.0, batt_roundtrip: 0.90, dod_limit: 0.80,
    mass_kg: 8.0, cp: 900.0,
    area_rad: 0.20, emissivity: 0.80, absorptivity: 0.30,
    heater_w: 4.0, heater_on_c: 0.0,
    t_min_c: -10.0, t_max_c: 45.0
  };

  function period(altKm) {
    var r = RE + altKm * 1e3;
    return 2 * Math.PI * Math.sqrt(r * r * r / MU);
  }

  function eclipseFraction(altKm, betaDeg) {
    var h = altKm * 1e3;
    var r = RE + h;
    var x = Math.sqrt(h * h + 2 * RE * h) / (r * Math.cos(betaDeg * Math.PI / 180));
    if (x >= 1) return 0;
    return (1 / Math.PI) * Math.acos(x);
  }

  function sunDeclination(day) {
    var n = 2 * Math.PI * (day - 1) / 365.2422;
    return 23.44 * Math.PI / 180 * Math.sin(n - 2 * Math.PI * 80 / 365.2422);
  }

  function sunRa(day) {
    var n = 2 * Math.PI * (day - 1) / 365.2422;
    var lam = n + 1.915 * Math.PI / 180 * Math.sin(n) + 0.020 * Math.PI / 180 * Math.sin(2 * n) - 2 * Math.PI * 80 / 365.2422;
    var eps = 23.44 * Math.PI / 180;
    return Math.atan2(Math.cos(eps) * Math.sin(lam), Math.cos(lam));
  }

  function nodeRate(altKm, incDeg) {
    var r = RE + altKm * 1e3;
    var n = Math.sqrt(MU / (r * r * r));
    return -1.5 * n * J2 * (RE / r) * (RE / r) * Math.cos(incDeg * Math.PI / 180);
  }

  function betaAngle(incDeg, raan, ra, dec) {
    var i = incDeg * Math.PI / 180;
    return Math.asin(Math.cos(dec) * Math.sin(i) * Math.sin(raan - ra) + Math.sin(dec) * Math.cos(i));
  }

  function withDefaults(options) {
    var sc = {}, k;
    for (k in DEFAULTS) { if (DEFAULTS.hasOwnProperty(k)) sc[k] = DEFAULTS[k]; }
    if (options) { for (k in options) { if (options.hasOwnProperty(k) && options[k] !== undefined) sc[k] = options[k]; } }
    return sc;
  }

  function simulateYear(options, days, dtS, startDay, trace) {
    var sc = withDefaults(options);
    days = days || 365;
    dtS = dtS || 60;
    startDay = startDay || 1;

    var T_orb = period(sc.alt_km);
    var nRate = nodeRate(sc.alt_km, sc.inc_deg);
    var raan0 = sunRa(1) + (sc.ltan_h - 12) * 15 * Math.PI / 180;

    var capJ = sc.batt_wh * 3600;
    var usableJ = capJ * sc.dod_limit;
    var soc = usableJ * 0.9;
    var temp = 293.15;
    var heatCap = sc.mass_kg * sc.cp;
    var tSpace4 = Math.pow(3.0, 4);

    var out = {
      days: [], beta: [], eclipse: [], soc: [], temp: [],
      minSoc: Infinity, minSocDay: 0, maxTemp: -Infinity, minTemp: Infinity, minTempDay: 0,
      survives: true, reasons: [],
      worstDay: 0, worstEclipse: 0, trace: []
    };

    var stepsPerDay = Math.round(86400 / dtS);
    var day, k, phase, inEclipse, pIn, load, qSolar, qAlbedo, qIr, qInt, qOut, net, heater, dtemp, fEcl, beta, dec, ra, raan, cosInc, pSa;

    for (day = startDay; day < startDay + days; day++) {
      dec = sunDeclination(day);
      ra = sunRa(day);
      raan = raan0 + nRate * (day - 1) * 86400;
      beta = betaAngle(sc.inc_deg, raan, ra, dec);
      fEcl = eclipseFraction(sc.alt_km, beta * 180 / Math.PI);
      cosInc = Math.max(0, Math.cos(beta));
      pSa = SOLAR * sc.area_m2 * sc.eff * (1 - sc.degrade * (day - 1) / 365) * cosInc;

      for (k = 0; k < stepsPerDay; k++) {
        phase = (k * dtS) / T_orb;
        var rel = ((phase + 0.5) % 1 + 1) % 1;
        inEclipse = Math.abs(rel - 0.5) < fEcl / 2;

        if (inEclipse) {
          pIn = 0; load = sc.load_eclipse_w;
          qSolar = 0; qAlbedo = 0;
          qIr = EARTH_IR * sc.area_rad * sc.emissivity * 0.5;
        } else {
          pIn = pSa; load = sc.load_w;
          qSolar = SOLAR * sc.absorptivity * sc.area_rad * 0.5 * cosInc;
          qAlbedo = SOLAR * ALBEDO * sc.absorptivity * sc.area_rad * 0.5 * 0.3;
          qIr = EARTH_IR * sc.area_rad * sc.emissivity * 0.5;
        }

        net = pIn - load;
        if (net > 0) {
          soc = Math.min(usableJ, soc + net * dtS * Math.sqrt(sc.batt_roundtrip));
        } else {
          soc = Math.max(0, soc + net * dtS / Math.sqrt(sc.batt_roundtrip));
        }

        heater = 0;
        if (temp < sc.heater_on_c + 273.15) {
          heater = sc.heater_w;
          soc = Math.max(0, soc - heater * dtS);
        }

        qInt = load + heater;
        qOut = sc.emissivity * SIGMA * sc.area_rad * (Math.pow(temp, 4) - tSpace4);
        dtemp = (qSolar + qAlbedo + qIr + qInt - qOut) * dtS / heatCap;
        temp = Math.max(50, temp + dtemp);

        if (soc <= 0 && out.survives) {
          out.reasons.push('battery empty on day ' + day);
          out.survives = false;
        }
        if (temp < sc.t_min_c + 273.15) {
          if (!out.reasons.some(function (r) { return r.indexOf('too cold') === 0; })) {
            out.reasons.push('too cold on day ' + day + ' (' + (temp - 273.15).toFixed(1) + ' C)');
          }
          out.survives = false;
        }
        if (temp > sc.t_max_c + 273.15) {
          if (!out.reasons.some(function (r) { return r.indexOf('too hot') === 0; })) {
            out.reasons.push('too hot on day ' + day + ' (' + (temp - 273.15).toFixed(1) + ' C)');
          }
          out.survives = false;
        }

        if (trace) out.trace.push([day, k * dtS, soc / capJ, temp - 273.15, inEclipse ? 1 : 0]);

        if (soc < out.minSoc) { out.minSoc = soc; out.minSocDay = day; }
        if (temp - 273.15 > out.maxTemp) out.maxTemp = temp - 273.15;
        if (temp - 273.15 < out.minTemp) { out.minTemp = temp - 273.15; out.minTempDay = day; }
      }

      out.days.push(day);
      out.beta.push(beta * 180 / Math.PI);
      out.eclipse.push(fEcl);
      out.soc.push(soc / capJ);
      out.temp.push(temp - 273.15);
    }

    out.minSoc = out.minSoc / capJ;
    return out;
  }

  function survivesWith(sc, key, value, dtS) {
    var q = {};
    for (var k in sc) { if (sc.hasOwnProperty(k)) q[k] = sc[k]; }
    q[key] = value;
    return simulateYear(q, 365, dtS || 180).survives;
  }

  function minBattery(options, lo, hi) {
    var sc = withDefaults(options);
    lo = lo === undefined ? 2 : lo; hi = hi === undefined ? 400 : hi;
    if (!survivesWith(sc, 'batt_wh', hi)) return null;
    if (survivesWith(sc, 'batt_wh', lo)) return lo;
    for (var i = 0; i < 18; i++) {
      var mid = (lo + hi) / 2;
      if (survivesWith(sc, 'batt_wh', mid)) hi = mid; else lo = mid;
    }
    return hi;
  }

  function minArray(options, lo, hi) {
    var sc = withDefaults(options);
    lo = lo === undefined ? 0.01 : lo; hi = hi === undefined ? 1.0 : hi;
    if (!survivesWith(sc, 'area_m2', hi)) return null;
    if (survivesWith(sc, 'area_m2', lo)) return lo;
    for (var i = 0; i < 18; i++) {
      var mid = (lo + hi) / 2;
      if (survivesWith(sc, 'area_m2', mid)) hi = mid; else lo = mid;
    }
    return hi;
  }

  function heaterWindow(options, lo, hi, step) {
    var sc = withDefaults(options);
    lo = lo === undefined ? 0 : lo; hi = hi === undefined ? 40 : hi; step = step || 1;
    var good = [];
    for (var h = lo; h <= hi + 1e-9; h += step) {
      if (survivesWith(sc, 'heater_w', h)) good.push(h);
    }
    if (!good.length) return [null, null];
    return [Math.min.apply(null, good), Math.max.apply(null, good)];
  }

  var api = {
    DEFAULTS: DEFAULTS,
    period: period,
    eclipseFraction: eclipseFraction,
    sunDeclination: sunDeclination,
    sunRa: sunRa,
    nodeRate: nodeRate,
    betaAngle: betaAngle,
    simulateYear: simulateYear,
    minBattery: minBattery,
    minArray: minArray,
    heaterWindow: heaterWindow
  };

  if (typeof module !== 'undefined' && module.exports) { module.exports = api; }
  root.EclipseSeason = api;
})(typeof window !== 'undefined' ? window : globalThis);
