"""Fast run-length decoder.

All hot loops run in C; there is no per-pair Python bytecode on big inputs:
  * single-digit counts (every pair exactly "digit letter"): the input is
    viewed as an array of 16-bit pair codes with memoryview.cast("H") and
    one map over a flat list indexed by that code yields every run, with
    no translate, split, or token objects at all.  Odd positions are
    checked to be letters in chunks (a short sample first, so mixed-width
    inputs reject after copying only a few hundred bytes); any pair code
    outside "0a".."9z" maps to None, join raises TypeError, and decoding
    falls through to the general path below, byte for byte;
  * counts: translate every letter/LF to a space, then bytes.split() yields
    the count tokens in one C pass;
  * letters: one translate deletes the digits/LF and maps a-z to 0-25;
  * runs for counts 1..64 are precomputed once as tuples indexed by letter;
    a dict subclass fabricates a lazy run object for any larger count the
    first time that count is seen, so rare big counts cost almost nothing.
    A big count seen often enough (32 times, or 128 for counts over 256,
    where building 26 runs allocates more) promotes itself to a precomputed
    tuple in the table, so repeated big counts also stay in C loops instead
    of paying a Python __getitem__ and a fresh run allocation per pair;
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
_in_fd = _open(_in_dir + "/" + _name, O_RDONLY)
_data = read(_in_fd, 1048576)
if len(_data) == 1048576:
    # Input at least 1 MiB: keep reading instead of truncating it.
    _chunks = [_data]
    while _chunk := read(_in_fd, 1048576):
        _chunks.append(_chunk)
    _data = b"".join(_chunks)

_out = None
if len(_data) >= 8192:
    from itertools import repeat
    from operator import getitem, mul

    # Single-digit fast path: body (minus one trailing LF) must be an even
    # number of bytes with a letter at every odd position.  A 128-pair
    # sample rejects most mixed-width inputs before any large slice copy;
    # the rest is checked in 16 KiB chunks so a late multi-digit count
    # also rejects without copying the whole odd half first.
    _end = len(_data) - _data.endswith(b"\n")
    if not _end % 2 and _data[1:257:2].isalpha():
        _pos = 257
        while _pos < _end and _data[_pos : _pos + 16384 : 2].isalpha():
            _pos += 16384
        if _pos >= _end:
            # Flat table indexed by the 16-bit pair code (digit in the low
            # byte, letter in the high byte on little-endian hosts; on a
            # big-endian host every lookup misses to None, join raises
            # TypeError, and the general path below decodes instead).
            # Codes outside "0a".."9z" likewise stay None and fall through.
            _pair_table = [None] * 31290
            for _digit in range(10):
                _pair_table[
                    (97 << 8) + 48 + _digit : (123 << 8) + 48 + _digit : 256
                ] = map(mul, _SINGLES, repeat(_digit))
            try:
                _out = b"".join(
                    map(_pair_table.__getitem__, memoryview(_data)[:_end].cast("H"))
                )
            except TypeError:
                _out = None

if _out is None:
    _counts = _data.translate(
        bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz\n", b" " * 27)
    ).split()
    _letters = _data.translate(
        bytes.maketrans(b"abcdefghijklmnopqrstuvwxyz", bytes(range(26))),
        b"0123456789\n",
    )

if _out is None and len(_data) < 8192:
    _out = b"".join(
        [_SINGLES[letter] * int(count) for letter, count in zip(_letters, _counts)]
    )
elif _out is None:
    # General path; repeat/getitem/mul were imported above (len >= 8192).
    class _BigRun:
        """A run-tuple stand-in for a count above the precomputed range.

        Computes each run directly until the same count has been seen
        ``limit`` times, then replaces itself in the table with a tuple of
        all 26 runs.  The limit is higher for large counts because building
        the tuple allocates 26 runs of that length: a count seen only a few
        times (or once, however large) never pays for runs it does not use.
        """

        __slots__ = ("count", "limit", "seen", "table", "token")

        def __init__(self, count, token, table):
            self.count = count
            self.limit = 32 if count <= 256 else 128
            self.seen = 0
            self.table = table
            self.token = token

        def __getitem__(self, letter):
            self.seen += 1
            if self.seen == self.limit:
                run = tuple(map(mul, _SINGLES, repeat(self.count)))
                self.table[self.token] = run
                return run[letter]
            return _SINGLES[letter] * self.count

    class _RunTable(dict):
        """Count token -> tuple of 26 runs; lazy entries for big counts."""

        def __missing__(self, token):
            run = _BigRun(int(token), token, self)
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
