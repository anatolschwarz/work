# FFmpeg 6.0 → 8.1.1 Risk Matrix

> Based on: Kaltura production commands (3.15M, Jan-May 2026), codebase inventory, FFmpeg source comparison  
> Generated: 2026-06-07
>
> **Codes:** R1, R2, ... = **R**isk. A code belongs to its row for good, also if the row moves to another level. A new row gets the next number.
> **Source:** Jun = the June 2026 research, the base of this file. Oct S1 to Oct S16 = the item's code in the October 2026 research
> (`ff6to8_session6_bundle.zip`, `suspects.csv`).
> "Sep jobs" = jobs in September 2026.

---

## P0 — Fatal on Hot Path

| Code | Item | Frequency | Change | Detail | Source |
|---|------|---:|---|---|---|
| R1 | `-map_channel` | In code (multi-lang path) | **Removed in 7.0** | Changelog: "removed deprecated ffmpeg CLI options -psnr and -map_channel". Commands using it will error. Replacement: `pan` filter or `channelmap` filter. | Jun, Oct S6 |
| R2 | ffprobe `pkt_duration` (frame) | Used in code | **Removed** | Not printed in 8.1 frame output. Replaced by `duration` (frame-level). | Jun |
| R3 | ffprobe `pkt_duration_time` (frame) | Used in code | **Removed** | Not printed in 8.1 frame output. Replaced by `duration_time` (frame-level). | Jun, Oct S3 |
| R4 | ffprobe `coded_picture_number` | Used in code | **Removed** | Not printed in 8.1 frame output. No direct replacement. | Jun, Oct S3 |
| R5 | `-fflags +shortest` | Image-to-video clips, frequency unknown | **Removed** | The command fails, exit 234, no output. In `kClipManager.php:2761`. Fix, tested on both versions: drop the flag, the `-shortest` on the same line stays. Decision Oct 11: fix. | Oct S4 |

## P1 — Silent Regression

| Code | Item | Frequency | Change | Detail | Source |
|---|------|---:|---|---|---|
| R6 | Full parallel pipeline | 100% | **New in 7.0** | "demuxing, decoding, filtering, encoding, and muxing in the ffmpeg CLI now all run in parallel". Broader than 6.0's muxer-only threading. May surface timing/ordering issues in chunk processing. | Jun |
| R7 | ffprobe `-print_format` | Used in code | **Deprecated** | Renamed to `-output_format` in 6.1. `-print_format` still works as alias in 8.1 but marked deprecated. | Jun |
| R8 | ffprobe `side_data_list` | Used in code | **Extended further** | 8.1 adds typed side data with `get_type` functions, `HAS_VARIABLE_FIELDS` flag. More nested than 6.0. Parsers expecting fixed structure may trip on new content types. | Jun |
| R9 | `force_key_frames source_no_drop` | In code (rare) | **Deprecated in 8.x** | Prints warning, still works. Use `source` instead. | Jun |
| R10 | `-vsync drop` / `-fps_mode drop` | In code | **Deprecated in 8.1** | Prints: "-vsync/fps_mode drop is deprecated". | Jun |
| R11 | YUV colorspace negotiation | Implicit | **Changed in 7.1** | "YUV colorspace negotiation for codecs and filters, obsoleting the YUVJ pixel format". May affect how `yuv420p` is interpreted with certain sources. Verify no unexpected full-range/limited-range conversion. | Jun, Oct S1 |
| R12 | Constant frame rate output of variable frame rate sources | `-vsync 1`: 3.9M Sep jobs. Share of such sources unknown | **Changed** | One extra frame, the picture is one frame late from there on. Tested. Same frame count with `-t` and for constant frame rate sources. Decision Oct 11: no fix, the impact is minimal. | Oct S2 |
| R13 | Cropping from the container (`clap`) | Unknown | **New in 7.1**, on by default | ff8 crops the picture as the source file's metadata says, ff6 ignores it. Known from docs and code, **not tested**. If needed: `-apply_cropping codec`. | Oct S9 |
| R14 | Closed captions in H.265 (`a53cc`) | `-tag:v hvc1`: 154K Sep jobs. Share of sources with captions unknown | **Default changed** to off | libx265 no longer writes the source's closed captions. The default is verified, the effect is **not tested**. If needed: `-a53cc 1`. | Oct S15 |
| R15 | Codec library versions (x264, x265, libvpx, libaom, fdk-aac) | 100% | **Newer versions** | The encoded output differs even with the same options. Covered by the ff6 vs ff8 comparisons on samples. | Oct S14 |

## P2 — Warning (functional but noisy)

| Code | Item | Frequency | Change | Detail | Source |
|---|------|---:|---|---|---|
| R16 | `-vsync` (flag name) | 98.3% | **Still deprecated** | Same warning as 6.0: "Use -fps_mode". Not removed yet. | Jun |
| R17 | `-vsync` (numeric) | 0% in stats | **Still deprecated** | Same as 6.0. | Jun |
| R18 | `-rc_eq` | 98.3% | **Still exists for mpegvideo/snow only** | Same status as 6.0 — no-op for libx264. Needs empirical test. | Jun |

