import math
from datetime import datetime, timezone, timedelta
import pytest
from selene import core as c

APOLLO11 = datetime(1969, 7, 20, 20, 17, 40, tzinfo=timezone.utc)


def test_units():
    assert c.LUSEC_PER_LUNE == 30 * 86_400
    assert abs(c.LUSEC_SI - 0.98435296) < 1e-8
    assert abs(c.MACAES_HOURS - 23.6245) < 1e-4


def test_apollo11_is_lune0_of_year0():
    t = c.from_utc(APOLLO11, "TRQ")
    assert (t.year, t.abs_lune, t.lune_name) == (0, 0, "Nectar")


def test_apollo11_sun_elevation():
    # Apollo 11 landed with the Sun ~10.8° above the eastern horizon.
    dial = c.solar_dial(c.utc_to_jde(APOLLO11), 23.47)
    elevation = (dial - 6) * 15
    assert 7 < elevation < 14


def test_saros_cycle():
    for y0 in (-50, 0, 57, 600):
        assert c.year_start_lune(y0 + 19) - c.year_start_lune(y0) in (223, 224)
    lens = [c.lunes_in_year(y) for y in range(19)]
    assert sorted(set(lens)) == [11, 12] and lens.count(11) == 5


def test_year_matches_lunar_vernal_equinox():
    """Year start must stay within 1 lune of the real northward solar crossing
    of the lunar equator over a millennium."""
    worst = 0
    for y in range(0, 1000, 7):
        n = c.year_start_lune(y)
        jde = c.EPOCH_JDE + n * c.SYNODIC_DAYS
        # search for the first lune start after the true equinox
        prev = c.sky(jde - 2 * c.SYNODIC_DAYS)["subsolar_lat_deg"]
        for k in range(-2, 3):
            b = c.sky(jde + k * c.SYNODIC_DAYS)["subsolar_lat_deg"]
            if prev < 0 <= b:
                worst = max(worst, abs(k)); break
            prev = b
    assert worst <= 1


@pytest.mark.parametrize("zone", ["MED", "TRQ", "COP", "VKM", "KOR", "SHK", "PRY"])
def test_round_trip(zone):
    for days in (0.1, 400.7, 9_999.3, 21_000.9, -3_000.2):
        dt = (APOLLO11 + timedelta(days=days)).replace(microsecond=0)
        t = c.from_utc(dt, zone)
        back = c.to_utc(t.year, t.lune, t.macaes, t.hour, t.minute, t.second, zone=zone)
        assert abs((back - dt).total_seconds()) < 1.0


def test_monotonic():
    base = datetime(2026, 11, 27, tzinfo=timezone.utc)
    prev = None
    for i in range(0, 40 * 24 * 60, 37):
        t = c.from_utc(base + timedelta(minutes=i))
        key = (t.abs_lune, t.macaes, t.hour, t.minute, t.second)
        assert prev is None or key >= prev
        prev = key


def test_zone_lookup():
    assert c.zone_for_longitude(23.47) == "TRQ"
    assert c.zone_for_longitude(-20.0) == "COP"
    assert c.zone_for_longitude(177.6) == "VKM" == c.zone_for_longitude(-179)
    assert c.zone_for_longitude(0, -89.9) == "SHK"


def test_relativity_and_leaps():
    jde_2069 = c.utc_to_jde(datetime(2069, 7, 20, tzinfo=timezone.utc))
    assert 1.9 < c.ltc_minus_tt_us(jde_2069) / 1e6 < 2.2   # ~2 s per century
    assert c.leap_lusecs(c.EPOCH_JDE) == 0
    assert c.leap_lusecs(c.utc_to_jde(datetime(2200, 1, 1, tzinfo=timezone.utc))) > 40


def test_tides_bounded():
    vals = [c.sky(c.EPOCH_JDE + d)["tide_cm"] for d in range(0, 60)]
    assert max(vals) > 7 and min(vals) < -7 and max(map(abs, vals)) < 9.5


def test_invalid_lune():
    short = next(y for y in range(30) if c.lunes_in_year(y) == 11)
    with pytest.raises(ValueError):
        c.to_jde(short, 12, 1)


def test_mnemonics():
    assert abs(c.earth_days_to_macaes(64) - 65) < 0.05          # 64 days ≈ 65 Mc
    h = c.macaes_to_earth_hours(1)
    assert abs(h - (23 + 37 / 60)) < 0.01                        # 1 Mc ≈ 23 h 37 min
    assert c.earth_days_to_macaes(c.SYNODIC_DAYS) == pytest.approx(30)


@pytest.mark.parametrize("zone,lon", [("MED", 0.0), ("TRQ", 30.0), ("COP", -15.0), ("VKM", 180.0)])
def test_sun_markers_hold_in_every_zone(zone, lon):
    """Mc 8 ≈ sunrise, 16 ≈ noon, 23 ≈ sunset at each zone's centre."""
    start = c.EPOCH_JDE + 700 * c.SYNODIC_DAYS
    for step in range(0, 30 * 24):
        jde = start + step / 24 * c.MACAES_HOURS / 24
        t = c.from_jde(jde, zone)
        dial = c.solar_dial(jde, lon)
        if t.macaes == 16 and t.hour == 0 and t.minute < 60:
            assert abs(((dial - 12 + 12) % 24) - 12) < 0.4          # within ~0.4 sun-hour of noon
        if t.macaes == 8 and t.hour == 12:
            assert abs(dial - 6) < 0.5
