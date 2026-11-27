# Selene Time System (STS) — Specification v1.0

A civil time standard for people living on the Moon. Every rule comes from the Moon's own
physics instead of copying Earth's 24 h / 365 d habits.

## 1. Why Earth time fails on the Moon

| Problem | Earth assumption | Lunar reality |
|---|---|---|
| Day | Sun rises every 24 h | Sun rises every **29.53 Earth days** (tidal locking) |
| Year / seasons | 365.24 d, set by a 23.4° tilt | Tilt is only 1.54°, and the node precesses, so seasons repeat every **346.62 d** |
| Clock rate | 1 s = 1 s | Weaker gravity makes lunar clocks run **56.02 µs/day fast** (general relativity) |
| Leap seconds | Earth's spin slows | The Moon's orbit drifts through tidal friction |

## 2. Units

| Unit | Definition | SI value |
|---|---|---|
| **lusec** (ls) | 1/86 400 circadia | 0.984 352 962 s |
| lunar minute / hour | 60 ls / 3 600 ls | 59.06 s / 59.06 min |
| **circadia** (cir) | 24 lunar hours = 1/30 lune | 23.6245 h |
| **lune** | mean synodic month = 30 circadia | 29.530 588 861 d |
| **sun-hour** | 1/24 lune (solar dial only) | 29.53 h |
| **year** | 11 or 12 lunes | mean 346.620 d |

The circadia is the human day. It is 23 min shorter than an Earth day, close enough for
circadian entrainment under artificial light (the Mars sol is 39 min *longer*).
Circadia 1 starts at **Prime Midnight**: mean new moon, when the Earth-facing meridian is darkest.
Circadia 16 starts at Prime Noon (full moon).

## 3. Epoch — the Tranquility Era (TE)

Lune 0 starts at the mean new moon of **1969-07-14** (JDE 2440417.0657 TT). Apollo 11 landed
in that lune, on *TE 0 · Nectar 09 · 21:07 TRQ*. The algorithm puts the Sun ~10° above the
landing site's horizon at that moment; the real value was ~10.8°. This is a test case.

## 4. Calendar and leap rule

**The Moon's seasons.** By Cassini's laws the lunar equator stays tilted 1.54° to the ecliptic
and its node precesses with the orbit's node (18.6 years). The Sun crosses the lunar equator
northward once per *eclipse year* (346.62 d). That is the lunar tropical year, and its start is
the **lunar vernal equinox**.

**The leap cycle is the Saros.** 223 lunes = 19 eclipse years (to 0.016 lune). So each Saros has
14 long years (12 lunes) and 5 short years (11 lunes), and the residue adds one lune every
64 Saros (1216 years):

```
start_lune(y) = floor((223·y + 11) / 19) + floor(y / 1216) − 3
```

Fitted against computed equinoxes: maximum error 1 lune over 1066 years (tested).

Lune names (Latin roots of the maria): Tranquilitas, Serenitas, Fecunditas, Nectar, Nubes,
Imbres, Vapores, Frigus, Humor, Crisis, Insulae, **Procella** (the 12th; skipped in short years).

## 5. Time zones

24 solar zones, 15° wide, centred on 15°·k. Offset = k × 1 circadia 06:00 (= 1/24 lune).
East is ahead, as on Earth. Zones are named after a real feature inside each band
(Tranquillitatis, Copernicus, Von Kármán, Korolev …). The one band with no famous feature is
named after Katherine Johnson (honorary).

Polar zones (|latitude| ≥ 80°): **SHK** Shackleton (south) and **PRY** Peary (north). Solar time
means little where the Sun circles the horizon, so they follow MED (0°).

## 6. Daylight saving → Polar Summer Time (PST)

Equatorial bases get no benefit from DST because the subsolar latitude only swings ±1.54°.
At the poles, though, that swing decides whether crater rims get near-constant sunlight. Polar
zones therefore add **+1 lunar hour** during their hemisphere's summer (Sun at positive
selenographic latitude for PRY, negative for SHK). PST switches at the lunar equinoxes, twice
per 346.62-day year.

## 7. Leap lusecs

Tidal friction makes the mean lunation drift quadratically from a linear clock
(Meeus: +0.000 154 37·T² days). Each time the drift since epoch reaches a whole lusec, the civil clock
holds back (or skips) one lusec, as UTC does with leap seconds. First one: **January 2036**,
then about 12 by 2100 and 53 by 2200.

## 8. Relativity — LTC

**LTC** (Lunar Coordinated Time) is the physical SI time scale on the lunar surface.
LTC − TT grows by 56.02 µs/day (≈2 s per century). STS civil dates are computed from TT
(the Moon's motion is an ephemeris quantity), and lunar hardware clocks convert with
`LTC = TT·(1 + 6.484×10⁻¹⁰)`.

## 9. Environment readouts (beyond rotation and orbit)

| Readout | Model |
|---|---|
| Solid-body tide | Earth raises a ~48 cm bulge (Love number h₂ = 0.037); eccentricity modulates it ±8 cm over the 27.55 d anomalistic month |
| Deep-moonquake window | flagged near perigee and apogee, when tidal stress peaks |
| Equation of time | true − mean solar time from Earth's orbital eccentricity, ±3.8 h |
| Earth phase | complement of the Moon's phase as seen from Earth |
| Libration | Earth's wobble in the lunar sky, ±6.3° lon, ±6.7° lat |
| Eclipse season | the Sun is near a node, so Earth can eclipse the Sun at Prime Noon |

## 10. Algorithm (UTC → STS)

1. UTC → TT: add TAI−UTC (leap-second table) + 32.184 s → JDE.
2. `civil = (JDE − epoch)·86400 / lusec_SI − leap_lusecs(JDE)`
3. Add the zone offset (+3 600 ls when Polar Summer Time applies).
4. `lune, rest = divmod(civil, 2 592 000)`; then circadia, hours, minutes, seconds.
5. Year = the largest y with `start_lune(y) ≤ lune`.

The inverse is exact up to the one-lusec ambiguity at a leap (as in UTC).
Reference code: `selene/core.py` (Python) and `web/index.html` (JS port, cross-checked).
