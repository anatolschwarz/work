# setX — root cause of the 15 prod-vs-ff6 baseline failures

**Date:** 2026-08-28 · **Channel:** anomaly (prod-vs-ff6 only) · **Scope:** the 15 gate failures that
form the A–E baseline. Not the FF8 trio (s13/s14/s15), not the 4 no-verdict rows (category X).

> **Read this first — categories re-cut 2026-09-02** (`docs/ff8tests_inquiry_method.md` §0).
> A–E/X are **symptoms**, not causes, and are now `CS` ids: A = CS1 `VMAF`, B = CS2 `VBR`,
> C = CS3 `DUR` + CS4 `DIM`, D = CS5 `FPS` + CS6 `AUD`, E = CS7 `CONT`, X = CS8 `INC`.
> Causes are a separate axis: **CC1 `DRSRC`** drop-source swap, **CC2 `REPL`** replacement,
> **CC3 `DLTAS`** deleted asset, **CC4 `PRMOL`** params overload.
>
> This file was written before any row was root-caused, and each section's *cause* reading has since
> been superseded — §A by CC1, §B by CC1, §C by CC2, §D by CC4, §E by CC1. The corrections are inline
> below; the measurements are unchanged and still good. Mapping: **CS1, CS2, CS7 → CC1** ·
> **CS3, CS4 → CC2** · **CS5, CS6 → CC4** (on a CC2 entry) · **s10 → CC3** ·
> **s48/s49/s50 → no cause established** (§5b there).

## Why these 15

`results.csv` verdict counts (verified against the CSV, not the prose):

| comparator | FAIL | PASS | INCOMPLETE |
|---|---|---|---|
| prod-vs-ff6 | **15** | 31 | 4 |
| prod-vs-ff8 | 18 | 28 | 4 |
| ff6-vs-ff8 | 3 | 43 | 4 |

Rows where ff6=PASS and ff8=FAIL are exactly s13/s14/s15 (`1_hv3fszcl` ≥540p). So 18 − 3 = 15
mirrored, and **all 15 below have `ff6-vs-ff8 = PASS`** — none is ff8-attributable.

These 15 are the **recorded baseline**, not an investigation queue. An *anomaly* on a later set =
a prod-vs-ff6 failure that does not reduce to a category below.

## Data used

Local only, no remote fetch:
- `Downloads/report_ff6.csv` — `ffm8_report.py` output, 46 rows (= 46 executed sessions).
  Carries Result, Severity + details, VMAF score/values, SourceCompare 1st/2nd, and 13
  `diff<field:…>` columns. Also converted to `Downloads/report_ff6.xlsx`.
- `Downloads/results.csv` — setX roll-up, 50 rows, with the A–E/X/FF8 category labels.
- `Downloads/findings.md` — the Jul-30 characterization.

Join script: `/tmp/rootcause15.py` (strips the `convert_ff6_` prefix to match `<entry>_<asset>`).

Read order in `VMAF_Values` / diff pairs is **f1-f2**, i.e. **prod-ours**.

## A = CS1 `VMAF` (6) — s7, s9, s24, s31, s35, s37 · prod is the low operand · cause **CC1 `DRSRC`**

All 640×360. **Zero metadata diffs** — bitrate, duration, dimensions, fps all inside tolerance.
Only VMAF trips, and prod sits 9.1–17.7 points *below* our encode:

| s | entry | prod | ours (ff6) | gap |
|---|---|---|---|---|
| 7 | `1_lm9tt3i1` | 80.573 | 92.907 | +12.33 |
| 9 | `1_4zrzl3kc` | 69.505 | 87.222 | +17.72 |
| 24 | `1_mmh33j0k` | 77.549 | 86.899 | +9.35 |
| 31 | `1_93eh0hou` | 84.747 | 93.850 | +9.10 |
| 35 | `1_lhonkj5m` | 75.770 | 87.571 | +11.80 |
| 37 | `1_hucdzqzn` | 75.190 | 87.898 | +12.71 |

Same bitrate, same dimensions, materially worse picture ⇒ not a bitrate or scaling difference.

