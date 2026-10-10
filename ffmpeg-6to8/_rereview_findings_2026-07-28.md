# Re-review findings — gate / scoring / verdict logic (2026-07-28)

Scratch artifact. Prompted by the frame-alignment error. Goal: re-derive the whole
gate/scoring/verdict path from source and find other glitches of the same kind
(wrong file, dead-vs-live code, wrong operand/direction, silent assumption).
No existing doc/memory/decision was modified.

## Files read (this pass, in full unless noted)
- test_ffmpeg8.php (driver, 645) — RESULT wrap, runCompare, compareUserCpu, line parse
- test_kdl_compare.php (compare lib, 701) — compareFiles gate, VMAF, shift detect
- KMediaQualityMeasurementUtils.php (477) — grade bands, DiffGrade, Compare, setup defaults
- run_test_ffmpeg8.sh (runner, 274) — the ACTUAL invocation params
- ffm8_report.py (our parser, 726)
- KFFMpegMediaParser.php (targeted: frameRate/DAR/rotation/scanType/container fields)
- test_kdl.php (240) — confirmed NOT a compare script
- grep trace of live-vs-dead VMAF/shift symbols
- coedit bindings

---

## A. What held up (verified against source)

- **The gate.** RESULT:Success!!! (driver) ⟺ inner RESULT:OK (compareFiles). RESULT:OK
  requires ALL of: anlys(f1↔f2) no diffs; SourceCompare ≠ BAD; no VMAF:BAD; no PSNR:BAD.
  CPU appended after $rv is fixed → non-gating.
  (test_kdl_compare.php:181-201; test_ffmpeg8.php:368-394)
- **Operands.** compareFiles(f1,f2,source,source): f1=`file`, f2=`file2`, source twice.
  vq1=source↔f1, vq2=source↔f2, anlys=f1↔f2. (compareFiles:58,96-104,135-138,181)
- **Three compares.** action=compareRenditions with sessionVals=null → operands come
  straight from -file/-file2/-source. compare_ff6/ff8: -file=prod asset, -file2=our encode.
  compare_ff6_vs_ff8: -file=ff6, -file2=ff8, -source=original.
  (test_ffmpeg8.php:190-207; run_test_ffmpeg8.sh:188-208)
- **anlys field map / tolerances.** videoBitRate 5%; fileSize/containerBitRate/audioBitRate
  20%; container/video/audioDuration 500ms; everything else exact. (compareFiles:61-88)
- **SourceCompare aggregate.** OK iff vq1 diff-string == vq2 diff-string (both differ from
  source identically, incl. both-null). NOT "both match source". (compareFiles:154-159)
- **VMAF grading.** bands EXEL≥93 / GOOD[85,93) / SUFF[70,85) / LOW[threshErr,70) /
  ERR[0,threshErr); threshErr height-dependent 26/32/38/44/50/60. DiffGrade on |Δ|:
  <3 GOOD, <6 OK, else both>93 SUFF else BAD. Winner `,+1st` / `;+2nd`; trailing
  `;LOW`/`;ERR` iff BOTH operands LOW/ERR. (Utils:386-466)
- **KFFMpegMediaParser normalization** (P1 anchors): videoFrameRate round(,3); videoDar
  eval UNROUNDED; videoRotation 6→8 CW→CCW transform incl. non-cardinal in `default`
  (((-1*rv)+360)%360); scanType default 0/progressive; containerId = raw major_brand
  (no norm); containerFormat = lookup-normalized. (KFFMpegMediaParser:348,362-417,418,203-206)
- **Parser SUFF collision** is a non-issue for OUR parser: it reads DiffGrade as VMAF
  group1 and class bands as group3/5 — positional, so verdict-SUFF and class-SUFF never
  conflate. (ffm8_report.py:298-304)

P1–P3 decisions and the gate model are intact.

---

## B. Corrections (glitches of the alignment kind)

### G1 — Frame alignment: wrong file AND wrong mechanism (twice).  [MAJOR]
The active VMAF+alignment path is entirely in **test_kdl_compare.php**:
`calcSampledVMAF → calcVMAFonInterval → detectShiftPSNR`.
- `KMediaQualityVmaf` / `evaluateFrameShift` / `executeShiftDetectCmdline` (the blackframe
  `blend=difference` method I described in P4) are **DEAD** — referenced only by the
  commented line test_kdl_compare.php:308. grep confirms no live caller.
- Real alignment = **detectShiftPSNR** (test_kdl_compare.php:563-583): scans rendition
  offset 0..<0.5s in 1-frame steps (frameDur=1/rendFPS), scores each by **PSNR-Y** on a
  2s window, keeps the max-PSNR offset. `detectScenecut` is hard-disabled (`return false;`
  at :535), so `detectShift` always returns false → the PSNR path is what runs.
- Applied as rendition `-ss (sampleStart+shift)` vs source `-ss sampleStart`
  (calcVMAFonInterval:452-454,479-483).
