# Kaltura vs YouTube — investigation definition and requirements

Reconstructed from the user's requests and the agreed investigation plan in the September 21, 2026 conversation. This document contains no test results.

## Objective

Investigate the customer's report that the same content has visible lip-sync problems on Kaltura but not on YouTube. Locate where audio/video alignment differs and establish the root cause where the evidence permits. Treat the customer report as an observation to verify, not an established cause.

## Test inputs and scope

- Kaltura: https://www.vitentv.no/media/t/0_kcphqwli
- YouTube: https://www.youtube.com/watch?v=EvdlBJGBmQ0
- Focus on **1080p on both platforms**, including the associated audio streams. Verify which renditions actually play.
- The platforms have their own renditions of the same content. Do not assume their uploaded source files are identical; establish source identity where possible.
- This is an investigation for the agent to execute, not a questionnaire for the customer.
- Keep HLS/ABR delivery. Inspecting an MP4 rendition is an analytical comparison, not a proposal to switch playback to MP4.
- Make no remote configuration changes during the investigation.

## Questions to investigate

### 1. Is there a measurable relative A/V timing difference?

Obtain matching media samples from both platforms. Match decoded audio and corresponding video frames in identical speech passages, and measure how their relative timing differs. State the offset direction, magnitude, uncertainty, and sampled intervals. Distinguish cross-platform timing differences from an absolute measurement of mouth-to-speech sync.

### 2. Where does the difference enter the pipeline?

Compare the accessible stages:

- Original Kaltura upload → Kaltura 1080p rendition.
- Kaltura MP4 rendition → delivered HLS segments.
- Delivered media → browser media buffers/playback.
- Kaltura media → corresponding YouTube media.

Account for audio priming, edit lists, and presentation timestamps. Stream start-time differences alone are insufficient to establish a lip-sync error. Separate source, transcoding, packaging, and playback explanations.

### 3. How do the 1080p renditions differ technically?

Produce a side-by-side comparison of the actual played streams:

| Area | Properties to inspect |
| --- | --- |
| Video | Codec, profile/level, resolution, frame rate and cadence, bitrate, pixel format, bit depth |
| Encoding structure | B-frames, reference frames, GOP/keyframe spacing, recoverable codec-specific settings |
| Audio | Codec, bitrate, sample rate, channels, priming/delay |
| Packaging and timing | Container/delivery format, segment boundaries, PTS/DTS, edit lists, discontinuities |
| Decode complexity | Structural differences, hardware/software decoding where exposed, dropped frames, playback behavior |

Separate measured properties from inferred complexity. Identify encoder settings that cannot be recovered; do not invent presets or encoding commands.

### 4. Does browser playback explain any remaining discrepancy?

If media timing does not explain the report, investigate browser playback and Kaltura player configuration. Check startup and seeking behavior and whether an offset is constant, drifting, or intermittent. Use controlled comparisons where possible and record the tested environment. Customer-specific reproduction requires the customer's browser/OS, audio output, and example timestamps; record missing information as a limitation.

### 5. Can the root cause be established?

Identify the first stage with a demonstrated change in relative A/V timing and the evidence for its mechanism. Report a confirmed cause only to the extent supported by the investigation; distinguish demonstrated timing changes from unverified explanations. State what remains unresolved.

## Follow-up questions added by the user

- Could a difference between 25 fps and 50 fps contribute to the reported lip-sync difference?
- Can source-to-rendition comparison detect an introduced lip-sync change?
- How is the Kaltura original source identified and verified?

## Deliverables

- Evidence-based investigation report addressing the questions above, with a 1080p rendition comparison and timing measurements.
- Confirmed cause if established, plus unresolved questions and measurement limitations.
- An inventory of tools/scripts and retrieved data used, with useful scripts and evidence preserved outside `/tmp` for future use, as subsequently requested.

## Request provenance

The September 21 requests were: investigate the RCA for Kaltura versus YouTube; run the inquiry directly; compare rendition codecs, settings, and complexity; focus on 1080p; then address the follow-up questions and preserve useful investigation material. The detailed checks above reflect the investigation plan stated in that conversation.

Source transcript: `/home/anatolschwartz/.codex/sessions/2026/09/21/rollout-2026-09-21T10-51-11-01a0c2f2-8f3c-78c3-8ee8-77ffc3f0a163.jsonl`.