**Root-caused 2026-08-30 — CC1 `DRSRC`, 6 of 6 rows** (`_findings_2026-08-30.md` Finding 1). Prod
encoded the entry's **original ingest file**, which Kaltura flagged deleted (or never made an asset
of) while leaving the file on storage; setX encoded the **promoted source asset** — and VMAF then used
that same promoted asset as its *reference*. Prod's output is therefore scored against a file it never
saw, and the 9–18 point gap is a reference mismatch, not an encode-quality difference. Verified per
row by fetching prod's own `.conv.log` and reading its resolved `-i`: in all six it differs from the
setX `-line` source, and the KDL body is byte-identical between the two runs. 5 of the 6 originals
were Chrome-captured WebM/VP9, 1 was Intel-QSV h264 mp4 ⇒ mechanism, not codec. s35 additionally
upscales its reference 720p→1080p.

The hypothesis this section originally carried — *weaker encoder settings on prod's side, or
generation loss* — is **retracted**. Both sides' commands match; prod is not the degraded encode.

Still unquantified on these rows: prod ran **chunked**, setX plain single-process.

> Prod `.conv.log` access is **confirmed** as of 2026-09-02 — obtained for s26 via a presigned S3
> URL on `nvp1-kalt-ovp-content` at `entry/flavors/<2>/<2>/<entryId>_<assetId>_<ver>.mp4.conv.log`.
> No Kaltura API action serves it; the user supplies the presigned URL. It contains prod's full
> command line, the input path, and prod's ffprobe of that input. This is the route that settled
> §A and §B.

## B = CS2 `VBR` (2) — s26, s39 · different input file under capped CRF, no quality effect · cause **CC1 `DRSRC`**

| s | entry | asset | prod kbps | ours kbps | delta | VMAF delta | status |
|---|---|---|---|---|---|---|---|
| 26 | `1_cz6jl1xv` | `1_1bkueany` | 205.57 | 191.92 | −6.6% | −0.11 | **Root-caused 2026-09-02** |
| 39 | `1_bl8a8pjb` | `1_uvo6y0nx` | 392.31 | 367.77 | −6.3% | −0.19 | **Root-caused 2026-09-02** (setX input inferred, not probed) |

Both just past the **5%** `videoBitRate` tolerance (§4.2); VMAF flat. ff6 and ff8 agree
(191.92 / 191.95) ⇒ not an encoder-version effect.

### s26 — root cause (prod `.conv.log`, 2026-09-02)

The earlier wording here — *"our rate control lands slightly under prod's target"* — was **wrong**.
There is no bitrate target in effect and no rate-control difference. Prod's own convert log
(`1_cz6jl1xv_1_1bkueany_1.mp4.conv.log`) settles both points:

**1. Rate control is capped CRF, not bitrate-targeted.** Prod's command (log:155) carries
`-b:v 400k -maxrate 400k -bufsize 1200k -crf 23`. libx264 lets `-crf` win over `-b:v`, so
`maxrate`/`bufsize` act only as a cap. Output bitrate is set entirely by input complexity.
Neither run approaches the 400k cap (205.57 / 191.92) — this screen capture is quality-limited,
not bitrate-limited. `-b:v 400k` never binds, so "prod's target" does not exist.

**2. The two runs encoded different input files.** Prod's input was
`/entry/flavors/l1/xv/1_cz6jl1xv_1_vq9b4qph_11.mp4` — asset `1_vq9b4qph`, which is **not in the
entry's asset list** (dropped original). Its probe is embedded in the log; ours was probed live:

| | prod's input `1_vq9b4qph` | our input `1_3ezzwgll` |
|---|---|---|
| video bitrate | 1 844 381 | 1 312 995 |
| size | 17 375 292 | 13 202 843 |
| frames | 1571 (21.48 fps avg) | 1609 (22 fps) |
| SAR | 125:124 | 1:1 |
| audio | 48 000 Hz @ 48 kbps | 44 100 Hz @ 125 kbps |
| encoder tag | NVIDIA H.264 Encoder MFT | Lavf60.3.100 |

Prod's input is the raw Kaltura Capture file. Ours is a Kaltura re-transcode of it at 71% the
bitrate. At a fixed CRF 23, our already-lossy, softer input costs fewer bits — hence 191.92 vs
205.57, at matched VMAF (88.92 / 89.02).

