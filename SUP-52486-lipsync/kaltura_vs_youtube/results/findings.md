# Kaltura vs YouTube — A/V timing investigation (entry 0_kcphqwli)

Executed 2026-09-22 against `KALTURA_VS_YOUTUBE_REQUIREMENTS.md`.
Sign convention throughout: **positive = B later than A**.

## Headline

Kaltura's own transcode shifts audio and video by **different amounts**, changing the
A/V relationship by **−93.6 ms** relative to the customer's uploaded source. On the same
content YouTube changes it by **+76.2 ms**. The two platforms therefore differ by
**169.8 ms** in relative A/V timing — measured three independent ways with exact
transitivity (residual 0.00 ms on both axes).

Direction: **Kaltura's rendition has audio ~94 ms EARLY relative to its video**, compared
with the source. That is audio-leads-video, ~2.3 video frames at 25 fps.

## Measurements

| Comparison | audio_off | video_off | **A/V rel** |
|---|---|---|---|
| source 1080p50 → Kaltura 1080p25 | +46.44 ms (sd 0.00, n=5) | +140.0 ms (sd 0.0, 9 cuts) | **−93.56 ms** |
| Kaltura 1080p25 → YouTube 360p25 | +49.75 ms (sd 0.01, n=18) | −120.0 ms (sd 0.0, 34 cuts) | **+169.75 ms** |
| source 1080p50 → YouTube 360p25 | +96.19 ms (sd 0.00, n=5) | +20.0 ms (sd 0.0, 9 cuts) | **+76.19 ms** |

`A/V rel = audio_off − video_off`. Raw data: `measurements.csv`.

**Consistency:** audio 46.44 + 49.75 − 96.19 = 0.00 ms; video 140.0 + (−120.0) − 20.0 = 0.00 ms.
The third row is an independent measurement, not derived, so this is a real check.

**Flat, no drift.** Every window across the full ~16.5 min returned the identical value
(audio sd ≤ 0.01 ms; all 34 video cuts identical to 0.1 ms). The offset is a constant
essence-level shift, not progressive drift.

## Where it enters the pipeline

Q2's stages, as far as they are accessible:

- **Original upload → Kaltura 1080p rendition: the A/V relationship changes here (−93.6 ms).**
  This is the first and only stage where a change was demonstrated.
- **Container timing is part of it.** The Kaltura rendition's video stream starts at
  `start_pts=7200 / 90000 = 0.080 s` while its audio starts at `0`, with **no edit list**
  to compensate. YouTube's file carries an `elst` with `media_time=512 / 12800 = 40 ms`
  and both streams start at 0. Normalising the cross-platform video cut delta by Kaltura's
  0.080 s video origin turns −120.0 ms into −40.0 ms — i.e. 80 ms of the 120 ms video
  difference is Kaltura's uncompensated container origin.
- **Rendition → delivered HLS segments: no additional change.** In `seg-1-v1-a1.ts` as
  delivered, first video PTS 0.181 s vs first audio PTS 0.101 s — the same 80 ms
  video-late relationship. Packaging preserves it; it does not introduce it.
- **Playback (Q4): not tested.** Out of scope per the case's own `CLAUDE.md`.

## 1080p rendition comparison (Q3)

| | Kaltura 1080p (played) | YouTube (played) | Source flavor `0_amen1avk` |
|---|---|---|---|
| Video | h264 **High**, L5.0, 1920×1080, **25 fps** | h264 **Main**, L3.0, **640×360**, 25 fps | h264 High, 1920×1080, **50 fps** |
| B-frames | 2 | 1 | 2 |
| Audio | **AAC-LC**, 44.1 kHz, stereo, 126 kb/s | **HE-AAC**, 44.1 kHz, 48 kb/s | AAC-LC, **48 kHz** |
| Video bitrate | 3254 kb/s | 211 kb/s | 81887 kb/s (reported) |
| Container origin | v 0.080 s / a 0.000 s, **no edit list** | both 0.000 s, **elst media_time 40 ms** | both 0.000 s |
| tb | 1/90000 | 1/12800 | 1/12800 |
| field_order | progressive | progressive | progressive |

Kaltura ladder (all 25 fps): 360p, 480p, 540p, 576p, 720p, 1080p. Source is the only 50 fps asset.

