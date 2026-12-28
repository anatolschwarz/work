# ff6 → ff8 issues

The one place for known issues of the FFmpeg 6.0 → 8.1.1 upgrade: found, solved and open. Last update: 2026-12-28.

- **State:** OPEN, SOLVED (the solution is in place), or ACCEPTED (known, no action).
- **Update** a row when an issue is found, solved or accepted. Details stay in the linked documents.
- Tasks that are not tied to an issue are in the latest `_handover_*_claude.md`.

**Codes**

| Code | Meaning |
|---|---|
| O1, O2, ... | **O**perational issue: a change in ff8 that can affect production |
| H1, H2, ... | **H**arness issue: a problem in the test code, not in ffmpeg |
| S1, S2, ... | **S**amples issue: a problem in the samples CSV or in how it was collected |
| F1 to F6 | **F**inding 1 to 6 in `_findings_2026-12-23.md` |

A code belongs to its issue for good: a solved issue keeps it, a new one gets the next number.

In the column "Details": setX = `_findings_2026-08-30.md`, setZ = `_report_setZ_2026-12-24.md`,
setZ1 = `_report_setZ1_2026-12-24.md`.

## Operational issues (ff8 in production)

| # | Issue | State | Found in | Solution | Details |
|---|---|---|---|---|---|
| O1 | **Color range.** Full-range sources stay full range; ff6 converts them to limited. Bitrate up to 13% higher | OPEN | setZ 9 rows, setZ1 12 rows | Add `-color_range tv` next to `-pix_fmt yuv420p`. Tested on all 21 rows, not applied. H.265 and AV1 need it separately | F1 |
| O2 | **VP8/VP9 encoding on ARM takes twice the CPU.** The libvpx in the ff8 ARM build runs without NEON. x86 is not affected | OPEN | setZ1, rows 104, 180, 198 | Rebuild libvpx with NEON and measure again. The build script `build-ffmpeg.sh` is needed to see why | F5 |
| O3 | **First frame.** At 30 fps with B-frames, ff6 and prod drop the first frame, ff8 keeps it. Prod has worked this way since 2022-07-10 | OPEN: behaviour change that might lead to possible regression | setZ 25 rows, setZ1 27 rows | To be decided | F2 |
| O4 | **Last frame.** ff8 keeps it for its full duration, ff6 for one frame. In one row the video is 1 s longer | OPEN: behaviour change that might lead to possible regression | setZ1, row 175 | To be decided | F6 |
| O5 | **ffprobe 8.1.1 has no `pkt_duration_time`.** `KFFMpegMediaParser.php` uses it in lines 1012 and 1172 | OPEN in production | setZ converts | Use `duration_time`. Done only in the harness copy, line 1172 | — |
| O6 | **`1_hv3fszcl`, 540p and up:** ff8 scores 6-7 VMAF points higher than ff6 and prod | OPEN | setX, s13-s15 | Check whether it is O3: setX ran before harness issue H1 was fixed | `CLAUDE.md` |

**Improvement in ff8:** HEVC decoding on ARM takes less than half the CPU. Tested on one source (setZ1, row 127).

Changes known from the changelogs but not met in any set: `ffmpeg_6.0_to_8.1_risk_matrix.md`.

## Test issues: harness

