# Third-party notices

mediarescue itself is MIT licensed — see [LICENSE](LICENSE). This file says, file by file, what
else travels inside the installer and under which licence.

The short version: **two media components** (ffmpeg, LGPL v3; mp3val, GPL v3), **one packaging tool**
(PyInstaller, GPL v2 with an exception that explicitly allows this), and **the Python runtime and
the C libraries CPython itself links** (PSF plus the usual permissive set). Every licence text
referenced below is in `licenses/`, both next to this file and inside `_internal\licenses\`, and
the installer copies them to `{app}\licenses\`.

## What ships, and under what

| File(s) in the installed folder | Component | Licence | Text |
|---|---|---|---|
| `mediarescue.exe`, `mediarescue-window.exe` (the frozen payload) | mediarescue (this project) | MIT | [`LICENSE`](LICENSE) |
| bootloader embedded in both exes | **PyInstaller 6.22.3** | GPL-2.0 **with the bootloader exception** | [`licenses/PYINSTALLER.txt`](licenses/PYINSTALLER.txt) |
| `python314.dll`, `_socket.pyd`, `_queue.pyd`, `_multiprocessing.pyd`, `_wmi.pyd`, `select.pyd` | **CPython 3.14.9** | PSF-2.0 | [`licenses/PYTHON.txt`](licenses/PYTHON.txt) |
| `tcl90.dll`, `tcl9tk90.dll`, `_tkinter.pyd` | **Tcl/Tk 9.0** | BSD-style (Tcl/Tk terms) | [`licenses/TCL-TK.txt`](licenses/TCL-TK.txt) |
| `libcrypto-3-x64.dll`, `libssl-3-x64.dll`, `_ssl.pyd`, `_hashlib.pyd` | **OpenSSL 3** | Apache-2.0 | [`licenses/APACHE-2.0.txt`](licenses/APACHE-2.0.txt) |
| `zlib1.dll` | **zlib** | Zlib | [`licenses/ZLIB.txt`](licenses/ZLIB.txt) |
| `libffi-8.dll`, `_ctypes.pyd` | **libffi** | MIT | [`licenses/LIBFFI.txt`](licenses/LIBFFI.txt) |
| `libtommath.dll` | **LibTomMath** | public domain | [`licenses/LIBTOMMATH.txt`](licenses/LIBTOMMATH.txt) |
| `_decimal.pyd` | **libmpdec** | BSD-2-Clause | [`licenses/LIBMPDEC.txt`](licenses/LIBMPDEC.txt) |
| `_lzma.pyd` | **XZ Utils / liblzma** | public domain (0BSD-style) | [`licenses/XZ-UTILS.txt`](licenses/XZ-UTILS.txt) |
| `_bz2.pyd` | **bzip2 1.0.8** | BSD-like (Julian Seward) | inside `licenses/PYTHON.txt` |
| `pyexpat.pyd` | **Expat** | MIT | [`licenses/EXPAT.txt`](licenses/EXPAT.txt) |
| `_zstd.pyd` | **Zstandard** | BSD-3-Clause | [`licenses/ZSTD.txt`](licenses/ZSTD.txt) |
| `unicodedata.pyd` | **Unicode Character Database** | Unicode-3.0 | [`licenses/UNICODE.txt`](licenses/UNICODE.txt) |
| `VCRUNTIME140.dll`, `VCRUNTIME140_1.dll` | **Microsoft Visual C++ Runtime** | Microsoft redistributable terms | not reproduced; see below |
| `ffmpeg.exe`, `ffprobe.exe`, `avcodec-63.dll`, `avformat-63.dll`, `avutil-61.dll`, `avfilter-12.dll`, `avdevice-63.dll`, `swresample-7.dll`, `swscale-10.dll` | **FFmpeg** | LGPL-3.0-or-later | [`licenses/LGPL-3.0.txt`](licenses/LGPL-3.0.txt) |
| `mp3val.exe` | **mp3val 0.1.8** | GPL-3.0-or-later | [`licenses/GPL-3.0.txt`](licenses/GPL-3.0.txt) |

`mediarescue doctor` prints the exact ffmpeg and ffprobe version in the installed folder, so the
build described here can be checked against the one actually on disk. Where each licence text was
fetched from, with a hash, is in [`licenses/SOURCES.md`](licenses/SOURCES.md).

## FFmpeg — LGPL v3

Build: `ffmpeg-master-latest-win64-lgpl-shared` from [BtbN/FFmpeg-Builds](https://github.com/BtbN/FFmpeg-Builds),
configured `--enable-version3 --enable-shared --disable-static --disable-libx264 --disable-libx265`.
That configuration is **LGPL v3** — which is what `ffmpeg -L` in the installed folder prints — and it
contains no GPL-only component: no x264, no x265, no `--enable-gpl`.

**Relinking.** FFmpeg ships as separate DLLs beside the exe, so you are free to replace those DLLs
with your own compatible build: drop in an `avcodec-*.dll` and the program uses it. That freedom is
why this project stopped shipping a single static binary.

Source: <https://ffmpeg.org/download.html> and the build scripts linked above.

## PyInstaller — GPL v2 with the bootloader exception

The frozen exe embeds the PyInstaller bootloader. PyInstaller is GPL-2.0 **plus an explicit
exception**, quoted in `licenses/PYINSTALLER.txt`, that permits distributing bundled applications
under their own licence, including proprietary ones. That exception is what allows this MIT project
to ship a frozen binary at all; the full terms travel with the product so nobody has to take our
word for it.

## Python and the C libraries it links

`python314.dll` is CPython 3.14.9, licensed PSF-2.0. The same DLL statically contains the permissive
libraries CPython vendors — bzip2, Expat, zlib, libffi, libmpdec, liblzma and the Unicode character
tables — whose terms are reproduced in the files named in the table. Tcl/Tk is **not** covered by the
Python licence text and ships as its own pair of DLLs plus `_tkinter.pyd` under its own BSD-style
terms. Both exes share the same `_internal` folder, so the Tcl/Tk files travel with the command line
build too; only the GUI imports them.

## Microsoft Visual C++ Runtime

`VCRUNTIME140.dll` and `VCRUNTIME140_1.dll` are redistributed under the Microsoft Visual Studio
licence terms for redistributable files, which permit shipping them alongside an application. That
text is Microsoft's and is not reproduced here. On any machine with the VC++ 2015-2022
redistributable installed, the runtime is present system-wide anyway.

## Optional external tools (not bundled)

`mp3val` is looked up on `PATH` or via `MEDIARESCUE_MP3VAL`. It is **not** part of this package and
is not installed by the installer; it is GPL v2, licensed separately by its own authors.

## When this list goes stale

Notices rot quietly: a dependency gets added, a DLL appears, nobody updates the table. The packaging
test fails if a licence text listed here stops being shipped, but it cannot know about a component
that was never listed. If you find one, open an issue naming the file from the installed `_internal`
folder.
