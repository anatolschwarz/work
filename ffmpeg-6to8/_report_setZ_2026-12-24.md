# setZ report — ff6 vs ff8, 2026-12-24

setZ is a **calibration run**: rows 1-100 of `samples_final_full_20261216.csv`. It gives no ship verdict.

- **Verdicts** come only from the original setup: the samples CSV, Kaltura's code and the compare harness.
- **Notes** hold the results of our own inquiries. They do not change a verdict.
- **ff6** = 6.0, **ff8** = 8.1.1.

A row is `Failure` when the harness says so, when a VMAF score is graded `ERR`, or, in ff6 vs ff8 only, when ff8
used over 10% more CPU than ff6 with both above 30 s.

## Verdicts

| Comparison | `Success` | `Failure` | Not completed |
|---|---|---|---|
| Prod vs ff6 | 95 | 4 | 1 |
| ff6 vs ff8 | 84 | 15 | 1 |
| Prod vs ff8 | 92 | 7 | 1 |

**The harness's shift detection was corrected between the comparisons.** ff6 vs ff8 ran before the correction, the
two prod comparisons after it. That is why the frame shift causes VMAF failures only in ff6 vs ff8.

**Not completed:** row 27, `1_kc59p274` / `1_kx981dud`, in all three. It was stopped after hours, because its source
is a fragmented MP4 that is very slow to read from S3 (Finding 3).
Note: with a local copy of the source it completes. Prod vs ff6 passes; the other two fail on bitrate (+13%),
color range.

**Added 2026-12-28:** 25 of the 100 rows were converted with a command that differs from prod's, mostly in `-b:v`, because the
harness took the media info of the wrong file (H12 in `docs/ff6to8-issues-and-actions.md`). The harness is fixed, the rows were not
converted again. The verdicts here are those of the original run.

## ff6 vs ff8: 15 failures

Values are ff6 / ff8.

| Row | Entry / asset | Reason | Values | Note |
|---|---|---|---|---|
| 26 | `1_ee3wzy2o` / `1_rzceff05` | VMAF | 79.8 / 87.0 | Frame shift. Solved: 87.0 / 87.0 |
| 28 | `1_s3trd94o` / `1_68ao3wt4` | VMAF | 59.7 / 75.8 | Frame shift. Solved: 77.4 / 79.1 |
| 48 | `1_hlkjlvmk` / `1_8zyqmr7s` | VMAF | 75.2 / 83.6 | Frame shift. Solved: 84.2 / 84.8 |
| 61 | `1_j1qtc6fv` / `1_muvfqbtq` | VMAF | 76.9 / 90.3 | Frame shift. Solved: 90.3 / 90.3 |
| 64 | `1_tmjoqyav` / `1_izew9d70` | VMAF, `ERR` | 51.3 / 88.3 | Frame shift. Solved: 88.3 / 88.3 |
| 66 | `1_4lipgobk` / `1_mli79cej` | VMAF | 49.5 / 58.2 | Frame shift. Solved: 59.9 / 60.0 |
| 69 | `1_e4hxwdso` / `1_67dvwqqx` | VMAF | 58.5 / 89.1 | Frame shift. Solved: 89.2 / 89.1 |
| 83 | `1_stivv1cc` / `1_sxywqa8s` | VMAF | 86.8 / 97.0 | Frame shift. Solved: 97.0 / 97.0 |
| 98 | `1_va8os3na` / `1_vuc40ccn` | VMAF | 62.7 / 75.4 | Frame shift. Solved: 79.3 / 78.3 |
| 88 | `1_cpz8zyty` / `1_bc3p5fi3` | VMAF, bitrate | 65.0 / 91.8; 1255 / 1380 kb/s | VMAF: frame shift, solved: 93.5 / 93.9. Bitrate: color range, open |
| 60 | `1_3l5qtqc4` / `1_m5wg62vn` | bitrate | 437 / 462 kb/s | Color range, open |
| 62 | `1_25n6n93u` / `1_7u3zc2q7` | bitrate | 255 / 284 kb/s | Color range, open |
| 54 | `1_kk6vxh9b` / `1_j18wpy40` | bitrate, VMAF `ERR` | 1249 / 1334 kb/s; 2.0 / 2.0 | Bitrate: color range, open. VMAF: rotation bug in the harness (Finding 4); without it 99.2 / 99.0 |
| 1 | `1_hvw69cof` / `1_cx5ynjf2` | CPU | 48.3 / 53.3 s | Did not repeat in 3 more converts: ff6 50-53 s, ff8 47-52 s |
| 40 | `1_8qwgqqoi` / `1_lrm6ib2d` | CPU | 54.5 / 60.6 s | Did not repeat in 3 more converts: ff6 60 s, ff8 54-61 s |

