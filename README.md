# Fastest Run-Length Decoder in Python 3.13

[![make.fun · u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/chenweibo751-blip/rle-decoder-20261225/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8/chenweibo751-blip/rle-decoder-20261225/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-run-length-decoder-in-python-3-046114c8)

A run-length decoder that keeps every hot loop in C: counts are split out with one `bytes.translate` + `split`, letters are mapped to 0-25 by a second translate, runs for counts 1-64 are precomputed as letter-indexed tuples (larger counts get a lazy stand-in object on first sight), and two nested `map(getitem, ...)` loops pick every run before a single `join` and `writev`. Small inputs skip the table build entirely.

Run it with `python3 -P -s main.py`. It reads the one file in `$MAKEFUN_INPUT_DIR` (`/input` by default) and writes the decoded string plus a single LF to the matching `.out` file in `$MAKEFUN_OUTPUT_DIR` (`/output` by default).
