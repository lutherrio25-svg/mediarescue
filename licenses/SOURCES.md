# Where these texts came from

Retrieved 2026-11-29, verbatim, by `curl` — none of them were retyped, because a licence text
typed from memory is worse than no licence text. Re-fetch from the URL in the same row to check one
against upstream: the leading bytes of the SHA-256 are given so a changed upstream copy is obvious.

| File | Upstream | Bytes | sha256 (first 16) |
|---|---|---|---|
| `APACHE-2.0.txt` | <https://www.apache.org/licenses/LICENSE-2.0.txt> | 11 358 | `cfc7749b96f63bd3` |
| `EXPAT.txt` | <https://raw.githubusercontent.com/libexpat/libexpat/master/expat/COPYING> | 1 144 | `31b15de82aa19a84` |
| `LGPL-3.0.txt` | <https://www.gnu.org/licenses/lgpl-3.0.txt> | 7 652 | `e3a994d82e644b03` |
| `GPL-3.0.txt` | <https://www.gnu.org/licenses/gpl-3.0.txt> | 35 149 | `3972dc9744f6499f` |
| `LIBFFI.txt` | <https://raw.githubusercontent.com/libffi/libffi/master/LICENSE> | 1 132 | `17b64dc60f3b6897` |
| `LIBMPDEC.txt` | mpdecimal 2.5.1 release tarball, `LICENSE.txt` | 1 359 | `b07528d8b1dbf1e2` |
| `LIBTOMMATH.txt` | <https://raw.githubusercontent.com/libtom/libtommath/master/LICENSE> | 1 257 | `2fa64b163659f419` |
| `PYINSTALLER.txt` | `pyinstaller-6.22.3.dist-info/licenses/COPYING.txt` in the build environment | 32 604 | `0598064c7d2718e3` |
| `PYTHON.txt` | `LICENSE.txt` of the CPython 3.14.9 Windows build used by `packaging/mediarescue.spec` | 23 601 | `e745807dbaab26bb` |
| `TCL-TK.txt` | <https://raw.githubusercontent.com/tcltk/tcl/main/license.terms> | 2 255 | `c0a69a2bfd757361` |
| `UNICODE.txt` | <https://www.unicode.org/license.txt> | 1 995 | `e7a93b009565cfce` |
| `XZ-UTILS.txt` | <https://raw.githubusercontent.com/tukaani-project/xz/master/COPYING> | 3 119 | `616a3ad264ce29b8` |
| `ZLIB.txt` | <https://raw.githubusercontent.com/madler/zlib/master/LICENSE> | 1 002 | `e32ff4e00d9d9493` |
| `ZSTD.txt` | <https://raw.githubusercontent.com/facebook/zstd/dev/LICENSE> | 1 549 | `7055266497633c90` |

Three of them are version-bound to the build rather than to a moving branch: `PYTHON.txt` and
`PYINSTALLER.txt` come from the exact interpreter and PyInstaller version the installer was built
with, and `LIBMPDEC.txt` from the mpdecimal release CPython vendors. When the build moves to a new
Python, refresh those two; the packaging test only checks that a text is present and recognisable,
not that it is the newest one.