- **"Solved":** the row passes the VMAF check when rerun with the corrected shift detection, which is now live in
  `test_kdl_compare.php`. The scores in the note are from that rerun.
- **Frame shift:** ff6 drops the first frame of these videos, so its output is one frame early (Finding 2).

## Prod vs ff6: 4 failures

Values are prod / ff6.

| Row | Entry / asset | Reason | Values | Note |
|---|---|---|---|---|
| 2 | `1_hnxixs9u` / `1_0wknkl7j` | duration, size, VMAF | 28 / 63 min; 4.2 / 96.8 | The user trimmed the entry after the convert, so prod's file is the short version. Prod's original full version against ff6 passes: 96.8 / 96.8 |
| 39 | `1_yk8af5ur` / `1_0jz0puh8` | duration, bitrate, VMAF | 49 / 64 min; 0.6 / 96.7 | Trimmed too. Prod's original full version against ff6 matches in VMAF, 96.9 / 96.7, but still fails on frame size, 1832x982 / 1824x976: `-kdl 2` took the size of the trimmed version |
| 17 | `1_rmknw975` / `1_6nt1wcqy` | bitrate | 325 / 305 kb/s | Prod encoded the original upload, the CSV points to the promoted copy (`route=asset`). Converted from the original upload, ff6 also gives 325 kb/s |
| 54 | `1_kk6vxh9b` / `1_j18wpy40` | VMAF `ERR` | 2.0 / 2.0 | Rotation bug in the harness (Finding 4). The harness itself says `Success`, because both scores are equally bad |

None of the four points to a difference between prod's ff6 and ours.

## Prod vs ff8: 7 failures

- **Rows 2, 39, 17:** the same as in prod vs ff6.
- **Rows 54, 60, 62, 88:** bitrate, the same as in ff6 vs ff8: color range, open. Row 54 also has the VMAF `ERR`.

## Changes in ff8

1. **Color range: regression, open** (Finding 1). Full-range sources stay full range in ff8; ff6 and prod convert
   them to limited. 9 rows, bitrate +0.6% to +13%. Besides the rows above, rows 21, 38, 55 and 98 have it too, below
   the 5% bitrate limit.
2. **First frame: behaviour change that might lead to possible regression** (Finding 2). ff6 and prod drop the first
   frame in 25 of the 95 videos, ff8 in none. Prod has worked this way since 10 July 2022. The ff8 behaviour has not
   been in production.

## Recommendations

From our own tests, not part of the verdicts:

1. **Add `-color_range tv`** next to `-pix_fmt yuv420p`. Tested with ff8 on the 9 affected rows: all are limited range
   again, within 1.8% of ff6's bitrate, and the harness passes them against ff6. Row 27 used a local copy of the
   source; row 54 still has the VMAF `ERR`. H.265 and AV1 need the option separately (Finding 1).
2. **Fix the rotation bug** in the harness (Finding 4). Done 2026-12-24.
3. **Read fragmented sources from a local copy** in the compare (Finding 3). Done 2026-12-28.
4. **Trimmed entries:** detect them when samples are selected. Rows like 2 and 39 compare different content.
   Done 2026-12-28: their source is corrected in the CSV.
5. **CPU:** repeat the convert before calling a single CPU failure a regression. In both cases above the same convert
   varied by about 10% or more.

## Not explained

`1_s3trd94o`, `1_va8os3na` and `1_lmpifr1r` still differ by 1-2 VMAF points between ff6 and ff8: the first two also with
the corrected shift detection, the third has no frame shift. All are below the 3-point limit.

## Limits

- The converts were started from the grav4 pod. The chunks were encoded on other machines, which were not checked.
- The cause of the dropped first frame was tested step by step on one of the 25 rows, `1_cpz8zyty`. For the others the
  start time is calculated from the merge command and the frame rate.

## Compare scripts

The original `run_test_ffmpeg8.sh` and the new `samples_processing.py compare` give the same results.

## Where things are

- **Formal results:** `TestBench.11/ff8tests/convert/setZ/compare_*.rep` and `.log`; per comparison
  `{ff6_vs_ff8,ff6,ff8}_samples_compare.rep`. `NONE` there means not completed.
- **Our reruns:** `setZ/compare_rerun_shift_fix/` (the 10 VMAF failures) and `setZ/compare_local_source/` (row 27).
- **Other tests:** grav4 `/tmp/setZ_inquiry` and `/tmp/setZ_colorrange`. Lost if the pod restarts.
