# 🌕 Selene Time System

**Civil time zones, units and a calendar for the Moon.** Every rule comes from lunar physics.

```
$ python -m selene convert 1969-07-20T20:17:40Z --zone TRQ
TE 0 · Nectar 09 · 21:07:34 TRQ          ← Apollo 11 lands
  season boreal summer (Sun at +1.28° selenographic)
  tide +0.1 cm   Earth 62% lit
```

## What's new about it

- **Macaes** (23.62 h): a human-scale day, exactly 1/30 of a lunar solar day. 1 **lusec** = 0.98435 s.
- **A year based on the Moon's own seasons.** Under Cassini's laws lunar seasons repeat every 346.62 days (the eclipse year), not 365.
- **The Saros is the leap cycle.** 223 lunes = 19 lunar years, so each Saros has 5 short years, plus one extra lune every 1216 years. Max error: 1 lune per millennium.
- **24 named solar zones** (Tranquillitatis, Copernicus, Von Kármán, Korolev …), plus two polar zones.
- **Polar Summer Time** replaces DST. It applies only where the Moon's ±1.54° solar swing matters: the poles.
- **Leap lusecs** track tidal drift of the lunation (the first falls in 2036).
- **LTC relativity**: lunar clocks run +56.02 µs/day fast.
- **Environment readouts**: solid-body tide (±8 cm), moonquake windows, Earth phase, libration, eclipse season, lunar equation of time.

## Use

```bash
python -m selene now --zone SHK        # live time at the south pole
python -m selene convert 2026-11-27T06:20Z --zone TRQ
python -m selene to-utc 61 1 1 00:00:00 --zone MED
python -m selene zones                 # list lunar time zones
python -m selene units                 # list lunar time units
python -m pytest                       # 22 tests, incl. Apollo 11 sun-elevation check
```

The live clock (`web/index.html`) is a single file you can open in any browser. It switches between EN and PT.

Full spec, prior-art comparison and anticipated objections: [docs/SPEC.md](docs/SPEC.md).

## License
MIT © Monica Macaes
