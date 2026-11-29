# Third-party notices

mediarescue itself is MIT licensed — see [LICENSE](LICENSE). It ships one third-party component,
and this file says exactly which build of it travelled with your copy.

## ffmpeg / ffprobe — LGPL v3

The installer carries a **shared** FFmpeg build:

| File | Where | Licence |
|---|---|---|
| `ffmpeg.exe` | `_internal\` | LGPL v3 |
| `ffprobe.exe` | `_internal\` | LGPL v3 |
| `avcodec-*.dll`, `avformat-*.dll`, `avutil-*.dll`, `avfilter-*.dll`, `swresample-*.dll`, `swscale-*.dll`, `avdevice-*.dll` | `_internal\` | LGPL v3 |

Build: `ffmpeg-master-latest-win64-lgpl-shared` from the BtbN FFmpeg-Builds project
(<https://github.com/BtbN/FFmpeg-Builds>), configured with `--enable-version3 --enable-shared
--disable-static --disable-libx264 --disable-libx265`. No GPL-only component is included: there is
no x264, no x265, and no `--enable-gpl` in that configuration. The version string of the exact
build that shipped is printed by `mediarescue doctor` and by `ffmpeg.exe -version`.

Full licence text: [licenses/LGPL-3.0.txt](licenses/LGPL-3.0.txt). FFmpeg source:
<https://ffmpeg.org/download.html> and the build scripts above.

**Relinking.** Because FFmpeg is shipped as separate DLLs next to the exe, you are free to replace
those DLLs with your own build of the same library — drop in a compatible `avcodec-*.dll` and the
program uses it. That is the relinking freedom LGPL v3 asks us to preserve, and it is why this
project stopped shipping a single static binary.

## Optional external tools (not bundled)

`mp3val` is looked up on `PATH` or via `MEDIARESCUE_MP3VAL`; it is not part of this package and not
installed by the installer. Its licence is its own (GPL v2).
