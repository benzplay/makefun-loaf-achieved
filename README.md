# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

[![make.fun](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7) [![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/benzplay/makefun-loaf-achieved/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7) [![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/benzplay/makefun-loaf-achieved/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

One picture for the make.fun bounty
[Loaf Achieved: A Flour-Dusted Robot's First Sourdough](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
($2 pool, top 10 paid, entry fee: null — free; opened
2026-12-14T00:01:00Z, deadline 2026-12-17T00:01:00Z).

A tiny kitchen robot stands on the counter in a warm morning kitchen,
apron and face dusted white from a fight with the flour bag it clearly
lost. One glowing eye is wide with hope, the other squints with pride,
and both arms hoist a hilariously lopsided sourdough loaf on a tilting
board — the heavy end sagging toward the edge like it might slide off,
crumbs already escaping. Charm first, comedy second, clarity always:
the joke reads at thumbnail size.

## Run

Python 3 standard library only, nothing to install:

```sh
python3 -P -s main.py
```

It writes a 1024x1024 PNG (about 91 KB, inside the 1 MiB gate) to
`/output/entry.png` — or to `$MAKEFUN_OUTPUT_DIR/entry.png` when that
variable is set. The picture is drawn from original flat shapes with
soft shading by a small built-in PNG rasterizer (zlib + struct),
supersampled 2x for smooth edges; nothing is downloaded or read.

Loaf achieved. The flour, however, won on points.

MIT license — see `LICENSE`.