So the −6.6% is an **input-file difference, not a rate-control difference and not an ffmpeg
regression**. Prod's executor was `chunked_ffmpeg` (single chunk, 1609 frames, plus
`zones=0,10,q=12` on the chunk head — log:380); setX ran plain single-process ffmpeg.

Not verifiable, and not pursued: prod's input `1_vq9b4qph` is gone — `serveFlavor` 404s on the
dropped asset and the log's presigned S3 URL expired 2026-05-06 (issued 05-01,
`X-Amz-Expires=432000`). A local A/B re-encode of both inputs is therefore impossible, and
different sources producing different renditions needs no further proof.

### s39 — root cause (prod `.conv.log`, 2026-09-02)

Prod and setX encoded **different input files**, under a command whose rate control is capped CRF,
not a bitrate target. Same flavorParams **487041** and same executor **`chunked_ffmpeg`** as s26.

**1. Rate control is capped CRF.** Prod's command (`1_bl8a8pjb_1_uvo6y0nx_1.mp4.conv.log`:133)
carries `-b:v 400k -maxrate 400k -bufsize 1200k -crf 23`. `-crf` wins over `-b:v` in libx264, so
400k is only a VBV cap and output bitrate follows input complexity. Output 640×360 @ 20 fps.

**2. Different inputs.** Prod's input was
`/entry/flavors/8p/jb/1_bl8a8pjb_1_jp0bws0l_11.webm` — asset `1_jp0bws0l`, a dropped asset absent
from the entry's asset list: **VP9 Profile 0, 1920×1080, 20 fps, Opus mono 48 kHz,
`encoder: Chrome`, 1712.74 kbps, 3458.5 KB** (log:364-377; the file itself was fetched
2026-09-02 and probes identically). A browser-recorded original. setX encoded the entry's
promoted source asset instead — a Kaltura re-transcode of that original, lower bitrate and
already lossy. At fixed CRF 23 the softer input costs fewer bits: 367.77 vs 392.31 kbps.

Unlike s26, prod here was **riding the cap**: 392.31/400 = 98.1%, ours 367.77/400 = 91.9%. At
CRF 23 a 1080p20 Chrome recording wants more than 400k, so prod clipped; our transcoded input
did not reach it.

**Unverified:** setX's input identity is inferred from the promote-and-drop pattern, not probed —
the log carries no `partnerId`, so no widget KS can be minted to list the entry's assets.
Confidence: Med. To close: partner id for `1_bl8a8pjb` → `flavorAsset.getByEntryId` +
`flavorAsset.getUrl` → ffprobe the source in place.

### §B verdict

Both §B rows have one cause — **CC1 `DRSRC`**: **prod encoded the true original; setX encoded the promoted
re-transcode, under a capped-CRF command where output bitrate tracks input complexity.** Neither
row is a rate-control difference and neither is an ffmpeg 6→8 effect (`ff6_v_ff8 PASS` on both).
The category name "rate-control target" was wrong and has been replaced.

## C = CS3 `DUR` + CS4 `DIM` (2) + C/E (1) — s32, s33, s34 · all `1_vyweb25p` · cause **CC2 `REPL`**

> **Corrected 2026-09-02.** The "two independent defects" framing below is **retracted** — both
> symptoms fall out of **one** cause. Entry `1_vyweb25p` was **replaced**: its assets are links to a
> temp entry's files, so prod's bytes come from the temp entry's job on a different source, while setX
> works under the original entry's ids (`_findings_2026-08-30.md` Finding 4 — one `-line` naming three
> entries). The duration excess is prod's output measured against the *wrong* source, and the
> dimension drift is KDL re-deriving the target from setX's actual source. Detail: `docs/ff8tests_inquiry_method.md`
> §4 Dimensions.

**1. Prod is 4.2 s longer than the source** — `SC_1stContDur 181366-185597` ms → `SC_1st:BAD`.
Our output matches source (181394, +28 ms). ~~**Prod's defect.**~~ **Retracted 2026-09-02:** prod's
output is being measured against a source it never encoded from — the `-line` pairs the original
entry's source with the temp entry's prod file (Finding 4). A comparison artifact of CC2, not a prod
defect.

