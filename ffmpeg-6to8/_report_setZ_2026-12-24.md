# setZ report — ff6 vs ff8, 2026-12-24

setZ is a **calibration run**: rows 1-100 of `samples_final_full_20261216.csv`. It gives no ship verdict.

- **Versions:** ff6 = 6.0, ff8 = 8.1.1, both on Graviton 4, converts in chunked mode where prod uses it.
- **Compare:** VMAF on, 15 samples per file, `samples_processing.py compare`.
- **Verdict:** the harness's result, plus CPU for ff6 vs ff8 (ff8 over 10% more, both above 30 s).

## Result

| Comparison | Rows | `Success` | `Failure` | Unexplained |
|---|---|---|---|---|
| Prod vs ff6 | 100 | 97 | 3 | 0 |
| ff6 vs ff8 | 100 | 93 | 7 | 0 |
| Prod vs ff8 | 100 | 92 | 8 | 0 |

- **Our ff6 reproduces prod.** The 3 failures come from comparing with the wrong file, not from ffmpeg.
- **ff8 has one real regression in setZ: color range.** 5 of the 7 failures. `-color_range tv` corrects it.
- **The other 2 failures are CPU noise.** They did not repeat.

## Totals, ff8 against ff6

| | All rows | Without the 9 color range rows |
|---|---|---|
| CPU, convert | -1.8% | not computed |
| Video bitrate | +0.7% | +0.05% |
| VMAF, median difference | 0.0 | not computed |

CPU covers 100 rows; bitrate and VMAF the 95 with video. 5 rows are audio only.

## Regressions of ff8

### 1. Color range — real, 9 rows

Sources in full range stay full range in ff8, while ff6 converts them to limited. Details:
`_findings_2026-12-23.md`, Finding 1.

| Row | Entry / asset | Bitrate | Verdict | VMAF ff6 / ff8 |
|---|---|---|---|---|
| 27 | `1_kc59p274` / `1_kx981dud` | +13.3% | `Failure` | 96.0 / 96.0 |
| 62 | `1_25n6n93u` / `1_7u3zc2q7` | +11.3% | `Failure` | 86.6 / 87.1 |
| 88 | `1_cpz8zyty` / `1_bc3p5fi3` | +10.0% | `Failure` | 93.5 / 93.9 |
| 54 | `1_kk6vxh9b` / `1_j18wpy40` | +6.8% | `Failure` | 99.2 / 99.0 (measured separately, Finding 4) |
| 60 | `1_3l5qtqc4` / `1_m5wg62vn` | +5.8% | `Failure` | 90.7 / 90.6 |
| 21 | `1_pjicki8b` / `1_737o762y` | +2.9% | `Success` | 91.0 / 88.9 |
| 55 | `1_d8jaub33` / `1_y1wan8gx` | +2.5% | `Success` | 90.7 / 89.3 |
| 98 | `1_va8os3na` / `1_vuc40ccn` | +1.1% | `Success` | 79.3 / 78.3 |
| 38 | `1_j658q69t` / `1_xw1wv17h` | +0.6% | `Success` | no difference over 1 point |

With `-color_range tv`, all 9 are limited range again and within 1.8% of ff6's bitrate.

ff6 against ff8 with `-color_range tv`, same compare:

| Row | Entry | Verdict | VMAF ff6 / ff8 + tv |
|---|---|---|---|
| 62 | `1_25n6n93u` | `Success` | 89.1 / 89.1 |
| 88 | `1_cpz8zyty` | `Success` | 93.5 / 93.5 |
| 54 | `1_kk6vxh9b` | `Success` | 99.2 / 99.2 (measured separately) |
| 55 | `1_d8jaub33` | `Success` | 90.7 / 90.7 |
| 98 | `1_va8os3na` | `Success` | 79.3 / 78.2 |
| 38 | `1_j658q69t` | `Success` | 81.2 / 81.2 |
| 27, 60, 21 | `1_kc59p274`, `1_3l5qtqc4`, `1_pjicki8b` | still running | |

`1_va8os3na` stays 1 point lower in ff8 also with the correction, so that difference is not color range.
Unexplained; it is below the 3-point limit.

### 2. CPU — did not repeat, 2 rows

