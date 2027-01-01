# setZ3 report — ff6 vs ff8 with the fixes, 2027-01-01

setZ3 = rows 301-400 of `samples_final_full_20261216.csv`, converted and compared end to end on the 3 dev pods. Purpose: verify the fixes
of O1, O5 and R4. No ship verdict.

- **Verdicts** come only from the original setup: the samples CSV, Kaltura's code with the fixes, and the compare harness.
- **Notes** hold the results of our own inquiries. They do not change a verdict.
- **ff6** = 6.0, **ff8** = 8.1.1.
- **One code version** for all converts and compares. The checksums are in `setZ3/frozen_code.md5`, and still match.
- **Codes** O1, O2, ... are the issues in `docs/ff6to8-issues-and-actions.md`, R4 is a risk in `docs/ffmpeg_6.0_to_8.1_risk_matrix.md`.

## The fixes

| Fix | Result in this set |
|---|---|
| O1, color range | **Works.** 15 videos have a full-range source, on all 3 pods. In all 15 the ff8 output has the pixel format and range of the ff6 output, none is full range. No bitrate failure; setZ2 had 15 without the fix. `-color_range tv` is in the H.264 and VP8 commands of both versions |
| O5, `pkt_duration_time` | **Works** where it ran: the last frame's duration was read in 9 converts, with the same result in ff6 and ff8 (0.001 s apart in 2 of them). The other fixed place, `detectEmptyFrames`, did not run |
| R4, `coded_picture_number` | No parsing error in the 200 convert logs |

Prod vs ff6 has no failure, so the fixes do not change the ff6 output in a way that the harness sees.

## Verdicts

| Comparison | `Success` | `Failure` | Not completed |
|---|---|---|---|
| Prod vs ff6 | 100 | 0 | 0 |
| ff6 vs ff8 | 92 | 8 | 0 |
| Prod vs ff8 | 96 | 4 | 0 |

All 200 converts succeeded. 97 rows have video (95 H.264, 1 VP8, 1 MPEG-4), 3 are audio only (mp3). The largest VMAF difference in prod vs ff6 is
0.54 points.

## ff6 vs ff8: 8 failures

Values are ff6 / ff8.

### Quality and duration: 4 rows, all O3 (first frame)

| Row | Entry / asset | Failed on | Values | Note |
|---|---|---|---|---|
| 308 | `1_15b50llq` / `1_gs1xcmc6` | VMAF | 58.1 / 64.6 | ff6 drops the first frame, ff8 keeps it. The pictures match when one output is moved by one frame |
| 333 | `1_gqfyc2tf` / `1_palognjg` | VMAF | 54.6 / 61.1 | The same |
| 382 | `1_q7tw8whr` / `1_ozf3r1uj` | VMAF | 69.5 / 80.6 | The same |
| 379 | `1_el8fdiyq` / `1_ed0fscn6` | Container duration | 202.92 / 203.00 s | 1 fps. Same cause, other effect: no frame is dropped, but the video starts at 0.919 / 1.000 s. It follows the version that does the merge, with its fixed `-itsoffset -1.48`. Repeated with the merge step alone |

### CPU: 4 rows

CPU seconds of the convert. The repeats are 5 more converts with each version, one at a time, on the same pod while it was idle.

| Row | Entry / asset | CPU s | Repeats, median | Note |
|---|---|---|---|---|
| 356 | `1_jctuy7wt` / `1_a02a3ffg` | 3465 / 5744 | — | O2, VP8 on ARM |
| 334 | `1_6l989eoa` / `1_7r8er1mz` | 65.5 / 76.6 | 79.2 / 75.8 | Did not repeat |
| 339 | `1_z8aofooq` / `1_m7vidk0v` | 62.1 / 72.6 | 69.7 / 68.6 | Did not repeat |
| 377 | `1_us0z2yso` / `1_mmcan8r8` | 97 / 112 | 92 / 107 | **O8,** repeats every time, +16%. MPEG-4 3gp at 320x176 on x86, the same kind of convert as setZ2 row 208 |

