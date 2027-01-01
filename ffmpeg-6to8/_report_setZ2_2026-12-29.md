# setZ2 report — ff6 vs ff8, 2026-12-29

setZ2 = rows 1-300 of `samples_final_full_20261216.csv`, converted and compared end to end on the 3 dev pods. No ship verdict.

- **Verdicts** come only from the original setup: the samples CSV, Kaltura's code and the compare harness.
- **Notes** hold the results of our own inquiries. They do not change a verdict.
- **ff6** = 6.0, **ff8** = 8.1.1.
- **One code version** for all converts and compares. The checksums are in `setZ2/frozen_code.md5` and still match.
- **Codes** O1, O2, ... are the issues in `docs/ff6to8-issues-and-actions.md`.

## Verdicts

| Comparison | `Success` | `Failure` | Not completed |
|---|---|---|---|
| Prod vs ff6 | 300 | 0 | 0 |
| ff6 vs ff8 | 269 | 31 | 0 |
| Prod vs ff8 | 283 | 17 | 0 |

All 600 converts succeeded. 289 rows have video, 11 are audio only.

**Prod vs ff6 has no failure,** and the largest VMAF difference is 0.8 points. The ff6 convert command is equal to prod's in all 300
rows (input, thread and log options not compared). So the differences below come from ff8, not from the setup.

## ff6 vs ff8: 31 failures

Values are ff6 / ff8.

### Video bitrate: 15 rows, all O1 (color range)

In all 15 the source is full range, the ff6 output is limited range and the ff8 output is full range.

| Row | Entry / asset | kb/s | Change |
|---|---|---|---|
| 27 | `1_kc59p274` / `1_kx981dud` | 762.5 / 864.2 | +13.3% |
| 54 | `1_kk6vxh9b` / `1_j18wpy40` | 1249.1 / 1330.6 | +6.5% |
| 60 | `1_3l5qtqc4` / `1_m5wg62vn` | 436.7 / 462.1 | +5.8% |
| 62 | `1_25n6n93u` / `1_7u3zc2q7` | 254.8 / 283.5 | +11.3% |
| 88 | `1_cpz8zyty` / `1_bc3p5fi3` | 1254.7 / 1380.1 | +10.0% |
| 109 | `1_6gf9ncge` / `1_qwmtylkv` | 928.9 / 1013.9 | +9.2% |
| 117 | `1_8evj7ilv` / `1_foiqa0vq` | 816.1 / 898.0 | +10.0% |
| 129 | `1_n9a0ws8a` / `1_jxg4cbn9` | 199.2 / 222.0 | +11.4% |
| 152 | `1_2llg16hq` / `1_309fezg6` | 3165.8 / 3508.6 | +10.8% |
| 154 | `1_whmq8xms` / `1_rs76yuyb` | 328.9 / 351.7 | +7.0% |
| 182 | `1_yjsfuc66` / `1_w3ehq3ex` | 304.5 / 347.3 | +14.0% |
| 193 | `1_904fr6tl` / `1_rb3eldym` | 1189.5 / 1281.2 | +7.7% |
| 258 | `1_gvn12tc7` / `1_j6ucu0c4` | 568.3 / 629.9 | +10.8% |
| 291 | `1_6cpjzkzg` / `1_h9hsm0nl` | 231.0 / 275.8 | +19.4% |
| 298 | `1_otq71x7a` / `1_87lh0jsc` | 49.1 / 51.9 | +5.7% |

### CPU: 14 rows

CPU seconds of the convert. The repeats are 3 more converts with each version, on the same pod, while it was also running compares.

