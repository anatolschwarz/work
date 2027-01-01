# What to test in an FFmpeg upgrade

> **This list is for the ffmpeg 6.0 → 8.1.1 upgrade. It is not static: generate it again for every upgrade,** from that upgrade's risk
> matrix, the current prod usage, Kaltura's current code and the user's list. Use this one as a starting point.

**Claude's list and the user's list, merged.** Items only. How often prod uses them, and what is already covered by the sets,
is not filled in yet.

**From:** `user` = in the user's list. `code` = the usage inventory of Kaltura's code. `prod` = the statistics of prod commands. `risk` = the risk matrix, with the R code.
`sets` = found in setZ to setZ2. `plan` = the user's plan. `own` = my addition, not checked against Kaltura's code.
`api` = the video codecs, audio codecs and formats in Kaltura's public API schema, version 21.12.0. Rows A25 and B12-B17 were added from it, for the user's "Special codecs/muxers".

**Braces {}** in "Item" = the user's wording, where it differs from mine.

**Mainstream codecs, the user's definition:** H264 with all profiles, H265, VP8, MPEG4/3GP, Theora, AV1, VP9, fdk_AAC, native AAC, MP3.
Most of them are default or common for the users, or candidates, like AV1.

## A. Sources (input)

User's item for the whole group: **Special sources (????)**

| # | Item | From |
|---|---|---|
| A1 | H264 and H265 sources, including 10-bit and 4K | user, sets, own |
| A2 | VP8, VP9 and AV1 sources | user, own |
| A3 | Prores, DNxHD, MPEG2, DV | user, plan (ProRes), own |
| A4 | Old formats: various WMV codecs, FLV, MPEG4/3GP, AVI | user, own |
| A5 | Containers: mp4, mov, mkv, webm, mpegts, mxf, flv, avi, wmv | code (part), own |
| A6 | Fragmented mp4 | sets |
| A7 | Variable frame rate | risk R12, sets |
| A8 | Unusual frame rates: 23.976, 29.97, under 15, 50, 60 | prod (part), own |
| A9 | Interlaced | code, prod |
| A10 | Rotated, portrait | user, code, sets |
| A11 | Full color range | risk R11, sets |
| A12 | Missing or invalid color tags | sets |
| A13 | HDR, bt2020 | risk R24, own |
| A14 | 4:2:2 and 4:4:4 pixel formats, RGB | code (4:2:2), sets (RGB), own |
| A15 | Non-square pixels | code, own |
| A16 | Cropping in the container (`clap`) | risk R13 |
| A17 | Closed captions in the source | risk R14 |
| A18 | Last frame with a long duration | sets |
| A19 | Audio only, video only, still image | code, prod, sets (audio only) |
| A20 | Several audio streams, mono, stereo, 5.1 | code, risk R1 |
| A21 | Start time other than 0, audio and video of different length, timestamp gaps | own |
| A22 | Damaged or cut-off files | own |
| A23 | Very short and very long {Long contents (1h-3h)} | user, own |
| A24 | Sources over http/S3 | risk R25, sets |
| A25 | VP6, WMV3, VC-1 (`wvc1a`), WMA Pro: ffmpeg 8.1.1 has no encoder for them, so only as sources | user, api |

## B. Outputs

User's item for the whole group: **all supported codecs**

| # | Item | From |
|---|---|---|
| B1 | H264: baseline, main, high | user, prod |
| B2 | H265, including `hvc1` | user, code, prod, risk R14 |
| B3 | VP8, VP9 | user, code, sets |
| B4 | AV1 | user, code |
| B5 | Other video encoders in the code: MPEG2, MPEG4/3GP, DV, FLV, Theora, WMV | user, code |
| B6 | fdk_AAC (`libfdk_aac`) | user, prod |
| B7 | Other audio encoders in the code: native AAC, MP3, Vorbis, AMR, MP2, PCM, WMA | user, code |
| B8 | Containers: mp4, mov, webm, mkv, mpegts, HLS and segments, others in the code | code |
| B9 | Copy without encoding, video and audio | code |
| B10 | EaR (encryption at rest), both ways: writing encrypted output, and reading encrypted sources (`-decryption_key`) | user, code, prod |
| B11 | Frame sizes from small to 4K | prod (part), own |
| B12 | Prores: Proxy (`apco`), LT (`apcs`), 422 (`apcn`), HQ (`apch`) | user, api |
| B13 | DNxHD | user, api |
| B14 | H.263 | user, api |
| B15 | AC-3, E-AC-3 | user, api |
| B16 | HE-AAC (`aache`) | user, api |
| B17 | Containers not named in B8: 3gp, m4v, m2ts, avi, flv, mpeg, mxf, ogg/ogv, wmv/wma, wav, mp3, isma/ismv | user, api |

## C. Encoding options