Over all rows that took 30 s or more, ff8 needs a little less CPU than ff6: median ratio ff8 / ff6 0.980 on grav4, 0.991 on grav3, 0.979 on amd.

## Prod vs ff8: 4 failures

Rows 308, 333, 379 and 382, with the same values and the same reason, O3. CPU is not judged against prod.

## Regressions: ff8 worse than ff6

1. **VP8 encoding on ARM (O2), open.** Row 356, 1.7 times the CPU.
2. **More CPU seconds on x86 when the encoding is light (O8), accepted.** Row 377, +16%.

## Behaviour changes that might lead to possible regression

1. **First frame (O3), accepted.** ff6 drops it in 28 of 97 videos, ff8 keeps it.
2. **Color tags (O7), accepted.** 5 rows with invalid ("reserved") color tags in the source: 319 `1_gm6a6n3u` / `1_yx6nq8u1`, 337 `1_lt7vkh6r` /
   `1_1z0pwsln`, 375 `1_6lwstng7` / `1_c7vowwif`, 388 `1_ydps3yhl` / `1_1rcjogj5`, 394 `1_x9jl1pas` / `1_6tbr6yc7`. ff6 copies the tags, ff8 writes none.

## Advantages: ff8 better than ff6

**HEVC sources take less CPU** in all 6 rows that have one, on ARM and on x86. One convert per version.

| Row | Entry / asset | CPU s |
|---|---|---|
| 304 | `1_dv7omx8f` / `1_pifcb2tr` | 11825 / 7867 |
| 310 | `1_vh4w3ba3` / `1_ty9xbxk2` | 33 / 26 |
| 332 | `1_hnu6vsgs` / `1_r6z6xzdb` | 16 / 11 |
| 336 | `1_k3u6pddd` / `1_5kdx4b2g` | 122 / 118 |
| 368 | `1_t7jeqy4q` / `1_pxlrvu18` | 20 / 15 |
| 373 | `1_a4msf0t8` / `1_ulumaku5` | 25 / 18 |

## Rows that pass with a lower VMAF in ff8

Rows 332 `1_hnu6vsgs` / `1_r6z6xzdb` (81.5 / 80.1), 360 `1_0ssdcoz2` / `1_92osf426` (83.6 / 81.9) and 361 `1_vkmbqnku` / `1_2z9oifgw` (79.9 / 79.0). Not a
quality loss: the outputs are shifted against each other, by one frame in 332 and 360 and by 13 ms in 361. With the shift corrected, the
pictures of 360 and 361 are practically identical at the 3 points checked.

## Not explained

- **Rows with more frames in ff8,** both pass: 326 `1_ryn79p8h` / `1_8qq3xcvn` 7 more (0.25 s), 342 `1_j9a5hhf8` / `1_qgidf6xn` 2 more. They look like
  O4 (last frame): ff6 stops right after the last source frame, ff8 holds it longer. Not proven.
- **Rows with 1 frame less in ff8,** both pass: 304 `1_dv7omx8f` / `1_pifcb2tr` and 346 `1_g16qehn4` / `1_13a2bq6o`.
- **Row 353** `1_4fjy2czq` / `1_vk71kl8w`, H.264 source: CPU 54 / 43 s. One convert per version.

## Not covered by this set

H.265 and AV1 outputs, 10-bit and HDR.

## Where things are

- **Results:** `TestBench.11/ff8tests/convert/setZ3`: `compare_*.rep` and `.log`, the renditions and convert logs, and `run/` with the lists,
  the output of every row and the CPU repeats (`cpu_*.out`).
- **Slowest rows:** 356 (4 hours of VP8, 76 / 115 minutes per convert with ff6 / ff8) and 309 `1_r6o7faql` / `1_t74z0i5z`, 43 to 63 minutes per compare.