| Row | Entry / asset | CPU s | Repeats, ff6 / ff8 | Note |
|---|---|---|---|---|
| 104 | `1_f4xk9aej` / `1_eituqtin` | 1126 / 2226 | — | O2, VP8 on ARM |
| 180 | `1_ag0edut1` / `1_13iyxl29` | 114 / 215 | — | O2, VP8 on ARM |
| 198 | `1_f87qluri` / `1_y83cy0gg` | 155 / 266 | — | O2, VP8 on ARM. Also color range |
| 208 | `1_wpa5ok6h` / `1_8mr969yx` | 46 / 51 | 49/53, 50/52, 49/54 | **O8.** ff8 is higher in all 4 converts, about 8% on average. Threads sharing a core on x86, not the MPEG-4 encoder |
| 11 | `1_l3r6yq07` / `1_dwb5csdx` | 64.8 / 81.4 | 78.3/78.2, 79.0/80.8, 80.6/80.7 | Did not repeat |
| 35 | `1_8skyevdb` / `1_8ppbhqqa` | 53.4 / 66.0 | 55.7/62.5, 65.1/67.0, 63.8/63.4 | Did not repeat consistently: 12% in one repeat, 3% and -1% in the others |
| 66 | `1_4lipgobk` / `1_mli79cej` | 274.6 / 303.6 | 242.0/297.2, 297.4/287.9, 294.8/293.0 | Did not repeat consistently: 23% in one repeat, lower in the others |
| 128 | `1_28yo3yel` / `1_z7890o6i` | 51.2 / 57.7 | 54.3/44.7, 57.3/53.5, 57.1/54.9 | Did not repeat |
| 134 | `1_97te7pbf` / `1_yi049mqj` | 48.6 / 53.5 | 52.3/50.3, 51.7/51.7, 53.0/53.3 | Did not repeat |
| 192 | `1_vgw9a3bf` / `1_a9blr4dg` | 177.4 / 209.9 | 215.0/215.2, 212.0/214.2, 217.9/210.7 | Did not repeat |
| 210 | `1_szkztc66` / `1_yyd7iazo` | 129.6 / 142.8 | 139.9/138.4, 143.3/143.0, 143.8/138.0 | Did not repeat |
| 226 | `1_e1qzzvb1` / `1_mu6td021` | 169.4 / 191.8 | 178.9/184.8, 192.9/149.1, 155.6/175.0 | Did not repeat consistently: 12% in one repeat, 3% and -23% in the others |
| 238 | `1_py2rt9rd` / `1_mcl18nos` | 1518 / 1785 | 1826/1780, 1823/1775, 1817/1801 | Did not repeat |
| 289 | `1_kbmmvd90` / `1_g4g3vp6k` | 347.6 / 384.0 | 379.4/381.9, 378.4/357.0, 356.8/382.3 | Did not repeat consistently: 7% in one repeat, 1% and -6% in the others |

The CPU of one and the same convert changes by up to about 30% between runs, more than the 10% limit. Over all rows that took
30 s or more, ff8 needs as much CPU as ff6: median ratio ff8 / ff6 0.995 on grav4, 0.994 on grav3, 0.980 on amd.

### Duration: 1 row

| Row | Entry / asset | Video duration | Note |
|---|---|---|---|
| 175 | `1_bqchiwdw` / `1_0nti2wjd` | 5.83 / 6.77 s | O4. The last frame of the source lasts 1 s. ff8 keeps it on screen, ff6 does not |

### VMAF: 1 row

| Row | Entry / asset | VMAF | Note |
|---|---|---|---|
| 206 | `1_nr2mjo6g` / `1_9269b90a` | 79.2 / 85.7 | **False failure, caused by O3.** ff6 drops the first 3 frames, ff8 the first 2. At 3 of the measured points ff6 is 4 frames early, and the compare looks for a shift of up to 3. At these points the frames of ff6 and ff8 are identical, and with the right shift the scores are equal: 89.0 / 89.5, 92.1 / 92.1, 92.8 / 92.8 |

## Prod vs ff8: 17 failures

The same rows and reasons as in ff6 vs ff8, without the 14 CPU rows, because CPU is not judged against prod:

- **The 15 bitrate rows:** O1.
- **Row 175:** O4.
- **Row 206:** false failure from O3, 79.2 / 85.7.

## Regressions: ff8 worse than ff6

1. **Color range (O1), open.** 34 of 289 videos change from limited to full range, 15 of them above the 5% bitrate limit. Among the rows
   that pass, 7 lose 1.4 to 3.3 VMAF points: 130 `1_iz1gtpd5` / `1_x24zvp40` (90.7 / 87.4), 207 `1_2hn7nl6i` / `1_mshovstm`,
   21 `1_pjicki8b` / `1_737o762y`, 202 `1_dqtt3rfu` / `1_kw3bjau2`, 279 `1_9zqll392` / `1_y4jgk272`, 55 `1_d8jaub33` / `1_y1wan8gx`
   and 236 `1_g2i54v7z` / `1_6lxjrir8`. These are all the rows of the set that lose more than 1 point.