| # | Issue | State | Found in | Solution | Details |
|---|---|---|---|---|---|
| H1 | Shift detection missed outputs that are early: false VMAF failures | SOLVED 2026-12-23 | setZ, 10 rows | `test_kdl_compare.php`, commit `9e9f347` | F2 |
| H2 | Rotated sources were rotated twice: VMAF of about 2 | SOLVED 2026-12-24 | setZ, row 54 | `test_kdl_compare.php`, commit `9f6bfbe` | F4 |
| H3 | `ERR` VMAF on both sides counted as `Success` | SOLVED 2026-12-24 | setZ, row 54 | `samples_processing.py`, commit `f1e799d` | setZ |
| H4 | CE on/off did not follow prod | SOLVED 2026-12-27 | setZ1, row 133 | `test_ffmpeg8.php`, `doKdl`: taken from CSV column 8 | setZ1 |
| H5 | Deleted assets were not found, the convert failed | SOLVED 2026-12-23 | setX s10, setZ | `test_ffmpeg8.php`, `doKdl`, commit `a05d4ba`. s10 was not rerun | setX |
| H6 | CPU was reported but not judged | SOLVED 2026-12-24 | setZ | `samples_processing.py`: counts in ff6 vs ff8 | setZ |
| H7 | `-kdl 2` ignored the customer's conversion profile: content awareness, two-pass, `OverloadParams` | SOLVED 2026-12-28 | setX s40-s42; setZ1 row 159 | `test_ffmpeg8.php`, `doKdl`: applies the settings of the profile with prod's own function. All 200 commands of setZ and setZ1 are equal to prod's. The settings are today's: if the customer changed them after the convert, the command can differ | setX |
| H8 | `-kdl 2` can take the frame size from the current, trimmed source | SOLVED 2026-12-28 | setZ, row 39 | Solved by H12. Row 39 now gets 1832x982, as prod's original output | setZ |
| H9 | Our outputs have no file extension, so VP8 fails against prod on `webm` / `matroska`. False failure | SOLVED 2026-12-28 | setZ1, rows 104, 180, 198 | `test_ffmpeg8.php`, `samples_processing.py`: our outputs and convert logs get the extension of prod's file. Tested on 3 VP8 rows and one mp4 row. The new compare does not find outputs from before | setZ1 |
| H10 | Slow sources (fragmented MP4) block a run for hours | SOLVED 2026-12-28 | setZ row 27, setZ1 rows 117, 130 | `samples_processing.py`: a fragmented MP4 source is copied to the pod before its compare. setZ row 27 takes 8 minutes | F3 |
| H11 | setX s48-s50, `1_m35j8fvw`: results without convert logs | ACCEPTED | setX | setX was only a calibration, no rerun | setX |
| H12 | **`-kdl 2` took the media info of the entry's current original, not of prod's source.** Mostly a wrong `-b:v`. Affects 17,546 `_import` rows and some others | SOLVED 2026-12-28 | full CSV | `test_ffmpeg8.php`, `doKdl`: by the asset id in the file name, or CSV column 2. Commands equal to prod's in 100 such rows: 21 before, 97 after | — |
| H13 | **The command is built from the media info of the wrong file** when the source is another entry's `_import` file. The name has no asset id, so the harness uses CSV column 2, which is the asset of another file. The bitrate or the frame size can be wrong. 206 rows | ACCEPTED | full CSV, for example row 339 | The user decided not to fix it. If one of these 206 rows fails on bitrate or frame size, check this first | — |

## Test issues: samples CSV

In S1-S3 the source and prod's output do not belong together, because the CSV reads the asset as it is now, not as it was when
prod converted it.

| # | Issue | State | Found in | Solution | Details |
|---|---|---|---|---|---|
| S1 | **Trimmed entries:** the output is a later version than the source | SOLVED 2026-12-28 | setZ rows 2, 39; setZ1 rows 177, 179, 187 | `samples_generate.py` takes the source from the convert log of prod's current output. 9,795 `bj` rows of the full CSV corrected. The 5 trimmed rows now pass prod vs ff6 | setZ, setZ1 |
| S2 | **Wrong source:** the promoted copy instead of the original upload | SOLVED 2026-12-28 | setX, 9 rows; setZ row 17; setZ1 row 182 | `samples_generate.py` takes the source of the `asset` rows from prod's convert log. The full CSV is corrected: 2,680 rows fixed, 54 removed (no log, or the source is missing on S3). The old file is `samples_final_full_20261216_before_srcfix.csv`. Rows 17 and 182 now pass prod vs ff6 | setX |
| S3 | **Replaced entries:** the assets point to another entry's files | SOLVED | setX s32, s33, s34, s40 | The CSV takes the source from the convert job. 9 such rows in setZ and setZ1 pass prod vs ff6 | setX |
| S4 | No command in column 8: 366 of 172,678 rows. The engine is then unknown in 355 of them | ACCEPTED | full CSV | The user decided to skip these rows | — |
| S5 | `samples_recover.sh` has a partner condition that the original query does not have | ACCEPTED | code review | The condition stays; `samples_chunk.sh` has the same one | `CLAUDE.md` |
| S6 | 423 to 561 rows outside the date window, 35,645 `_import` rows, replaced-entry rows | ACCEPTED | full CSV | All stay. Replaced-entry rows: see S3 | `CLAUDE.md` |