**2. Aspect-preserving rounding differs — ours drifts, prod does not:**

| s | flavor | prod | DAR | ours | DAR |
|---|---|---|---|---|---|
| 32 | 704×360 | 704×360 | 1.95556 (= source) | **708**×360 | 1.96667 |
| 33 | 1760×900 | 1760×900 | 1.95556 | 1760×**896** | 1.96429 |

Prod holds *its* source's DAR exactly; ours holds *ours*. Identical in ff6 and ff8, so not an
encoder-version effect.

**Not a scaler defect.** The reading "our KDL scaling logic" is **retracted**. KDL re-derives the
target from the actual source on every run — 360×DAR, round, then match the flavor's modulus (mod-2
for these h264 variants: `KDLFlavor.php:947,983,1005,1152,1173,1210`). `708×360` and `1760×896` are
the *correct* output of that arithmetic for setX's source; `704×360` and `1760×900` are the correct
output for prod's. Two sources, one formula ⇒ the divergence is **CC2**, and the rounding is only the
propagation step.

**s34** is the audio-only flavor of the same entry: same prod-longer-than-source, plus
`contId mp42~isom` (see E). Labelled `C/E` in the roll-up — counted once, unlike `findings.md`'s
prose which lists it under both.

## D = CS5 `FPS` + CS6 `AUD` (3) — s40, s41, s42 · all `1_gc18dapy` · 8488 s source · cause **CC4 `PRMOL`**

Source 59.94 fps; prod keeps 59.94 and **ours emits 29.97 — on s41 and s42 only.** Audio reduced on
all three — 48000→44100 Hz, bitrate 189→62 (s40) / 253→126 (s41) / 317→126 kbps (s42). Identical in
ff6 ⇒ our config. VMAF still favours ours (s41 88.0 prod vs 93.3 ours; s42 87.2 vs 92.7) — inflated,
because a 29.97 output is scored against a 59.94 reference.

**Correction (2026-08-30):** the blanket "prod keeps 59.94, ours emits 29.97" is **wrong for s40**
(`1_3du6nptx`) — `-r 29.97` is on **both** commands there, and that row's `vidFps` cell in
`report_ff6.csv` is empty. It holds for s41 and s42.

**Root cause (2026-09-02, admin KS against the live API) — CC4 `PRMOL`.** Both candidate causes
below are **retracted**: there is no max-frame-rate cap in *our* flavor path and no PsF
misdetection. The harness regenerates the command from the **bare** flavorParams row
(`test_ffmpeg8.php:493`, `assetParamsPeer::retrieveByPK`) and never reads the entry's
`conversionProfileId`, so the conversion profile's `overloadParams` are never merged. Profile
**13627093** / partner **2783511** carries: 487061 → `AudioBitrate 192`, `SampleRate 48000`;
487081 → `MaxFrameRate 60`, `AudioBitrate 256`; 487091 → `MaxFrameRate 60`, `AudioBitrate 320`
(+ `ConversionEnginesExtraParams`). Prod's measured audio tracks each overload (189.38 / 253.38 /
317.38); ours tracks the flavorParams default (61.59 / 125.59 / 125.59). The fps halving appears on
exactly the two rows carrying `MaxFrameRate 60` and is absent on the one without it — which is also
why s40 shows no fps diff. `ff6_v_ff8 PASS` on all three ⇒ not an ffmpeg 6→8 effect.

*Retracted candidates, kept for the record:* a max-frame-rate cap in the flavor definition (it is in
the **profile**, and prod is the side that has it); scan-type / PsF misdetection on the 59.94 source.

The audio bitrate drop is still a real quality reduction in setX's output, not cosmetic — it is a
harness config gap, not a prod defect.

The entry itself is also a **CC2** case (replaced onto temp entry `1_nbze5w4c`); the measured diffs
are CC4.

## E = CS7 `CONT` (1) — s29 · container id · cause **CC1 `DRSRC`**

`contId mp42~isom`, audio-only, everything else OK.