2. **VP8 encoding on ARM (O2), open.** 1.7 to 2 times the CPU in all 3 VP8 rows on ARM. The VP8 row on x86, 233 `1_2ywmwkrv` /
   `1_d5hqetsb`, takes 141 / 150 s.
3. **More CPU seconds on x86 when the encoding is light (O8), cause found.** Row 208, about 8% more. Not the MPEG-4 encoder: x264 shows
   the same. ff8 does no extra work: limited to one CPU, both versions take 9.4 s. The extra comes from threads sharing a core
   (hyper-threading). Details in Finding 8 of `_findings_2026-12-23.md`.

## Behaviour changes that might lead to possible regression

1. **First frame (O3).** ff6 drops it in 77 of 289 videos. ff8 keeps it in 75 of them. In the other 2, rows 159 and 206, High profile without
   B-frames, ff6 drops 3 frames and ff8 drops 2.
2. **Last frame (O4).** Row 175. Also row 282 `1_z9g5dwhc` / `1_w9uj0y87`: 5 frames (0.18 s) longer, below the limit.
3. **Color tags (O7), new.** 4 rows: 15 `1_fybulwo6` / `1_vjmvudfh`, 185 `1_2allesy2` / `1_32aguqqs`, 201 `1_2ji9hho4` / `1_64v7w311`,
   226 `1_e1qzzvb1` / `1_mu6td021`. The sources carry invalid ("reserved") color tags. ff6 copies them to the output together
   with the `tv` range, ff8 writes no color tags. Bitrate is equal and VMAF differs by less than 0.5.

## Advantages: ff8 better than ff6

**HEVC sources take less CPU** in 14 of the 16 rows that have one, on ARM and on x86. Largest: row 127 `1_e16xk6in` / `1_bqp4yj02`
340 / 181 s. Others: 54 `1_kk6vxh9b` / `1_j18wpy40` 33 / 23 s, 249 `1_p8k6of2f` / `1_5kpvmsca` 71 / 57 s. One convert per version.

## Harness

No new harness issue. By the user's decision, the harness is ready for use.

## Recommendations

From our own tests, not part of the verdicts:

1. **O1:** add `-color_range tv`. Tested on the 21 affected rows among rows 1-200, not on the 13 new ones among rows 201-300.
2. **O2:** check how libvpx is configured in the ff8 ARM build, rebuild and measure again.
3. **O3, O4:** decide whether ff8's behaviour is acceptable.
4. **CPU:** one convert is not enough to judge a 10% difference. Repeat the failed rows before drawing a conclusion.

## Not explained

- **Rows where ff8 scores 1 to 3 VMAF points higher.** They pass. In rows 4 `1_p4umvtkh` / `1_wwovc19z`, 28 `1_s3trd94o` / `1_68ao3wt4`,
  132 `1_42hdl6gc` / `1_hpvd2mj3`, 168 `1_izr9naqz` / `1_d54nrpae` and 295 `1_fwhat5c2` / `1_ce26kkvk` ff6 drops the first frame. In rows
  19 `1_lmpifr1r` / `1_kp9346dd`, 171 `1_nylkblnl` / `1_uxun7oco` and 196 `1_iglb3r84` / `1_mx58o43c` the two outputs start 3 to 14 ms apart.
  Whether that is the reason was not tested.
- **Row 198,** VP8 with the color range change: VMAF 95.9 / 100. Not checked.
- **Rows 19, 111 and 227:** ff8 writes 1 or 2 frames more.

## Where things are

- **Results:** `TestBench.11/ff8tests/convert/setZ2`: `compare_*.rep` and `.log`, the renditions and convert logs, and `run/` with the lists
  and output of every row.
- **Slowest row:** 148 `1_touvv5ic` / `1_l3ma8dci`, 3.4 to 5.3 hours per compare.