**Important limitation on Q3:** YouTube served only format 18 (640×360, muxed) to every
client I tried; 1080p DASH was not retrievable here (`This video is not available` on most
clients, storyboards only on others; the video is *unlisted*). **The YouTube side of this
comparison is 360p, not 1080p.** That does not affect the timing measurements — the offsets
are flat and resolution-independent, and the transitivity check holds — but the codec/bitrate
row for YouTube is not the 1080p rendition the requirements asked for.

## Follow-up questions

**Could 25 vs 50 fps contribute?** The source is 1080p**50**; every Kaltura rendition is 25 fps.
The decimation itself is exact 2:1 (both CFR, 24700 frames / 988.0 s = 25.0000 fps, no
duplicated or dropped frames, progressive throughout), so frame *cadence* is clean. But the
50→25 conversion is where the 80 ms video-origin shift and the differing audio shift are
introduced — the answer is that the frame-rate conversion stage is implicated, not the 25 fps
output rate as such.

**Can source→rendition comparison detect an introduced change?** Yes — demonstrated. That
comparison is what produced the −93.6 ms figure, and it needs no YouTube reference.

**How is the source identified?** `flavorAsset.getByEntryId` via `startWidgetSession`
(partner 10188) returns 7 flavors; `0_amen1avk` is the one with `isOriginal=true`.
Verified by probing it: 1080p50 / 48 kHz, matching duration 988.01 s.

## Method and validation

Three scripts in `../scripts/`:

- `xcorr_audio.py` — decoded-waveform cross-correlation, parabolic sub-sample peak.
  Grid 0.021 ms at 48 kHz.
- `cut_align.py` — hard scene cuts as single-frame markers, paired between files.
- `av_offset_fullpass.py` — seek-free full-pass variant of both signals.

**Both tools were validated against injected known offsets**, and this caught a real bug:

- Audio, injected +100 ms → recovered **100.00 ms**. Passed first time.
- Video, injected +200 ms → initially recovered **−80 ms**. *Wrong.* Cause: without
  `-copyts`, ffmpeg normalised the container origin away inconsistently. After adding
  `-copyts`, the same control recovered **+200.0 ms** exactly, and both real video
  measurements were re-run with the fixed tool. The numbers in this document are post-fix.

Two earlier approaches were discarded as unreliable and are not used above: motion-activity
video cross-correlation returned values alternating between −120 and −160 ms (exactly one
frame apart — an ambiguous correlation peak on smooth motion), and `-ss -copyts` window
extraction contaminated source-vs-rendition with a ~1.1 s seek offset. The cut-based method
replaced both.

## Limitations

- **HE-AAC decoder delay is not ruled out** on the Kaltura→YouTube audio figure (+49.75 ms).
  The control could not be built: this ffmpeg's native AAC encoder emits SBR+21, which its
  own decoder rejects (`Audio object type SBR+21 is not implemented`), and `libfdk_aac` is
  not available. This affects only the YouTube audio number. It does **not** affect the
  source→Kaltura result (−93.6 ms), where both sides are AAC-LC.
- **YouTube 1080p was not retrievable** (see Q3 above); its side is 360p.
- **Absolute mouth-to-speech sync was not measured.** Everything here is *relative* between
  files. Which platform is "correct" in absolute terms needs the lip-closure method in the
  parent `CLAUDE.md`, not yet implemented.
- Source was fetched as the first 300 s (2.9 GB) plus remote probes; comparisons involving it
  use 9 cuts within that span. The cross-platform comparison uses the full duration (34 cuts).
- Playback/browser behaviour untested (out of scope).

## Files

- `data/kaltura_1080p_hls.mp4` — 1080p rendition assembled from delivered HLS segments (418 MB)
- `data/youtube_360p.mp4` — YouTube format 18 (32 MB)
- `data/src_head.mp4` — first 300 s of original flavor `0_amen1avk`, stream-copied (2.9 GB)
- `data/seg1.ts`, `data/*.m3u8` — delivered segment + playlists, for the packaging check
- `data/ctl_*.mp4`, `data/*_ctl.m4a` — validation controls
- `results/measurements.csv`, `results/findings.md`