| Row | Entry / asset | setZ, ff6 / ff8 | 3 repeats, ff6 | 3 repeats, ff8 |
|---|---|---|---|---|
| 1 | `1_hvw69cof` / `1_cx5ynjf2` | 48.3 / 53.3 s | 52.6, 50.3, 50.6 | 52.3, 51.9, 47.0 |
| 40 | `1_8qwgqqoi` / `1_lrm6ib2d` | 54.5 / 60.6 s | 60.0, 59.9, 59.8 | 53.9, 56.3, 61.0 |

The same convert varies by more than 10% between runs, so a CPU failure on a single run proves nothing.

## Advantages of ff8

1. **It keeps the first frame.** ff6 and prod drop it in 25 of 95 videos, ff8 in none (Finding 2).
   This was also the cause of all 10 VMAF failures of the first compare. They were rerun with the corrected
   shift detection and pass the VMAF check.
2. **CPU is slightly lower,** -1.8% in total. Two rows used over 10% less (`1_4fp8zh0y` / `1_qti4818u`,
   `1_j1qtc6fv` / `1_muvfqbtq`); these were not repeated, so they may be noise too.

There is no row where ff8 has a better picture that is not explained by the frame shift, except two small
differences I could not explain:

- `1_s3trd94o` / `1_68ao3wt4`: 77.4 / 79.1
- `1_lmpifr1r` / `1_kp9346dd`: 92.0 / 93.6. The pictures are identical at the 3 points checked; ff6's file has 2
  frames fewer and starts 3 ms later.

## Prod vs ff6: the 3 failures

| Row | Entry / asset | Cause | Proof |
|---|---|---|---|
| 2 | `1_hnxixs9u` / `1_0wknkl7j` | The user trimmed the entry after the convert. The asset now points to the trimmed file. | Prod's original output, still on S3, against ff6: `OK`, VMAF 96.8 / 96.8 |
| 39 | `1_yk8af5ur` / `1_0jz0puh8` | Same, trimmed. | Prod's original against ff6: VMAF 96.9 / 96.7. Frame size differs (1832x982 / 1824x976), because our regenerated command took it from the trimmed version. |
| 17 | `1_rmknw975` / `1_6nt1wcqy` | Prod encoded the original upload, we used the promoted copy (`route=asset`). The command is the same. | Converted from the original upload, ff6 gives 324.9 kb/s, like prod |

These 3 also fail in prod vs ff8, for the same reason. The other 5 failures there are the color range rows.

## The regenerated command

`-kdl 2` gives the same command as prod's stored one in 73 of 100 rows. In 27 it differs, nearly always only in
`-b:v`. Row 39 also differs in frame size, rows 32 and 53 in `-crf 30`. Apart from row 39, none of the 27 fails
prod vs ff6 because of it.

## Old and new compare scripts

Same verdict in 296 of 297 rows. The exception, `1_s3trd94o` / `1_68ao3wt4`, ran after the shift correction in the
old one. On ARM the VMAF scores are identical; on x86 they differ by up to 0.23. `1_kc59p274`, run separately, gives
the same results with both. The new script can replace the old one.

## Open

- Apply `-color_range tv`. H.265 and AV1 need it separately (Finding 1).
- Decide what to do about the merge offset (Finding 2).
- Trimmed entries in the sample set: rows like 2 and 39 compare different content.
- Harness: the double rotation (Finding 4), and slow fragmented sources (Finding 3).
- 89 of the 99 ff6 vs ff8 rows were compared with the old shift detection. They pass; where ff6 is one frame
  early, its VMAF is too low.

## Where things are

- Results: `TestBench.11/ff8tests/convert/setZ/compare_*.rep` and `.log`; per comparison
  `{ff6_vs_ff8,ff6,ff8}_samples_compare.rep`.
- The 10 replaced results from before the shift correction: `setZ/compare_pre_shift_fix/`.
- Old script's results: `/tmp/setZ_compare_old` on amd (rows 1-50) and grav3 (rows 51-100).
- Tests for this report: grav4 `/tmp/setZ_inquiry`, `/tmp/setZ_colorrange`, `/tmp/setZ_compare_kc59p274`.
  `/tmp` is lost if a pod restarts.
