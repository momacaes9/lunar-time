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
| **lusec** (ls) | 1/86 400 macaes | 0.984 352 962 s |
| lunar minute / hour | 60 ls / 3 600 ls | 59.06 s / 59.06 min |
| **macaes** (Mc) | 24 lunar hours = 1/30 lune | 23.6245 h |
| **lune** | mean synodic month = 30 macaes | 29.530 588 861 d |
| **sun-hour** | 1/24 lune (solar dial only) | 29.53 h |
| **year** | 11 or 12 lunes | mean 346.620 d |

The macaes is the human day. It is 23 min shorter than an Earth day, close enough for
macaesn entrainment under artificial light (the Mars sol is 39 min *longer*).
Macaes 1 starts at **Prime Midnight**: mean new moon, when the Earth-facing meridian is darkest.
Macaes 16 starts at Prime Noon (full moon).

### Named unit: the macaes

The human day is named **macaes** (symbol **Mc**) after Monica Macaes, the system's author.
It follows the SI habit of naming units after people: lowercase for the name, capital for the
symbol, the same as newton (N) and kelvin (K). The plural is also *macaes*.

### Four rules to remember

1. **1 Mc ≈ 23 h 37 min.** Same clock face as Earth, but every tick is 1.6% short
   (1 lunar second ≈ 0.98 s, 1 lunar hour ≈ 59 min).
2. **64 Earth days ≈ 65 macaes.** The error is 26 minutes.
3. **30 macaes = 1 lunar day = 1 lune.** This is exact, with no remainder, ever.
4. **The Sun follows the macaes number, in every zone:**
   Mc 1 midnight · Mc 8 sunrise · Mc 16 noon · Mc 23 sunset.
   This holds because zone offsets track longitude, so a person learns it once and uses it everywhere.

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

24 solar zones, 15° wide, centred on 15°·k. Offset = k × 1 macaes 06:00 (= 1/24 lune).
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
4. `lune, rest = divmod(civil, 2 592 000)`; then macaes, hours, minutes, seconds.
5. Year = the largest y with `start_lune(y) ≤ lune`.

The inverse is exact up to the one-lusec ambiguity at a leap (as in UTC).
Reference code: `selene/core.py` (Python) and `web/index.html` (JS port, cross-checked).

## 11. Prior art and what is new

| Work | What it covers | What STS adds |
|---|---|---|
| **Coordinated Lunar Time (LTC)**: ESA proposal 2023; US OSTP directive April 2024; NIST model 2024; PMO/LTE440 2025 | A physical time scale (clock rate, ns-level synchronisation) | STS is a **civil layer on top of LTC** (days, calendar, zones). LTC itself defines none of these. |
| **Peter Kokh, "Adopting a Lunar Calendar"** (Moon Society, 1987–2005) | "Sunth" months of 29/30 Earth dates, 7–8-day weeks, Metonic or Earth-aligned years, 30 zones of 12° | A sub-day phase-locked to the Sun (macaes); a year based on the **Moon's own seasons** (eclipse year, Cassini's laws); the **Saros as the leap cycle**; Polar Summer Time; leap lusecs; relativity; tides |
| Mission practice (Apollo used Houston time, Chang'e uses Beijing time) | An Earth time zone carried to the Moon | Local solar meaning |

We found no earlier proposal that uses the eclipse year as the lunar civil year, or the Saros as
its leap cycle.

## 12. Anticipated objections

| Objection | Answer |
|---|---|
| "LTC runs 58.7 µs/day fast, not 56.02." | Both figures are correct for different clocks. 58.7 µs/day is the lunar-centre frame. 56.02 µs/day (Ashby & Patla 2024) is a clock on the lunar surface, which is where people live. `LTC_RATE` is one constant and can be changed. |
| "Why not a 24-hour Earth day?" | A 24 h day drifts against the Sun by 0.53 days every lune. With the macaes, 30 always fit exactly, so the Sun returns to the same macaes number each lune (rule 4). |
| "The macaes is not 24 h, so it is bad for sleep." | It is 22.5 min shorter than an Earth day, within human circadian entrainment range. The Mars sol is 39 min longer, and NASA crews have worked on Mars time. |
| "Lunar seasons are negligible." | At the equator, yes, which is why there is no DST there. At the poles, where most planned bases are, the ±1.54° swing decides whether crater rims get sunlight. Polar Summer Time applies only there. |
| "Leap seconds end in 2035." | The CGPM (2022) decided to stop UTC leap seconds by 2035. STS uses TT internally, so only the UTC↔TT table changes. Leap lusecs are independent of UTC. |
| "The year start drifts." | The Saros rule plus a correction every 1216 years keeps the year within 1 lune of the true lunar equinox. This is tested over 1000 years. |
| "Clock jumps make times ambiguous." | As with UTC and DST, the hour around a Polar Summer Time switch and the lusec around a leap lusec are ambiguous. LTC (SI seconds) is the unambiguous timestamp for machines; STS is for people. |
| "Is the astronomy accurate?" | It is low-precision Meeus, good to minutes. That is plenty for a civil calendar, which is defined by mean motions on purpose. |

Sources: NASA "A Time Standard for the Moon"; White House OSTP Celestial Time Standardization
Policy (2024); Wikipedia "Coordinated Lunar Time"; P. Kokh, Moon Society white paper; Ashby & Patla,
*Astron. J.* 2024; Meeus, *Astronomical Algorithms* (2nd ed.).
