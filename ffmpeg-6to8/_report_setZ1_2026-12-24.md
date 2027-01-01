# setZ1 report — ff6 vs ff8, 2026-12-24

setZ1 = rows 101-200 of `samples_final_full_20261216.csv`, converted and compared end to end. No ship verdict.

- **Verdicts** come only from the original setup: the samples CSV, Kaltura's code and the compare harness.
- **Notes** hold the results of our own inquiries. They do not change a verdict.
- **ff6** = 6.0, **ff8** = 8.1.1.
- **One code version** for all converts and compares. The checksums are in `setZ1/frozen_code.md5` and still match.

## Verdicts

| Comparison | `Success` | `Failure` | Not completed |
|---|---|---|---|
| Prod vs ff6 | 92 | 8 | 0 |
| ff6 vs ff8 | 87 | 13 | 0 |
| Prod vs ff8 | 85 | 15 | 0 |

All 200 converts succeeded. 97 rows have video, 3 are audio only.

**Added 2026-12-28:** 23 of the 100 rows were converted with a command that differs from prod's, mostly in `-b:v`, because the
harness took the media info of the wrong file (H12 in `docs/ff6to8-issues-and-actions.md`). The harness is fixed, the rows were not
converted again. The verdicts here are those of the original run.

## Prod vs ff6: 8 failures

Values are prod / ff6.

| Row | Entry / asset | Reason | Note |
|---|---|---|---|
| 177 | `1_vtrbudpa` / `1_wdti1y8z` | durations, VMAF | Trimmed entry. Prod's original version against ff6 passes: 96.8 / 96.8 |
| 179 | `1_o65kzduk` / `1_etcedfhy` | durations, size, VMAF | Trimmed entry. Prod's original version against ff6 passes: 90.6 / 90.6 |
| 187 | `1_7g8xyg6x` / `1_pxim4efa` | durations, size | Trimmed entry, audio only. Prod's original version against ff6 passes |
| 182 | `1_yjsfuc66` / `1_w3ehq3ex` | bitrate 304.5 / 284.6 kb/s | Prod encoded the original upload, the CSV has the promoted copy (`route=asset`). Converted from the original upload, ff6 also gives 304.5 kb/s |
| 104, 180, 198 | `1_f4xk9aej`, `1_ag0edut1`, `1_f87qluri` | container `webm` / `matroska` | **False failure.** Both files have the same format; ffprobe reports `matroska,webm` for both. Kaltura's parser picks one name by the file extension: prod's file ends in `.webm`, ours has no extension, so it becomes `matroska`. VMAF is identical. Row 198 was checked with our file named `.webm`, and it passes |
| 133 | `1_lmu2c7rd` / `1_b0jh1dp7` | aspect ratio 1.77922 / 1.77917 | Prod used plain ffmpeg, our convert the chunked encoder: the customer's conversion profile switches it off. Same frame size, VMAF 91.1 / 91.1. Fixed in the harness after this run (H4) |

None of them points to a difference between prod's ff6 and ours.

## ff6 vs ff8: 13 failures

Values are ff6 / ff8.

