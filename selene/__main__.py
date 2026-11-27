"""CLI: python -m selene [now|convert|to-utc|zones|units]"""
import argparse
from datetime import datetime, timezone
from . import core as c


def _show(t, jde):
    sk = c.sky(jde)
    print(t)
    print(f"  absolute lune {t.abs_lune}, leap lusecs so far {t.leap:+d}, "
          f"LTC−TT {c.ltc_minus_tt_us(jde)/1e6:.4f} s")
    print(f"  season {sk['season']} (Sun at {sk['subsolar_lat_deg']:+.2f}° selenographic)")
    print(f"  tide {sk['tide_cm']:+.1f} cm{'  ⚠ deep-moonquake window' if sk['quake_window'] else ''}"
          f"   Earth {sk['earth_illuminated']*100:.0f}% lit"
          f"{'   ◐ eclipse season' if sk['eclipse_season'] else ''}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="selene")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("now"); p.add_argument("--zone", default="MED")
    p = sub.add_parser("convert", help="UTC ISO time → Selene time")
    p.add_argument("utc"); p.add_argument("--zone", default="MED")
    p = sub.add_parser("to-utc", help="Selene time → UTC")
    for a in ("year", "lune", "macaes"):
        p.add_argument(a, type=int)
    p.add_argument("time", nargs="?", default="00:00:00"); p.add_argument("--zone", default="MED")
    sub.add_parser("zones"); sub.add_parser("units")
    a = ap.parse_args(argv)

    if a.cmd in (None, "now"):
        dt = datetime.now(timezone.utc); jde = c.utc_to_jde(dt)
        _show(c.from_jde(jde, getattr(a, "zone", "MED")), jde)
    elif a.cmd == "convert":
        dt = datetime.fromisoformat(a.utc.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        jde = c.utc_to_jde(dt); _show(c.from_jde(jde, a.zone), jde)
    elif a.cmd == "to-utc":
        h, m, s = (int(x) for x in a.time.split(":"))
        print(c.to_utc(a.year, a.lune, a.macaes, h, m, s, zone=a.zone).isoformat())
    elif a.cmd == "zones":
        for code, (k, name) in sorted(c.ZONES.items(), key=lambda kv: kv[1][0]):
            print(f"{code}  {k:+3d}  {k*15:+5d}°  {name}")
    elif a.cmd == "units":
        print(f"1 lusec    = {c.LUSEC_SI:.9f} SI s")
        print(f"1 macaes = {c.MACAES_HOURS:.6f} Earth h  (86 400 lusec)")
        print(f"1 lune     = {c.SYNODIC_DAYS} Earth days (30 macaes)")
        print(f"1 year     = 11 or 12 lunes, mean {c.ECLIPSE_YEAR_DAYS} days")
        print("\nRemember:  1 Mc ≈ 23 h 37 min  ·  64 Earth days ≈ 65 Mc  ·  30 Mc = 1 lunar day")
        print("           Sun: Mc 1 midnight · 8 sunrise · 16 noon · 23 sunset (any zone)")
        print(f"zone step  = 1 macaes 06:00 = {c.ZONE_STEP_LUSEC*c.LUSEC_SI/3600:.3f} Earth h")


if __name__ == "__main__":
    main()
