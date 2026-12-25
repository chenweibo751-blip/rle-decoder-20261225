"""Fast run-length decoder.

All hot loops run in C; there is no per-pair Python bytecode on big inputs:
  * counts: translate every letter/LF to a space, then bytes.split() yields
    the count tokens in one C pass;
  * letters: one translate deletes the digits/LF and maps a-z to 0-25;
  * runs for counts 1..64 are precomputed once as tuples indexed by letter;
    a dict subclass fabricates a lazy run object for any larger count the
    first time that count is seen, so rare big counts cost almost nothing;
  * map(getitem, map(table.__getitem__, counts), letters) picks every run
    through two C-level map loops, and b"".join stitches the answer.
Small inputs skip the table build (and its imports) and decode directly.
The answer goes out with one writev, then _exit skips interpreter teardown.
"""

from os import O_CREAT, O_RDONLY, O_TRUNC, O_WRONLY, _exit, environ, listdir
from os import open as _open
from os import read, write, writev

_SINGLES = b"a b c d e f g h i j k l m n o p q r s t u v w x y z".split()
_in_dir = environ.get("MAKEFUN_INPUT_DIR", "/input")
_out_dir = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
_name = listdir(_in_dir)[0]
_data = read(_open(_in_dir + "/" + _name, O_RDONLY), 1048576)
_counts = _data.translate(
    bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz\n", b" " * 27)
).split()
_letters = _data.translate(
    bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz", bytes(range(26))),
    b"0123456789\n",
)

if len(_data) < 8192:
    _out = b"".join(
        [_SINGLES[letter] * int(count) for letter, count in zip(_letters, _counts)]
    )
else:
    from itertools import repeat
    from operator import getitem, mul

    class _BigRun:
        """A run-tuple stand-in for a count above the precomputed range."""

        __slots__ = ("count",)

        def __init__(self, count):
            self.count = count

        def __getitem__(self, letter):
            return _SINGLES[letter] * self.count

    class _RunTable(dict):
        """Count token -> tuple of 26 runs; lazy entries for big counts."""

        def __missing__(self, token):
            run = _BigRun(int(token))
            self[token] = run
            return run

    _keys = (
        b"1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 "
        b"25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 "
        b"46 47 48 49 50 51 52 53 54 55 56 57 58 59 60 61 62 63 64"
    ).split()
    _table = _RunTable(
        zip(_keys, [tuple(map(mul, _SINGLES, repeat(n))) for n in range(1, 65)])
    )
    _out = b"".join(map(getitem, map(_table.__getitem__, _counts), _letters))

_fd = _open(_out_dir + "/" + _name[:-2] + "out", O_WRONLY | O_CREAT | O_TRUNC, 0o666)
_written = writev(_fd, (_out, b"\n"))
if _written < len(_out):
    _rest = memoryview(_out)[_written:]
    while _rest:
        _rest = _rest[write(_fd, _rest):]
    write(_fd, b"\n")
elif _written == len(_out):
    write(_fd, b"\n")
_exit(0)
