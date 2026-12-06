# Related tools, and what they actually do for the gaps here

`mediarescue` covers ISO-BMFF damage and H.264/AV1 payloads. Some damage classes are better
served by other tools, so this page records what was **measured on this machine** rather than
what the homepages claim. Every number below comes from

```bash
ffmpeg -v error -i <file> -f null -    # count the lines; zero means the pictures decode
```

on a fixture with a known, injected defect.

## Reference-based MP4 rebuild — `untrunc` (anthwlock fork)

Rebuilds `moov` from a working file of the same recording. Closest cousin to `graft`/`flatten`.

```bash
untrunc working.mp4 broken.mp4      # writes broken.mp4_fixed.mp4
```

**Measured** on a fragmented fixture (`ftyp`+`moov` cut off, reference available):

| | duration | decode errors |
|---|---|---|
| `untrunc` | 4.040 s | **3** (`missing picture in access unit`, `no frame!`) |
| `mediarescue flatten` | 4.097 s | **0** |

Diagnosis: for the damage classes this tool understands, `flatten` is cleaner. Reach for `untrunc`
when `mediarescue` *refuses* — HEVC/GoPro/Sony XAVC recordings, or files where SPS/PPS only ever
existed in the lost index. Download: <https://github.com/anthwlock/untrunc/releases>.

## MP3 structure repair — `mp3val`

Validates MPEG frame headers, rebuilds the Xing/VBR header and drops unreadable frames.

```bash
mp3val -f -nb damaged.mp3          # rewrites in place; keep a copy
```

**Measured** on an MP3 whose middle 40% was overwritten:

```
before:  2 decode error lines
         WARNING: Wrong number of MPEG frames specified in Xing header (116 instead of 71)
after:   0 decode error lines, file rebuilt
```

Diagnosis: this is the one tool that closes a gap `mediarescue` openly has — damage inside MP3 is
detected by `scan --deep` but cannot be repaired by rewriting the container.

**Now wired in.** `fix --deep damaged.mp3 -o fixed.mp3` runs `mp3val -f -nb` on a copy and then
decode-verifies the result. Measured end to end on the fixture above:

```
strategy: mp3val     duration 1.798 s     decode errors 0     exit 0
```

It is optional: without the binary the run still happens, the notes say
`mp3val is not installed`, and the exit code reflects that the damage is still there. Point at a
non-PATH copy with `MEDIARESCUE_MP3VAL`.

## AVI index rebuild — `DivFix++`

Rebuilds a broken AVI index (`idx1`) and strips dead sections. Windows-only, last release 2010.

Diagnosis: **no longer needed for the index case.** AVI has no mandatory central index — libavformat
rescans `movi`, so a file whose `idx1` was cut off still plays, and a header scan sees nothing
wrong. Two index failures are worth reporting, and both are now handled here:

| Fixture | `scan` before | after |
|---|---|---|
| `idx1` cut off with the tail (file 15% short) | `healthy` (wrong) | `corrupt-index`, repairable |
| every `idx1` entry shifted 64 bytes, chunks intact | `healthy` (wrong) | `corrupt-index`, 382/382 entries caught |
| `fix` on the shifted-index file | — | new index, 382/382 entries valid, 0 decode errors |

The repair is `remux` with `-fflags +ignidx`: the demuxer rescans instead of trusting the index
and writes a fresh one. `DivFix++` still has a place for AVI files whose *pictures* are damaged
(truncated captures, broken `movi`), which is a different problem.

## MKV — `mkvmerge` (MKVToolNix)

`mkvmerge -o fixed.mkv damaged.mkv` re-muxes the file, which rebuilds cues and the segment index.
It cannot repair damaged payload, only the container bookkeeping.

Diagnosis: **not measured** — the portable build is a 40 MB 7z and nothing on this machine can
extract it. Worth trying for MKV files that play but refuse to seek.

## Raw-disk carving — PhotoRec

Recovers whole files from a device without a filesystem, which `mediarescue` deliberately does
not do. Use it when the file no longer exists, not when it is damaged.

## ffmpeg flags already used internally

- `-fflags +discardcorrupt` — drop packets the demuxer can see are broken
- `-err_detect ignore_err` — keep going instead of aborting on the first bad packet
- `-f h264` + `-c copy` — the rebuild path `carve` uses

## Summary

| Gap | Best tool | Status |
|---|---|---|
| MP4 index lost, reference exists | `flatten` / `graft` here, `untrunc` for exotic codecs | covered, cross-checked |
| MP3 damage | `mp3val` | **integrated** — ships inside the installer, used automatically |
| AVI index | `corrupt-index` + remux `+ignidx` here | **covered** — measured 382/382 entries |
| MKV bookkeeping | `mkvmerge` | unmeasured, manual fallback |
| AV1 head damage | `salvage` here (needs a later keyframe) | covered |
| File deleted entirely | PhotoRec | out of scope |
