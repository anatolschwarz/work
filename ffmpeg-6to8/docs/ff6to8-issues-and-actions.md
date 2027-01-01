# ff6 → ff8 issues and actions

The one place for known issues of the FFmpeg 6.0 → 8.1.1 upgrade: found, solved and open. Last update: 2027-01-01.

An issue is found in one of two ways: by an event, in a test or in operation (codes O, H, S), or by analysis, before it
happens (a risk, code R). In both cases an action is taken: a fix, an acceptance, or another decision.

- **State:** OPEN, SOLVED (the solution is in place), or ACCEPTED (known, no action).
- **Update** a row when an issue is found, solved or accepted. Details stay in the linked documents.
- Tasks that are not tied to an issue are in the latest `_handover_*_claude.md`.

**Codes**

| Code | Meaning |
|---|---|
| O1, O2, ... | **O**perational issue: a change in ff8 that can affect production |
| H1, H2, ... | **H**arness issue: a problem in the test code, not in ffmpeg |
| S1, S2, ... | **S**amples issue: a problem in the samples CSV or in how it was collected |
| R1, R2, ... | **R**isk: an issue found by analysis. The full list is in `ffmpeg_6.0_to_8.1_risk_matrix.md` |
| F1 to F8 | **F**inding 1 to 8 in `_findings_2026-12-23.md` |

A code belongs to its issue for good: a solved issue keeps it, a new one gets the next number.

In "Details": setX = `_findings_2026-08-30.md`, setZ = `_report_setZ_2026-12-24.md`,
setZ1 = `_report_setZ1_2026-12-24.md`, setZ2 = `_report_setZ2_2026-12-29.md` (rows 1-300, so it includes the rows of setZ and setZ1),
setZ3 = `_report_setZ3_2027-01-01.md` (rows 301-400, with the fixes of O1 and O5).

## Operational issues (ff8 in production)

Each issue is described below the tables. In an O issue, "Risk" is the code of the risk that foresaw it; without it, the issue was not foreseen.

**Found in tests or in operation**

| # | Issue | State | ToDo |
|---|---|---|---|
| O1 | Color range | SOLVED | H.265 (with 10-bit and HDR) and AV1: dedicated test set after the fixes. VP9 is irrelevant. Check 2 `copy` flavor params |
| O2 | VP8/VP9 encoding on ARM takes twice the CPU | OPEN |  |
| O3 | First frame | ACCEPTED |  |
| O4 | Last frame | ACCEPTED |  |
| O5 | ffprobe 8.1.1 has no `pkt_duration_time` | SOLVED |  |
| O6 | `1_hv3fszcl`, 540p and up | SOLVED |  |
| O7 | Color tags | ACCEPTED | Play the ff8 outputs in the Kaltura player |
| O8 | More CPU seconds on x86 when the encoding is light | ACCEPTED |  |
| O9 | CVE-2026-8461, MagicYUV decoder, CVSS 8.8 | OPEN |  |
| O10 | The `drawtext` filter is missing in the ff8 build | OPEN |  |

**Found by analysis (risks)**

A risk is added here when work on it starts. Risks without a row here or in the "Risk" line of an O issue are still to be handled:
see `ffmpeg_6.0_to_8.1_risk_matrix.md`.

| # | Issue | State | ToDo |
|---|---|---|---|
| R4 | ffprobe 8.1.1 has no `coded_picture_number` | SOLVED |  |
| R12 | One extra frame in constant frame rate outputs of variable frame rate sources | ACCEPTED |  |

**Improvement in ff8:** HEVC decoding on ARM takes less than half the CPU. Tested on one source (setZ1, row 127). In
setZ2, 14 of the 16 rows with an HEVC source took less CPU with ff8, on ARM and on x86.

### O1. Color range

Full-range sources stay full range; ff6 converts them to limited. Bitrate up to 19% higher, VMAF up to 3.3 points lower

- **State:** SOLVED
- **Risk:** R11
- **Found in:** setZ 9 rows, setZ1 12 rows, setZ2 34 rows
- **Solution:** Add `-color_range tv` in `KDLOperatorFfmpeg6_0.php`. Tested OK on H.264 and VP8. In setZ3 all 15 videos with a full-range source get limited-range output
- **ToDo:**
  - H.265 and AV1: dedicated test set after the fixes. VP9 is irrelevant
  - H.265 10-bit and HDR: add a few samples to that set. Flavor params:
    - HDR: 1343581, 1343591, 1343601, 1343691, 1465891, 1468201, 1486551, 1489971, 1489981, 1585711, 1684421, 1684511, 1684521, 1684611, 1684621, 2102541, 2102551, 2102561, 2102571, 2964011, 2971961, 2972812, 11853422, 11879633, 11880213, 11880263
    - 10-bit, no HDR settings: 707331, 810522, 810542, 824251, 18745513
  - Flavor params 2227631 and 3276501: codec `copy`, but the extra params set `-c:v libx264`, so the fix is not added. Check in the DB whether they were used in the last months. If yes, add `-color_range tv` to their extra params. If not, ignore them
- **Details:** F1

### O2. VP8/VP9 encoding on ARM takes twice the CPU

x86 is not affected. Our guess: the libvpx in the ff8 ARM build has no NEON. Not confirmed

- **State:** OPEN
- **Found in:** setZ1 and setZ2, rows 104, 180, 198; setZ3, row 356
- **Solution:** Check in `build-ffmpeg.sh` how libvpx is configured for ARM, rebuild and measure again
- **Details:** F5