| Row | Entry / asset | Reason | Values | Note |
|---|---|---|---|---|
| 109 | `1_6gf9ncge` / `1_qwmtylkv` | bitrate | 929 / 1014 kb/s | Color range |
| 117 | `1_8evj7ilv` / `1_foiqa0vq` | bitrate | 816 / 898 kb/s | Color range |
| 129 | `1_n9a0ws8a` / `1_jxg4cbn9` | bitrate | 199 / 222 kb/s | Color range |
| 152 | `1_2llg16hq` / `1_309fezg6` | bitrate | 3166 / 3509 kb/s | Color range |
| 154 | `1_whmq8xms` / `1_rs76yuyb` | bitrate | 329 / 352 kb/s | Color range |
| 170 | `1_2rf3r8se` / `1_9kvd0dbr` | bitrate | 555 / 583 kb/s | Color range |
| 182 | `1_yjsfuc66` / `1_w3ehq3ex` | bitrate | 285 / 322 kb/s | Color range |
| 193 | `1_904fr6tl` / `1_rb3eldym` | bitrate | 1188 / 1283 kb/s | Color range |
| 104 | `1_f4xk9aej` / `1_eituqtin` | CPU | 873 / 1895 s | VP8 on ARM. Repeats on 30 s of the same source |
| 180 | `1_ag0edut1` / `1_13iyxl29` | CPU | 91 / 184 s | VP8 on ARM |
| 198 | `1_f87qluri` / `1_y83cy0gg` | CPU | 124 / 225 s | VP8 on ARM. Also color range |
| 112 | `1_h8ntwkfe` / `1_9cxkggv4` | CPU | 119 / 137 s | Did not repeat in 3 more converts: ff6 129-134 s, ff8 128-131 s |
| 175 | `1_bqchiwdw` / `1_0nti2wjd` | duration | 5.8 / 6.8 s | The last frame of the source lasts 1 s. ff8 keeps it on screen, ff6 does not |

## Prod vs ff8: 15 failures

- **The 8 rows of prod vs ff6,** for the same reasons. Row 182 also has the color range.
- **Rows 109, 117, 129, 152, 154, 193:** color range.
- **Row 175:** the longer last frame.

## Changes in ff8

1. **Color range: regression, open** (Finding 1). 12 rows here, 8 of them over the 5% bitrate limit. Row 130 passes, but
   loses the most quality: VMAF 90.7 / 87.4. New: VP8 has it too (row 198).
2. **VP8 and VP9 encoding on ARM: regression, new** (Finding 5). About twice the CPU. All 3 VP8 rows. Not on x86.
3. **Last frame: behaviour change that might lead to possible regression, new** (Finding 6). 1 row.
4. **First frame: behaviour change that might lead to possible regression** (Finding 2). ff6 and prod drop it in the same 27 of
   97 videos, ff8 in none.
5. **HEVC decoding on ARM: less than half the CPU.** Row 127, a 4K HEVC source: 272 / 138 s, and the same in 3 more converts.
   Decoding alone: 42 / 19 s. Tested on this one source.

## Known harness and source issues in this set

- **Slow fragmented MP4 sources** (Finding 3): rows 117, 130 and 198. One open takes 625, 314 and 43 S3 connections. All three
  completed.
- **Row 148** is a WebM source and also slow. The reason was not checked.
- **Rotated sources** (Finding 4): rows 151 and 172. The rotation fix was live before this run, and both pass with normal VMAF
  scores.

## Recommendations

From our own tests, not part of the verdicts:

1. **Add `-color_range tv`.** Tested on all 12 rows: limited range again, and the bitrate returns to within 3% of ff6 in 10
   of the 11 H.264 rows; the VP8 row returns to ff6's file size. Row 154 becomes 28% smaller than ff6, with the same quality (VMAF
   97.05 / 97.06): a static screen with invisible noise.
2. **Rebuild ff8 for ARM with an optimized libvpx,** and measure again. The missing optimization is our guess, not confirmed.
3. **Decide on the last frame** (Finding 6).
4. **Name the renditions with their real extension** in the compare, or ignore `webm` / `matroska`.

## Not explained

Rows 171 (`1_nylkblnl`, 84.5 / 85.9) and 196 (`1_iglb3r84`, 49.0 / 51.6): ff8 scores 1.5 and 2.5 VMAF points higher, without the
dropped first frame. Both are below the 3-point limit.

## Where things are

- **Results:** `TestBench.11/ff8tests/convert/setZ1`: `compare_*.rep` and `.log`, the renditions, and `run/` with the start and end of
  every row.
- **Our tests:** grav4 `/tmp/setZ1`. Lost if the pod restarts.
- **Rows 117, 130 and 148** have slow sources. They ran 2.7 to 5.4 hours each in prod vs ff6, with the original setup.