## P3 — Low Frequency / Low Impact

| Code | Item | Frequency | Change | Detail | Source |
|---|------|---:|---|---|---|
| R19 | ffprobe `pkt_pos` source | Used in code | **Moved** | Now accessed via `fd->pkt_pos` (frame decode info) instead of `frame->pkt_pos`. Same output field name — no parsing change needed. | Jun |
| R20 | ffprobe `pkt_size` source | Used in code | **Moved** | Same as pkt_pos — accessed via `fd->pkt_size`. Output unchanged. | Jun |
| R21 | Stream specifier syntax | In code | **Minor changes in 7.1** | Metadata matching (`:m:<key>:<val>`) now requires backslash-escaping colons. Multiple stream types in single specifier now error. Unlikely to affect Kaltura's use. | Jun |
| R22 | `-top` | 10 flavor params, 9 Sep jobs | **Changed** | Now marks every frame as top field first, ff6 set it only for the stream. Also prints a deprecation warning. Tested. To be decided: keep, or use `-vf setfield`. | Oct S7 |
| R23 | `drawtext` filter | 6 flavor params, 0 Sep jobs | **Missing in our ff8 build** | The command fails: "No such filter". Needs libharfbuzz: `libharfbuzz-dev` and `--enable-libharfbuzz`, and ship `libharfbuzz.so.0`. The build fix is not tested. Decision Oct 11: fix in the build. | Oct S5 |
| R24 | `scale=...:out_color_matrix=bt2020_ncl` | 1 flavor param (2972812), 0 Sep jobs | **Value removed** | The command fails, exit 234. Fix the flavor param: `bt2020` or `bt2020nc`. | Oct S8 |
| R25 | http/https defaults | All http sources | **Changed** | At most 8 redirects, up to 256 s of reconnect delay in total, `Retry-After` is respected, limits on redirects between protocols, new User-Agent. Known from the defaults and the code. Check rules on the CDN or origin that depend on these. | Oct S16 |

## P4 — No Action Required

| Code | Item | Frequency | Status in 8.1 | Source |
|---|------|---:|---|---|
| R26 | `-x264opts` | 96.7% | Still functional | Jun |
| R27 | `-x264-params` | In code | Still functional | Jun |
| R28 | `-flags +loop+mv4` | 98.3% | Still defined (no-op for libx264) | Jun |
| R29 | `-cmp`, `-partitions`, `-trellis`, `-me_range`, `-keyint_min`, `-i_qfactor`, `-refs`, `-bf`, `-sc_threshold`, `-bt`, `-subq` | 93-98% | All still in options_table.h | Jun |
| R30 | `-force_key_frames expr:'gte(t,n_forced*2)'` | 96.6% | Unchanged (expr syntax works) | Jun |
| R31 | `-write_btrt 0` | 99.9% | Unchanged | Jun |
| R32 | `-max_muxing_queue_size` | 91.2% | Unchanged (default still 128) | Jun |
| R33 | `-vprofile` | 96.7% | Routes to `-profile:v` (with warning to use explicit form) | Jun |
| R34 | `-filter_complex` + named outputs | 96.9% | Unchanged behavior | Jun |
| R35 | `-probesize`, `-analyzeduration` | Concat path | Unchanged | Jun |
| R36 | `-f concat -safe 0` | Concat path | Unchanged | Jun |
| R37 | `aresample=async=1:...` | 93.3% | Unchanged | Jun |
| R38 | ffprobe: `pts_time`, `pkt_dts`, `pkt_dts_time` | Used in code | Unchanged | Jun |
| R39 | ffprobe: `key_frame`, `interlaced_frame`, `top_field_first`, `pict_type` | Used in code | Unchanged (field names same, internal source changed to flags) | Jun |
| R40 | ffprobe: `pkt_pos`, `pkt_size` | Used in code | Unchanged output | Jun |
| R41 | ffprobe: `codec_name`, `codec_type`, `pix_fmt`, `width`, `height`, `bit_rate`, `duration`, `sample_rate`, `channels`, `channel_layout`, `display_aspect_ratio`, `r_frame_rate`, `avg_frame_rate`, `profile`, `level` | Used in code | All unchanged | Jun |
| R42 | ffprobe: `color_space`, `color_transfer`, `color_primaries`, `color_range` | Used in code | Unchanged | Jun |
| R43 | ffprobe: `format_name`, `size` | Used in code | Unchanged | Jun |
| R44 | ffprobe: `-show_streams`, `-show_format`, `-show_programs`, `-show_data` | Used in code | All present | Jun |
| R45 | ffprobe: `-of json` / `-of csv` | Used in code | Still work (via `-output_format` alias) | Jun |
| R46 | `-shortest`, `-stream_loop` | Clip flow | Difference of up to a few frames or audio packets. Tested | Oct S10 |
| R47 | Default sync mode of mp4/mov output without `-vsync` and `-r` | 0 in one day of commands | Constant to variable frame rate. No use found | Oct S11 |
| R48 | ffprobe stream fields and csv columns, progress line of the log | Used in code | Changed, but not in what Kaltura's code is known to read. Tested. Whether any code reads the progress line was left as an open question | Oct S12 |
| R49 | Components missing in our ff8 build: `pp` filter, `libopenjpeg` decoder, `hls` protocol and others | 0 | Not used by Kaltura | Oct S13 |