### O3. First frame

At 30 fps with B-frames, ff6 and prod drop the first frame, ff8 keeps it. Prod has worked this way since 2022-07-10

- **State:** ACCEPTED
- **Found in:** setZ 25 rows, setZ1 27 rows, setZ2 77 rows. It also causes the false VMAF failure of setZ2 row 206.
  setZ3 28 rows, and its 4 quality failures: rows 308, 333, 382 (VMAF) and 379 (1 fps, the start moves by 0.08 s)
- **Solution:** No action. ff8 keeps the first frame, as prod did before 2022-07-10
- **Details:** F2, setZ2

### O4. Last frame

ff8 keeps it for its full duration, ff6 for one frame. In one row the video is 1 s longer

- **State:** ACCEPTED
- **Found in:** setZ1 and setZ2, row 175; setZ2 row 282, 0.18 s, passes
- **Solution:** No action. ff8 keeps the full duration of the source video, ff6 cut it. Intended change in ffmpeg 8.0
- **Details:** F6, setZ2

### O5. ffprobe 8.1.1 has no `pkt_duration_time`

`KFFMpegMediaParser.php` uses it in lines 1012 and 1172

- **State:** SOLVED
- **Risk:** R3
- **Found in:** setZ converts
- **Solution:** Use `duration_time` in `KFFMpegMediaParser.php`. Tested OK in ff6 and ff8. In setZ3 the last frame's duration was read in 9 converts, with the same result in both
- **Details:** —

### O6. `1_hv3fszcl`, 540p and up

ff8 scores 6-7 VMAF points higher than ff6 and prod

- **State:** SOLVED
- **Found in:** setX, s13-s15
- **Why it appeared:** A measurement error, not a quality difference. ff6 and prod drop the first frame (O3), so their video is one frame earlier than ff8's. The harness did not detect early outputs (H1) and compared the wrong frames, which lowered the VMAF of ff6 and prod. 480p and below are Baseline, without B-frames, so they were not affected
- **Solution:** Fixed in the harness by H1. The same ff6 and ff8 outputs compared again on 2026-12-31: equal VMAF in all 3, 90.4-90.7
- **Details:** F2

### O7. Color tags

When the source has invalid ("reserved") color tags, ff6 copies them to the output together with the `tv` range. ff8 writes no color tags. Bitrate and VMAF are the same

- **State:** ACCEPTED
- **Found in:** setZ2, rows 15, 185, 201, 226; setZ3, rows 319, 337, 375, 388, 394
- **Solution:** No action. "Reserved" has no meaning, and in H.264 no range tag means limited range, which is what the video is
- **ToDo:** Play the ff8 outputs in the Kaltura player
- **Details:** F7

### O8. More CPU seconds on x86 when the encoding is light

About 8% more on average for small outputs (360p and 320x176), up to 19%. Graviton is not affected. The output is the same. Not the encoder: both MPEG-4 and x264 show it. Probable cause: threads sharing a core (hyper-threading), which the Graviton pod does not have. Not proven for a busy pod

- **State:** ACCEPTED
- **Found in:** setZ2, row 208; setZ3, row 377 (+16%)
- **Tested:** 2026-12-31, 10 setZ2 samples, direct ffmpeg commands, first 2 minutes, median of 3 runs. CPU of ff8 vs ff6:

| Pod | Load | Average | Range | Over 10% |
|---|---|---|---|---|
| amd | 4 converts at a time | +7.6% | +1% to +17% | 2 of 10 |
| amd | one convert, idle pod | +6.8% | -1% to +19% | 3 of 10 |
| grav4 | 4 converts at a time | +0.8% | -7% to +6% | 0 of 10 |

- **Solution:** No action, nothing to fix in our code or commands. If production runs many such converts on x86, plan for about 8% more CPU for them
- **Details:** F8

### O9. CVE-2026-8461, MagicYUV decoder, CVSS 8.8

A crafted source file can write outside the decoder's memory. The ff8 binaries are not patched, on ARM and x86. The ff6 build script has the patch

- **State:** OPEN
- **Found in:** Check of the binaries, 2026-12-29
- **Solution:** Rebuild with the patch, or move to 8.1.2, which has the fix
- **Details:** `_zbale_/ffmpeg6-cve-fix`

### O10. The `drawtext` filter is missing in the ff8 build

A command that uses it fails: "No such filter". 6 flavor params use it, no jobs in September

- **State:** OPEN
- **Risk:** R23
- **Found in:** October research, S5
- **Solution:** New build with libharfbuzz: `libharfbuzz-dev`, `--enable-libharfbuzz`, and ship `libharfbuzz.so.0`. Decided on October 11, not tested
- **Details:** Risk matrix

### R4. ffprobe 8.1.1 has no `coded_picture_number`

`KFFMpegMediaParser.php` and `KChunkedEncodeUtils.php` asked ffprobe for it, but nothing used the value

- **State:** SOLVED
- **Found in:** June research; October research, S3
- **Solution:** Removed from both files. Tested OK in ff6 and ff8. No parsing errors in the 200 convert logs of setZ3
- **Details:** Risk matrix

### R12. One extra frame in constant frame rate outputs of variable frame rate sources

With `-vsync 1`, ff8 adds one frame, and the picture is one frame late from there on. With `-t`, and for constant frame rate sources, the frame count is the same

- **State:** ACCEPTED
- **Found in:** October research, S2. Tested there
- **Solution:** No action, the impact is minimal. Decided on October 11
- **Details:** Risk matrix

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