| # | Item | From |
|---|---|---|
| C1 | Rate control: bitrate, CRF, maxrate and bufsize, two-pass {2 pass} | user, code, prod |
| C2 | GOP and forced keyframes: position and interval {KF (force_key_frame) positions} | user, code, prod, risk R9 |
| C3 | B-frames, with and without | prod, sets |
| C4 | Constant frame rate output (`-vsync`), frame rate conversion | code, prod, risk R10, R12, R16 |
| C5 | `-x264opts`, `-x265-params` | code, prod, risk R26 |
| C6 | Content-aware encoding {CAE/Complexity}, customer profile overrides | user, sets |
| C7 | `-top` | risk R22 |

## D. Filters

User's item for the whole group: **all used filters**

| # | Item | From |
|---|---|---|
| D1 | `scale`, `setsar`, `pad`, `crop` | code (part), prod |
| D2 | Deinterlacing, `yadif` | code, prod |
| D3 | Overlay, watermark {Watermarking} | user, code, prod |
| D4 | Burned-in subtitles, `drawtext` {Subs} | user, code, risk R23 |
| D5 | `fade`, `rotate` | user, code |
| D6 | `aresample`, audio sync | code, prod |
| D7 | `loudnorm`, `volume` {specially 'loudnorm' filter - verify same behavior} | user, code, prod |
| D8 | `amerge`, `amix`, `pan`, `channelsplit`, `-map_channel` | code, prod, risk R1 |
| D9 | Color conversion, `out_color_matrix` | risk R24 |

## E. Flows

User's item for the whole group: **all supported flows**

| # | Item | From |
|---|---|---|
| E1 | Plain encode, one process | code |
| E2 | Chunked encode: H264 and H265 (mpegts concat), VP9 and AV1 (demuxer concat) {CE smooth merging - can be inquiry from the existing converts, no need for dedicated converts} | user, code, risk R6 |
| E3 | 2 pass, with CE and non-CE | user, code |
| E4 | Clipping, trimming, joining several entries {edited/multi edited; Clip/trim - flow & position preciseness} | user, code, plan, risk R5, R46 |
| E5 | Image to video | risk R5 |
| E6 | Thumbnails, with / w/out rotation, position preciseness | user, code |
| E7 | Segments and HLS packaging | code |
| E8 | Black frame, scene change and loudness detection {blackdetect/silencedetect - ARF support funcs; lavfi} | user, code |
| E9 | Chunks + uDrm (h264 and h265) + playback. A specific use case | user, code (the merge, `KChunkedEncode.php:960-972`) |

## F. ffprobe

User's item for the whole group: **FFprobe/Extract media focused tests**

| # | Item | From |
|---|---|---|
| F1 | Streams, format and programs in JSON: all the fields that the code reads | user, code, risk R7, R8, R48 |
| F2 | Frame analysis in CSV and JSON: names, order and number of the fields | user, code, risk R2, R3, R4 |
| F3 | Interlace detection | user, code |
| F4 | Rotation in `side_data_list` {Rotation} | user, code, risk R8 |
| F5 | Color fields | user, code, risk R42 |
| F6 | KFFmpegParser: garbled audio check and fast start check. Both read the text output of ffmpeg / ffprobe | user, code |

## G. Results to compare, old vs new

| # | Item | From |
|---|---|---|
| G1 | The command succeeds, no new errors or warnings that matter | risk |
| G2 | VMAF, including short drops that the average hides | sets |
| G3 | Bitrate and file size | sets |
| G4 | Durations, frame count, first and last frame | sets |
| G5 | Audio and video sync, start time | own |
| G6 | Audio quality and loudness {'loudnorm' - verify same behavior} | user, own |
| G7 | Dimensions, aspect ratio, pixel format, color range and tags | sets |
| G8 | Playback on real players and devices | own |
| G9 | CPU and elapsed time, per codec and per architecture. Run a large random non-CE set per arch | sets |
| G10 | Memory | own |

## H. Build and platform

| # | Item | From |
|---|---|---|
| H1 | ARM and x86 | sets |
| H2 | Codecs, filters, protocols and libraries that Kaltura uses are in the build | risk R23, R49 |
| H3 | Known CVEs and our own patches | sets (issue O9) |
| H4 | Codec library versions | risk R15 |
| H5 | CPU optimizations are in the build | sets (issue O2) |
| H6 | Code that reads the ffmpeg log or progress line | risk R48 |
| H7 | Exit codes and error handling in the batch workers | own |
| H8 | FFmpeg version detection still works: in the CE code (`KChunkedEncode.php:1561`, used in line 960 to choose `filter_units`), and in other places, not searched yet | user, code |

## Open, for later

| User's item | What is open |
|---|---|
| Special codecs query for recently used (3 mon) | A query to run, not a test item. Its result decides on B5, B7, B8 and B12-B17 |
| Special sources ???? | No content yet in the user's list |

## Contradictions

None left. Checked and closed on 2026-12-30:

- **H264 with all profiles:** Kaltura supports baseline, main and high, the same as B1.
- **ProRes:** both, as a source (A3) and as an output (B12).
- **`drawtext` missing in the ff8 build:** not a contradiction. It is issue O10 in `ff6to8-issues-and-actions.md`, for the new build.