**The "muxer brand" reading is retracted (2026-09-02).** This is an audio-only flavor, so there is no
`ftyp` box to carry a major brand — the value arrives **inherited from the input**. And the two runs
had different inputs: prod encoded `1_nd91nhu1_import.mp4`, the raw import that never became an asset;
setX encoded the promoted asset `1_nd91nhu1_1_0orxl7xj_1.mp4`. The row's +52 ms / +349 B payload delta
is the proof — one file cannot produce two outputs. So `contId` here fingerprints the **inputs**, not
the muxers, and the row is CC1, not a cosmetic ffmpeg default.

Same field on s34 (`1_vyweb25p` / `1_l1jti23n`) resolves the same way — inherited ID3 rather than a
container brand (`_findings_2026-08-30.md` Finding 3) — on a CC2 entry.

The brand-family grouping queued as the plan §5 action item is still worth doing, but as gate
hygiene: the field is not a muxer signal on non-ISOBMFF flavors.

## Tooling finding — parser severity prose is directionally wrong

`ffm8_report.py`'s `Severity Details` inverts direction on all 6 **A** rows: it prints
*"VMAF quality regression"* where our output is 9–17 points **better** than prod. Its own token is
correct (`BAD/SF-GD/2nd+` — `2nd+` = second operand better); only the prose inverts. Same class on
**B**: *"Small quality impact 206->192 kbps"* where VMAF is flat.

**8 of 15 rows carry a misleading severity string.** This is the concrete instance of the
undirected-gate problem: the engine gate is a *parity* test on a score gap, so ff8/ours being
better trips it identically to being worse. Any regression model built on top must extract sign
separately — a gate trip is not the regression predicate.

## Open items

1. **The 4 X = CS8 `INC` rows (s10, s48–s50)** — not in `report_ff6.csv` (no RESULT produced).
   - **s10 — closed, CC3 `DLTAS`** (2026-09-01). It did not hang: `assetPeer::retrieveById` returned
     null on the DELETED prod asset, the harness fell back to hardcoded flavor **487061**, then died
     `PHP Fatal … getPartnerId() on null in KDLWrap.php:50` after 0.12 s, no ffmpeg. An INCOMPLETE row
     can be a hard crash. The roll-up's "S3-presigned source `1_njjwa8zh`" attribution is wrong.
   - **s48–s50 — still no cause, and the roll-up label is refuted** (2026-09-02). "Malformed source,
     hung at scan-type" cannot be right: these three assets have **no `convert_ff6_*.conv.log` at
     all** on `TestBench.11`, while the same entry's other five assets each wrote one and PASSed
     inside 10:56–10:58 on 2026-06-17. The source is convertible; the S3-fetch-hang hypothesis is
     also out. Open question: whether those three sessions ran at all
     (`docs/ff8tests_inquiry_method.md` §5b).
2. ~~**Confirm A**~~ — **done 2026-08-30**: all six root-caused to CC1 `DRSRC` from prod's own
   `.conv.log` per row. See §A above.
3. ~~**Confirm D**~~ — **done 2026-09-02**: CC4 `PRMOL`, conversion profile 13627093's
   `overloadParams` never merged. Neither candidate cause survived. See §D above.
4. **Fix `findings.md`** — its headline says "17 of the 18 failures are pre-existing"; the table,
   the following paragraph, and the CSV all give **15**. Its A–E list also double-counts s34
   (16 entries, 15 unique).

## Remote access, verified 2026-08-27

Reachable over plain HTTP from WSL, no VPN or remote shell:

```
http://ny-www.kaltura.com/content/shared/tmp/qualityTest/TestBench.11/ff8tests/convert/setX/
```
- `compare_convert_ff6_<session>.log` ≈ 855 KB · `compare_convert_ff8_…` ≈ 859 KB ·
  `compare_convert_ff6_vs_convert_ff8_…` ≈ 674 KB
- `convert_ff6_<session>.conv.log` ≈ 241 KB (the plain `.log` is 0 B)
- `compare_ff6.res` exists, 25 KB
- **No directory index** (200, empty body) — names must be built from `results.csv` (entry+asset).
- MobaXterm's `RemoteFiles/` cache is currently empty; `/tmp/setX/` is gone.