---

## ffprobe Frame Fields: 6.0 vs 8.1

| Field | 6.0 | 8.1 | Action |
|-------|-----|-----|--------|
| `pkt_pts` | Already removed | ✗ | — |
| `pkt_pts_time` | Already removed | ✗ | — |
| `pts` | ✓ | ✓ | None |
| `pts_time` | ✓ | ✓ | None |
| `pkt_dts` | ✓ | ✓ | None |
| `pkt_dts_time` | ✓ | ✓ | None |
| `pkt_duration` | ✓ | **REMOVED** | Use `duration` |
| `pkt_duration_time` | ✓ | **REMOVED** | Use `duration_time` |
| `duration` | ✓ | ✓ | None |
| `duration_time` | ✓ | ✓ | None |
| `pkt_pos` | ✓ | ✓ | None |
| `pkt_size` | ✓ | ✓ | None |
| `key_frame` | ✓ | ✓ | None |
| `pict_type` | ✓ | ✓ | None |
| `coded_picture_number` | ✓ | **REMOVED** | No replacement |
| `interlaced_frame` | ✓ | ✓ | None |
| `top_field_first` | ✓ | ✓ | None |
| `best_effort_timestamp` | ✓ | ✓ | None (new in output position) |
| `crop_top/bottom/left/right` | ✗ | **NEW** | No action (additive) |
| `lossless` | ✗ | **NEW** | No action (additive) |

---

## Required Actions for 6.0 → 8.1

### Must fix:

1. **`-map_channel`** — Remove from all code paths. Replace with `pan` filter or `channelmap` filter. Affects multi-language stream handling in `KDLOperatorFfmpeg6_0.php` → `getMappingsForMultiStream()`.

2. **ffprobe `pkt_duration_time`** — Update all `-show_entries frame=...pkt_duration_time...` to use `duration_time`. Affects `KFFMpegMediaParser.php` frame analysis.

3. **ffprobe `pkt_duration`** — Same as above, use `duration`.

4. **ffprobe `coded_picture_number`** — Remove from `-show_entries`. No alternative needed, nothing uses the value. Removed from `KFFMpegMediaParser.php` and `KChunkedEncodeUtils.php`, tested OK in ff6 and ff8.

5. **`-fflags +shortest`** — Remove from `kClipManager.php:2761`. Keep `-shortest`.

### Should fix:

6. **`-print_format json`** → `-output_format json` (deprecated alias still works but may be removed).

7. **`force_key_frames source_no_drop`** → `source` (if used anywhere).

8. **`drawtext`** — Add libharfbuzz to the ff8 build.

9. **`out_color_matrix=bt2020_ncl`** — Change to `bt2020` or `bt2020nc` in flavor params 2972812.

### Verify empirically:

10. **YUV colorspace negotiation** — Encode same source with both versions, compare ffprobe `color_range` on output. Check for unexpected full→limited or limited→full conversion with `yuv420p`.

11. **Full parallel pipeline** — Run chunked encode workload, verify chunk timing consistency matches 6.0 behavior.

12. **Cropping from the container** — Transcode a mov with a `clap` atom with both versions, compare dimensions and aspect ratio.

13. **Closed captions in H.265** — Transcode a source with closed captions with both versions, check that they are in the output.

---

## Empirical Verification Commands

```bash
# 1. Does -map_channel error?
ffmpeg -i test.mp4 -map_channel 0.0.0 -c:a libfdk_aac -f null - 2>&1 | head -5

# 2. ffprobe pkt_duration_time — gone?
ffprobe -show_frames -show_entries frame=pkt_duration_time,duration_time -of json -v quiet test.mp4 2>&1 | head -20

# 3. ffprobe coded_picture_number — gone?
ffprobe -show_frames -show_entries frame=coded_picture_number -of json -v quiet test.mp4 2>&1 | head -20

# 4. Color range check
ffmpeg -i test.mp4 -c:v libx264 -pix_fmt yuv420p -crf 23 -f mp4 /tmp/out81.mp4 2>&1
ffprobe -show_streams -of json /tmp/out81.mp4 | grep color_range

# 5. -print_format still works?
ffprobe -print_format json -show_streams -v quiet test.mp4 2>&1 | head -5

# 6. Parallel pipeline timing (chunked encode)
# Run a chunked encode job, compare chunk durations vs 6.0 output
```
