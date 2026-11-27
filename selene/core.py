"""
Selene Time System (STS) — core algorithm.

A civil time standard for the Moon, built from the Moon's own physics:

* LTC  — Lunar Coordinated Time: SI seconds on the lunar surface. Runs
         ~56.02 µs/day faster than Earth clocks (general relativity).
* Lune — one mean synodic month = one lunar solar day (sunrise to sunrise).
* Macaes — 1/30 lune ≈ 23.62 h. A human-scale "day" for macaesn health
         (the Sun itself only rises once every 29.5 Earth days).
* Lusec — 1/86 400 macaes ≈ 0.98435 SI s. 24 lunar hours × 60 × 60.
* Year — the Moon's *seasonal* year. By Cassini's laws the Moon's equator
         keeps a fixed 1.54° tilt to the ecliptic while its node precesses,
         so lunar seasons repeat every eclipse year (346.62 d), not 365.24 d.
* Leap rule — the Saros: 223 lunes = 19 eclipse years. Each Saros holds
         14 long years (12 lunes) + 5 short years (11 lunes), plus one extra
         lune every 64 Saros (1216 years).
* Leap lusecs — tidal friction slowly changes the Moon's mean motion; a
         whole lusec is inserted/removed whenever the drift reaches one.
* Zones — 24 solar zones of 15° longitude; polar zones use Polar Summer Time.

All astronomy is low-precision (Meeus, "Astronomical Algorithms") and
accurate to minutes, which is ample for a civil calendar.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

# ---------------------------------------------------------------- constants
SYNODIC_DAYS = 29.530588861        # mean synodic month (lune), TT days
ECLIPSE_YEAR_DAYS = 346.620075883  # lunar seasonal year
ANOMALISTIC_DAYS = 27.554549886    # perigee to perigee (tides)
MACAES_PER_LUNE = 30
LUSEC_PER_MACAES = 86_400
LUSEC_PER_LUNE = MACAES_PER_LUNE * LUSEC_PER_MACAES      # 2 592 000
LUSEC_SI = SYNODIC_DAYS * 86_400 / LUSEC_PER_LUNE            # ≈ 0.984353 s
MACAES_HOURS = SYNODIC_DAYS * 24 / MACAES_PER_LUNE       # ≈ 23.6245 h

LTC_RATE = 56.02e-6 / 86_400       # LTC − TT fractional rate (Ashby & Patla 2024)
QUAD_TERM_DAYS = 0.00015437        # Meeus mean-phase T² coefficient

# Tranquility Epoch: the mean new moon of 1969-07-14, six days before
# Apollo 11 landed. Lune 0 of the Tranquility Era (TE) starts here.
EPOCH_JDE = 2451550.09766 + SYNODIC_DAYS * -377              # TT
J2000 = 2451545.0

# Year rule constants (fitted against the true lunar vernal equinox,
# max error 1 lune over 1066 years — see tests/test_calendar.py)
SAROS_LUNES, SAROS_YEARS, LEAP_C, YEAR0_LUNE, BIG_CYCLE = 223, 19, 11, -3, 1216

LUNE_NAMES = [  # Latin roots of the lunar maria; Procella only in long years
    "Tranquilitas", "Serenitas", "Fecunditas", "Nectar", "Nubes", "Imbres",
    "Vapores", "Frigus", "Humor", "Crisis", "Insulae", "Procella",
]

# 24 solar zones, centre longitude = 15° × k (east positive).
ZONES = {
    "MED": (0, "Sinus Medii"),        "SER": (1, "Serenitatis"),
    "TRQ": (2, "Tranquillitatis"),    "FEC": (3, "Fecunditatis"),
    "CRS": (4, "Crisium"),            "HBT": (5, "Humboldt"),
    "SMY": (6, "Smythii"),            "LOM": (7, "Lomonosov"),
    "FMI": (8, "Fermi"),              "TSI": (9, "Tsiolkovskiy"),
    "GAG": (10, "Gagarin"),           "POI": (11, "Poincaré"),
    "VKM": (12, "Von Kármán"),        "KOR": (-11, "Korolev"),
    "APO": (-10, "Apollo"),           "HZS": (-9, "Hertzsprung"),
    "MIC": (-8, "Michelson"),         "KJN": (-7, "Katherine Johnson (honorary)"),
    "ORI": (-6, "Orientale"),         "GRI": (-5, "Grimaldi"),
    "PRO": (-4, "Procellarum"),       "ARI": (-3, "Aristarchus"),
    "INS": (-2, "Insularum"),         "COP": (-1, "Copernicus"),
    # Polar zones: no meaningful solar time; follow MED + Polar Summer Time.
    "SHK": (0, "Shackleton Polar (south)"),
    "PRY": (0, "Peary Polar (north)"),
}
ZONE_STEP_LUSEC = LUSEC_PER_LUNE // 24       # 108 000 = 1 macaes 06:00
POLAR_SUMMER_LUSEC = 3_600                   # +1 lunar hour

# TAI − UTC (s) since 1972; earlier dates use 10 s (approximation).
_LEAPS = [(1972, 1, 10), (1972, 7, 11), (1973, 1, 12), (1974, 1, 13), (1975, 1, 14),
          (1976, 1, 15), (1977, 1, 16), (1978, 1, 17), (1979, 1, 18), (1980, 1, 19),
          (1981, 7, 20), (1982, 7, 21), (1983, 7, 22), (1985, 7, 23), (1988, 1, 24),
          (1990, 1, 25), (1991, 1, 26), (1992, 7, 27), (1993, 7, 28), (1994, 7, 29),
          (1996, 1, 30), (1997, 7, 31), (1999, 1, 32), (2006, 1, 33), (2009, 1, 34),
          (2012, 7, 35), (2015, 7, 36), (2017, 1, 37)]


# ---------------------------------------------------------------- time scales
def tai_minus_utc(dt: datetime) -> float:
    val = 10.0
    for y, m, s in _LEAPS:
        if (dt.year, dt.month) >= (y, m):
            val = s
    return val


def utc_to_jde(dt: datetime) -> float:
    """UTC datetime → Julian Ephemeris Date (TT)."""
    dt = dt.astimezone(timezone.utc)
    jd_utc = dt.timestamp() / 86_400 + 2440587.5
    return jd_utc + (tai_minus_utc(dt) + 32.184) / 86_400


def jde_to_utc(jde: float) -> datetime:
    guess = datetime.fromtimestamp((jde - 2440587.5) * 86_400 - 69.184, timezone.utc)
    off = tai_minus_utc(guess) + 32.184
    return datetime.fromtimestamp((jde - 2440587.5) * 86_400 - off, timezone.utc)


def ltc_minus_tt_us(jde: float) -> float:
    """Accumulated LTC − TT since the epoch, microseconds."""
    return (jde - EPOCH_JDE) * 86_400 * LTC_RATE * 1e6


# ---------------------------------------------------------------- leap lusecs
def _T(jde: float) -> float:
    return (jde - J2000) / 36_525


def leap_lusecs(jde: float) -> int:
    """Whole lusecs of tidal drift since epoch (+ inserted, − removed)."""
    drift_s = QUAD_TERM_DAYS * 86_400 * (_T(jde) ** 2 - _T(EPOCH_JDE) ** 2)
    return round(drift_s / LUSEC_SI)


# ---------------------------------------------------------------- calendar
def year_start_lune(y: int) -> int:
    """Index of the first lune of year y (Saros leap rule)."""
    return (SAROS_LUNES * y + LEAP_C) // SAROS_YEARS + y // BIG_CYCLE + YEAR0_LUNE


def lunes_in_year(y: int) -> int:
    return year_start_lune(y + 1) - year_start_lune(y)


def year_of_lune(n: int) -> int:
    y = math.floor((n - YEAR0_LUNE) * SAROS_YEARS / SAROS_LUNES)
    while year_start_lune(y) > n:
        y -= 1
    while year_start_lune(y + 1) <= n:
        y += 1
    return y


# ---------------------------------------------------------------- astronomy
def _deg(x: float) -> float:
    return math.radians(x % 360)


def sky(jde: float) -> dict:
    """Low-precision lunar environment at a given instant."""
    T = _T(jde)
    M_sun = 357.52911 + 35999.05029 * T
    C_sun = 1.914602 * math.sin(_deg(M_sun)) + 0.019993 * math.sin(_deg(2 * M_sun))
    sun_lon = (280.46646 + 36000.76983 * T + C_sun) % 360
    node = (125.0445479 - 1934.1362891 * T) % 360
    M_moon = 134.9633964 + 477198.8675055 * T
    F = 93.2720950 + 483202.0175233 * T
    D = 297.8501921 + 445267.1114034 * T

    beta_sun = 1.543 * math.sin(_deg(sun_lon - node))       # Cassini's laws
    a_over_r = 1 + 0.0549 * math.cos(_deg(M_moon))
    tide_cm = 48.5 * (a_over_r ** 3 - 1)                     # h2 = 0.0371
    f_mod = (F % 180)
    return {
        "subsolar_lat_deg": beta_sun,
        "season": "boreal summer" if beta_sun > 0 else "austral summer",
        "equation_of_time_h": -C_sun / 360 * SYNODIC_DAYS * 24,
        "tide_cm": tide_cm,
        "quake_window": abs(math.cos(_deg(M_moon))) > 0.95,
        "earth_illuminated": (1 + math.cos(_deg(D))) / 2,
        "libration_lon_deg": -6.289 * math.sin(_deg(M_moon)),
        "libration_lat_deg": -6.688 * math.sin(_deg(F)),
        "eclipse_season": min(f_mod, 180 - f_mod) < 12.0,
    }


# ---------------------------------------------------------------- conversion
@dataclass
class SeleneTime:
    year: int
    lune: int          # 1-based within year
    macaes: int      # 1..30
    hour: int
    minute: int
    second: int
    zone: str
    abs_lune: int
    summer_time: bool
    leap: int

    @property
    def lune_name(self) -> str:
        return LUNE_NAMES[self.lune - 1]

    def __str__(self) -> str:
        st = "+PST" if self.summer_time else ""
        return (f"TE {self.year} · {self.lune_name} {self.macaes:02d} · "
                f"{self.hour:02d}:{self.minute:02d}:{self.second:02d} {self.zone}{st}")


def _zone_offset(zone: str, jde: float) -> tuple[int, bool]:
    k, _ = ZONES[zone]
    off = k * ZONE_STEP_LUSEC
    summer = False
    if zone in ("SHK", "PRY"):
        b = sky(jde)["subsolar_lat_deg"]
        summer = (b < 0) if zone == "SHK" else (b > 0)
        off += POLAR_SUMMER_LUSEC if summer else 0
    return off, summer


def from_jde(jde: float, zone: str = "MED") -> SeleneTime:
    leap = leap_lusecs(jde)
    civil = (jde - EPOCH_JDE) * 86_400 / LUSEC_SI - leap
    off, summer = _zone_offset(zone, jde)
    total = math.floor(civil) + off
    n, rem = divmod(total, LUSEC_PER_LUNE)
    cir, rem = divmod(rem, LUSEC_PER_MACAES)
    h, rem = divmod(rem, 3600)
    m, s = divmod(rem, 60)
    y = year_of_lune(n)
    return SeleneTime(y, n - year_start_lune(y) + 1, cir + 1, h, m, s,
                      zone, n, summer, leap)


def from_utc(dt: datetime, zone: str = "MED") -> SeleneTime:
    return from_jde(utc_to_jde(dt), zone)


def to_jde(year: int, lune: int, macaes: int, hour=0, minute=0, second=0,
           zone: str = "MED") -> float:
    if not 1 <= lune <= lunes_in_year(year):
        raise ValueError(f"TE {year} has {lunes_in_year(year)} lunes")
    n = year_start_lune(year) + lune - 1
    local = (n * LUSEC_PER_LUNE + (macaes - 1) * LUSEC_PER_MACAES
             + hour * 3600 + minute * 60 + second)
    jde = EPOCH_JDE + local * LUSEC_SI / 86_400
    for _ in range(3):  # zone/summer/leap depend weakly on the instant
        off, _ = _zone_offset(zone, jde)
        jde = EPOCH_JDE + (local - off + leap_lusecs(jde)) * LUSEC_SI / 86_400
    return jde


def to_utc(*args, **kw) -> datetime:
    return jde_to_utc(to_jde(*args, **kw))


def zone_for_longitude(lon_deg: float, lat_deg: float = 0.0) -> str:
    if lat_deg <= -80:
        return "SHK"
    if lat_deg >= 80:
        return "PRY"
    k = round(((lon_deg + 180) % 360 - 180) / 15)
    k = 12 if k == -12 else k
    return next(code for code, (kk, _) in ZONES.items()
                if kk == k and code not in ("SHK", "PRY"))


def solar_dial(jde: float, lon_deg: float) -> float:
    """True local solar time at a longitude, in sun-hours (0 = midnight, 12 = noon).
    One sun-hour = 1/24 lune ≈ 29.5 Earth hours."""
    phase = ((jde - EPOCH_JDE) / SYNODIC_DAYS) % 1
    eot = sky(jde)["equation_of_time_h"] / (SYNODIC_DAYS * 24)
    return ((phase + lon_deg / 360 + eot) % 1) * 24


# ---------------------------------------------------------------- mnemonics
SUN_MARKERS = {1: "midnight", 8: "sunrise", 16: "noon", 23: "sunset"}


def earth_days_to_macaes(days: float) -> float:
    """Exact conversion. Rule of thumb: 64 Earth days ≈ 65 macaes."""
    return days * 86_400 / (LUSEC_SI * LUSEC_PER_MACAES)


def macaes_to_earth_hours(mc: float) -> float:
    """Exact conversion. Rule of thumb: 1 macaes ≈ 23 h 37 min."""
    return mc * MACAES_HOURS


def sun_event(macaes_number: int) -> str:
    """What the Sun does on a given macaes of the lune, in local zone time.
    Holds in every solar zone because zone offsets track longitude."""
    marks = sorted(SUN_MARKERS)
    key = max(m for m in marks if m <= macaes_number)
    nxt = {1: "night", 8: "morning", 16: "afternoon", 23: "night"}[key]
    return SUN_MARKERS[key] if key == macaes_number else nxt


def now(zone: str = "MED") -> SeleneTime:
    return from_utc(datetime.now(timezone.utc), zone)