- Properties: one-directional (rendition lags source only), bounded ≤0.5s, frame-granular,
  PSNR-Y metric. Also normalizes in the VMAF cmd: source `transpose=1` if source has
  rotation, scale source→rend WxH if dims differ, rendition fps→source fps if differ
  (:457-470).
- **Both** my original ("alignment commented out") and last turn's "corrected" (blackframe)
  P4 statements described dead code. This is the correct one.

### G2 — VMAF sampling: subsample=5 is INERT; real sampling is 15 windows × 2s, mean-pooled.  [MAJOR]
- The live libvmaf command passes **no n_subsample** (test_kdl_compare.php:487/489).
  `vmafSubsample=5` (Utils:20) is a defined-but-unused default in this path (only the dead
  KMediaQualityVmaf would use it).
- Real sampling (calcSampledVMAF:392-433): samplesCount=**15** (hardcoded in the runner,
  run_test_ffmpeg8.sh:194/199/203/208), sampleInterval default **2s**, step=duration/15
  across the source duration; each window scored at **full frame rate** (every frame),
  then **mean-pooled** to one aggregate (3dp). Per-window scores discarded.
- So localization blindness ≠ "subsampled mean of the whole": it's 15 short spot-windows
  (~30s of content total) at full density, blind to regressions **between** windows.
  Different nuance than the P4 note.

### G3 — VMAF is opt-in, default OFF.  [MODERATE]
`run_compare_session` vmafOp defaults 0; VMAF runs only when a 4th arg is passed
(run_test_ffmpeg8.sh:133-142). Convert step is always `-vmaf 0`. So the dataset may mix
VMAF-on and VMAF-off compare logs; VMAF columns will be empty where it was off.

### G5 — `die` on ffmpeg error in VMAF/PSNR paths → session silently vanishes.  [MODERATE]
calcVMAFonInterval:497 and executePSNRonInterval:609 call `die` if ffmpeg returns nonzero.
That aborts the whole PHP process → **no RESULT line** for that session → it is simply
absent from the .res rollup, counted as neither pass nor fail. Coverage gap: missing
sessions must be reconciled against the manifest or they drop silently.

### G6 — duration='source' string coercion is PHP-version sensitive.  [LOW — Unverified, Confidence: Med]
With samplesCount=15, `-duration` is not passed, so duration stays the default `'source'`
(string) into calcSampledVMAF. `$step=round('source'/15)` and `if($duration==0)` (:404,417):
- PHP 7: `'source'==0` is TRUE → duration set to full source duration → works as intended.
- PHP 8: `'source'==0` is FALSE and `'source'` is non-numeric → step 0 / empty loop →
  returns null VMAF.
Given VMAF results exist, remote is almost certainly PHP 7.x. **Verify remote PHP version**
before trusting VMAF on any PHP-8 pod.

---

## C. Minor / our-layer (non-gating)

- **G4 (latent).** test_ffmpeg8.php:370 treats a null compareFiles return as PASS. Every
  compareFiles branch currently sets a string, so unreachable today — latent footgun only.
- **G7.** ffm8_report.py `assess_row_severity` uses absolute-quality bitrate bands
  (>1500/>500 kbps, abs-diff thresholds) — misaligned with the regression model (bitrate
  Δ should be surfaced as a signal, both directions). Also VMAF severity is masked when an
  earlier field-diff branch fires; `only_in_reportX` labels hardcode ff6/ff8 by arg order.
  Our layer, redesign already anticipated.
- **G8.** Parser assumes input = driver-level RESULT lines only. A broad `grep RESULT` that
  also captures inner KalturaLog `RESULT:OK`/`RESULT:BAD` lines (no `!!!session:`) yields
  empty/noise rows. Keep .res to `RESULT:Success!!!` / `RESULT:Failure!!!` lines.
- **G9.** Success/Failure string spacing is asymmetric: `Success!!! session:X` vs
  `Failure!!!session: X` (test_ffmpeg8.php:391 vs 394). Our parser tolerates both; any
  external rollup keyed on exact spacing must not.
- **G10 (Unverified — no local manifest).** Driver unpacks **13** positional ~-delimited
  fields (entryId, srcId, partnerId, updated_at, srcPath, assetId, assetPath, cmdLines,
  dur, 3×ignored, flavor); session=col1_col6, prod-ref=col7 (test_ffmpeg8.php:608-611).
  Memory says "19 cols" — reconcile against a real manifest row; raw CSV may carry extra
  trailing columns the driver ignores.

---

## D. Net effect on the walkthrough
- P1–P3: unaffected; verified.
- **P4: rewrite.** The alignment mechanism, the "subsample=5" claim, and the VMAF sampling
  shape were all wrong. Correct model: 15×2s windows, full-density per window, mean-pooled,
  PSNR-Y one-directional ≤0.5s alignment, VMAF opt-in. Gate treatment of VMAF (relative
  |Δ| verdict, VMAF:BAD only) is unchanged and correct for regression.
- Open verifications: remote PHP version (G6); a real manifest row (G10).

Model is sound enough to resume once P4 is restated with G1–G3.
