# ffmpeg-6to8 — project summary (written 2026-12-14, updated 2026-12-15)

Cold-start summary of the FFmpeg 6.0 → 8.1.1 **verification/regression TEST track**. Compiled from
the record files only; nothing was re-run. Every status claim carries a date and a source tag.

**Source tags** (all under `work/ffmpeg-6to8/` unless noted)

| tag | file |
|---|---|
| `CL` | `CLAUDE.md` — Status 2026-12-15 points here; the 2026-09-14 block under it is history |
| `H<date>` | `_handoff_<date>[_claude].md`, e.g. `H0915` = `_handoff_2026-09-15_claude.md` |
| `V2` | `docs/sample-extract-design-v2.md` |
| `SP` | `docs/sample-processing-design.md` |
| `PLAN` | `docs/ff8tests-analysis-plan.md` · `IM` = `docs/ff8tests_inquiry_method.md` (has §6a) |
| `F0830` / `RC0828` / `RR0728` | `_findings_2026-08-30.md` / `_rootcause_ff6_baseline_2026-08-28.md` / `_rereview_findings_2026-07-28.md` |
| `git` | `git log` of `work` (`main`) and of the worktree (`fix/samples-query-script`), read 2026-12-14 |
| `MEM` | memory `v2-4-1-7-e2e-done.md` (session key `-home-anatolschwartz-CodeRoot-work`) |

---

## 1. Goal & scope

- **What it must prove:** that FF8.1.1 output is acceptable versus production (FF6) output on
  real Kaltura conversions. Each sample = one `<entry>_<asset>` session, encoded with our FF6 and our
  FF8, then three compares: prod vs FF6 (baseline sanity), prod vs FF8 (**the migration answer**),
  FF6 vs FF8 (confounder-free 6→8 signal) [PLAN §1].
- **Gate** = parity, not quality floor: `RESULT:Success!!!` needs zero metadata diffs (f1 vs f2),
  SourceCompare ≠ BAD, no `VMAF:BAD`, no `PSNR:BAD`; CPU never gates [PLAN §4.1]. VMAF verdict is
  from the score gap (<3 GOOD, <6 OK, ≥6 & both >93 SUFF, else BAD) [PLAN §4.4].
- **Test track vs BUILD track:** this folder is the test track. The BUILD track
  (`build-ffmpeg.sh` + `dependencies8.json`) is remote-only and separate; do not conflate [CL]. FF8.1.1
  is built for x86_64 and aarch64 (Graviton 3+4) [CL Status 2026-09-14].
- **Ship verdict: none exists.** setX was the *testing-route calibration phase* (~50 samples): it
  calibrates the method, it does not qualify FF8. "Ship FF8" wording was retracted across the record on
  2026-09-12 [git `1fcb57a`; CL]. A verdict can only come from the full-steam test phase, which has not
  run [CL 2026-09-14; no later source says otherwise].

## 2. Planned phases (as designed)

1. **Research / risk** — generic 5-phase upgrade research plan (repo scan → prod command-line analysis
   → changelog research → risk assessment → verification plan) [`docs/ffmpeg_upgrade_research_plan.md`];
   output = `docs/ffmpeg_6.0_to_8.1_risk_matrix.md`, `docs/kaltura-ffmpeg-inventory.md`.
   How far it was executed: **Unverified** (not tracked in any handoff).
2. **setX — testing-route calibration** (done 2026-07-31) with methodology frozen 2026-07-30:
   compares/gate [PLAN §1, §4], per-set layout + `analyze_set.py` [PLAN §3], per-set E2E runbook
   (remote roll-up steps 1–3, local analysis steps 4–10) [PLAN §6].
3. **Fix sample selection** before scaling up (started 2026-09-08): setX's sample query
   (`qqq_ffm8.sh`) paired outputs with sources by `entry_id` only, producing CC1/CC2 [H0908].
   Route: v1 (provenance via `batch_job_sep`) → **V2 pipeline** [V2].
4. **V2 sample-extract pipeline** [V2]: §1 requirements R1–R14 (random, no re-draw, no temp table,
   up to 1M candidate entries, every entry accounted for, LINK-resolvable, route-tagged rows);
   §2 design (2.1 stages, 2.2 driver, 2.3 chunked generation, 2.4 drop recovery, 2.5 reporting,
   2.6 aggregation, 2.7 post-processing); §3 scripts (3.1 driver, 3.2 chunk, 3.3 recovery);
   §4 `samples_generate.py` (4.1 chunk loop, 4.2 post-processing, 4.3 reporting, 4.4 validation);
   Appendices A–C (scripts verbatim), D (`rca` contract), E (pending changes).
   **§1/§2 are the user's own text — not to be rewritten** [CL].
5. **Sample processing** — python replacement for `run_test_ffmpeg8.sh` over `test_ffmpeg8.php`:
   convert first (R11), then compare and extract-media-data [SP §1].
6. **Full-steam test phase** — sets of "up to a couple thousand samples" [PLAN header], run per the
   PLAN §6 runbook, results in `<SET>/results.csv` via `analyze_set.py` (unwritten) [PLAN §3].
   Not started [CL 2026-09-14]. What follows it (ship recommendation) is not specified in the sources.

## 3. Achieved (dated)

### 3.1 setX (calibration) — result reproduced twice, 2026-07-31 [CL]

- 50 planned / 46 executed. prod-vs-ff8 **28 PASS / 18 FAIL / 4 INCOMPLETE**; prod-vs-ff6
  31 / 15 / 4; ff6-vs-ff8 43 / 3 / 4 [RC0828 "Why these 15"].
- 15 of the 18 ff8 fails mirror prod-vs-ff6 (pre-existing, `ff6-vs-ff8 PASS` on all 15) [RC0828].
- Sole ff8-only divergence: s13/s14/s15, entry `1_hv3fszcl` (≥540p) — ff8 VMAF ~+6.3–6.7 **higher**
  than prod/ff6, tripping the undirected ≥6 gate: an improvement, not a regression [CL].
  **Asset ids for these three rows are not in any source read.**
- Observation (calibration only): no ff8-introduced quality regression among the rows covered [CL].
- Record hardening 2026-08-28 → 2026-09-02: of 19 failing rows (15 gate FAIL + 4 INCOMPLETE),
  **16 carry a cause**; 3 carry none [IM §0, §5b; H0901; H0902]. Symptom axis CS1–CS8 vs cause axis
  CC1–CC4; retired `V1`–`V7` ids map per IM §0.

| CC | cause | rows (entry / asset) |
|---|---|---|
| CC1 `DRSRC` | prod encoded the original ingest (flagged deleted, file still on storage); setX encoded the promoted source asset | s7 `1_lm9tt3i1`/`1_ydfppz93`, s9 `1_4zrzl3kc`/`1_rzgekf1y`, s24 `1_mmh33j0k`/`1_ecfq6gii`, s31 `1_93eh0hou`/`1_yr6kcqis`, s35 `1_lhonkj5m`/`1_8jib0qdk`, s37 `1_hucdzqzn`/`1_xvn7skmn` [F0830 F1]; s26 `1_cz6jl1xv`/`1_1bkueany`, s39 `1_bl8a8pjb`/`1_uvo6y0nx` (setX input inferred, Med) [H0901]; s29 `1_nd91nhu1`/`1_hu6ipvv2` [F0830 F3] |
| CC2 `REPL` | entry replaced; assets link to a temp entry's files | s32 `1_vyweb25p`/`1_a1489tra`, s33 `1_vyweb25p`/`1_cmutj1hw`, s34 `1_vyweb25p`/`1_l1jti23n` [F0830 F4]; s40's entry `1_gc18dapy` too (→ `1_nbze5w4c`) [IM §0] |
| CC3 `DLTAS` | prod asset row unretrievable → harness falls back to flavor 487061, then PHP fatal `KDLWrap.php:50` | s10 `1_mf0519c5`/`1_lc2lxd6h` [H0901] |
| CC4 `PRMOL` | conversion-profile `overloadParams` never merged (`test_ffmpeg8.php:493`) | s40 `1_gc18dapy`/`1_3du6nptx`, s41 `1_gc18dapy`/`1_fug3u5j1`, s42 `1_gc18dapy`/`1_40ymibaz` [H0901; IM §5] |
| none | closed as *not an ff8 question* (scope decision); no convert log exists for them | s48 `1_m35j8fvw`/`1_csxrbqmv`, s49 `1_m35j8fvw`/`1_9xkbyaxz`, s50 `1_m35j8fvw`/`1_hj85ibq6` [IM §5b] |

Source conflict: `CL`'s CC table lists CC2 = "s32, s33, s34, s40"; IM §0 lists CC2 rows as s32–s34
with "s40's entry too" and counts s40 under CC4. The 16-caused count only closes with IM's reading.

### 3.2 Sample-selection rebuild — v1 (2026-09-08 → 2026-09-12)

- 2026-09-08: original `qqq` defects named — `src.entry_id=fa.entry_id` pairing (= CC1/CC2),
  `src.status=2` and `srcfs.original=1` discard the true ingest, no `srcfs.dc` filter, duplicated
  partner predicate; `command_lines` holds `__inFileName__` placeholders, so it is not provenance [H0908].
- 2026-09-09: **`batch_job_sep` provenance proven** (CONVERT `job_type=0` blob carries source
  `assetId`, source/dest/log paths) on `1_ti41hx62`; retention then ~91 days (oldest row 2026-06-10,
  sliding) [H0909]. CC1 confirmed resolvable on multi-source entry `1_0088qffp` [H0909b].
- 2026-09-10: retention clamp **rejected** — START/FINISH stay hardcoded, out-of-window samples dropped
  by design; `batch_job_sep.job_sub_type` = engine id (92 CHUNKED_FFMPEG, 2 FFMPEG, 99 FFMPEG_AUX),
  i.e. which `command_lines` entry prod ran [H0909b walkthrough].
- 2026-09-11: **driver = entry** (not source, not output; reasoning + KAVA flavor-frequency evidence in
  H0911 §2); v1 written; `substring_index` blob extractor solved [H0911, H0911b].
- 2026-09-11/12: v1 ran clean: 1859 rows / 866 entries at `limit 1000`, one source per entry, zero
  duplicate outputs, engine 92 on ~93% [H0912]. 310 `_import`-form rows and 2 CC2-shape rows
  (`1_586agcsp`) surfaced [H0912].
- 2026-09-12: **CC1 closed against v1** — 20/20 CC1 entries return the file prod actually encoded;
  the old route returns the promoted asset on the 10 promoted ones [H0912c]. `faAst.version=fs.version`
  added, zero cost (1860/867) [H0912c].
- 2026-09-12: **133 dropped entries** (1000 − 867) named and characterised: all fail at
  `batch_job_sep` (settled, not to be re-probed); on the asset route 132/133 pass, sole drop
  `1_du3bzgf4` (`n_fo=0`) [H0912d].
- 2026-09-12: **LINK `file_sync` bug** root-caused: `file_type=2` has NULL `file_path`, real path at
  `linked_id`, `kFileSyncUtils::resolve()` recurses (`kFileSyncUtils.class.php:703-721`); one-hop fix
  took pathless 19 → 0 [H0912d].

### 3.3 V2 pipeline (2026-09-13 → 2026-09-21)

- 2026-09-13: V2 designed — driver runs once into an ids file, chunks inject literal id lists, so
  `rand()` cannot re-roll and no temp table is needed; retires the `faAlt` single-query route [H0913].
- 2026-09-13: `samples_driver.sh` (§3.1) and `samples_chunk.sh` (§3.2) built and run; 26-column
  contract = v1's 24 + c25 `route` + c26 `rca` [H0913b]. Harness boundary verified:
  `test_ffmpeg8.php -line` splits on `~`, maps cols 1–9 + 13, one row per invocation [H0913b].
- 2026-09-14: `bjc`→c5 swap (c5 `src_path` = `actualFileSyncLocalPath`, 100% S3; **not** a provenance
  claim); V2 drop set 133, 131 shared with v1 [H0914].
- 2026-09-15: `samples_recover.sh` (§3.3) redesigned: fully left-joined, every input id emits ≥1 row
  (R6), c26 `rca` names the first failing stage (`*_out_of_window` = legit filter-out vs `no_*` =
  wrong); c8 falls back to the root entry's command line via the LINK hop (clip case `1_100pmdlv`)
  [H0915; V2 App. D]. Commit `ae8a5ca`.
- 2026-09-15: first 10K run: bj route 6913 entries / 14758 rows, drops 3087 (30.9%); recovery made
  181 entries usable → 7094/10000 entries, 15286 samples [H0915].
- 2026-09-16: `rca` vs date window analysed; `deleted_at`-pulls-`updated_at` trap found [H0916].
  `recorded_live` (e.source=36) rca branch + **`rand()` restored** in the driver, commit `607bab8`;
  `recorded_live` verified in prod; **§3.3 declared done** [H0916b].
- 2026-09-17: `samples_generate.py` chunk loop (`70639a1`); **§4.1.7 end-to-end prod test declared
  DONE by the user, no output/counters recorded** [H0917; MEM]. §4.2.1–§4.2.5 + §4.2.7 dedup/cap
  implemented (`b9d140e`; 4.2.1–4.2.5 checked on 1860 real rows, dedup on synthetic rows only)
  [H0917b]. §4.3.1 joint report (run header + per-chunk blocks) committed `474ce77` [git].
- By 2026-09-17 17:01 EDT a **"pre2" 10K set** existed in `ff8tests/data/`
  (`entry_samples_pre2_rand_10K.ids`, `samples_joint_…`, `samples_final_…csv/.rep`) [H0918]. Measured
  2026-09-19: joint 21200 rows (17441 usable), 3602 ids still dropped, final 14775 rows of which
  3639 carry a non-empty `rca` [H0919; H0919b]. **No handoff records the pre2 run itself.**
- 2026-09-19: report + anomaly-set decisions taken; new V2 §4.2.6 "drop non-usable rows before dedup"
  written (not implemented) [H0919; H0919b].
- 2026-09-21: Appendix E (pending changes) added; §4.4.1 baseline comparison against
  `_probe_v1_verscond_2026-09-12.res` **removed** (target broken by layout change + swap) [git `2c631cc`].
- 2026-12-14 (this summary): Appendices B and C match `samples_chunk.sh` / `samples_recover.sh`
  byte-for-byte (diffed); Appendix A did **not** match `samples_driver.sh` (header echo, live `rand()`)
  — resynced 2026-12-15, now identical (diffed).

### 3.4 Sample processing — convert (2026-09-17/18)

- `SP` §1, §2.1 (convert 2.1.1–2.1.12), §3.1 written; `sample_processing.py` implemented, commit
  `548c4ee` (2026-09-18) [H0918; H0919].
- Prod run 2026-09-17 17:01 EDT: rows 1–10 of `samples_final_pre2_rand_10K.csv`, concurrency 10, into
  `ff8tests/convert/setY`: 78.6 s, **8 ok / 2 failed** — both entry `1_07qi48go` (assets `1_i7uletlf`,
  `1_11c4807q`), `rc=65280` (exit 255), 0.3 s, uninvestigated [H0918].

### 3.5 Record housekeeping

- 2026-10-08: `CL` status/inquiry-method commit `41e3653`; 2026-10-10: record files committed to
  `main` (`bfb817b`) and probe scripts to the branch (`49d7ab4`). Both branches level with `origin`
  as of the last fetch (not re-fetched) [git].
- 2026-12-15: branch merged into `main` (`a443f3b`, 15 files, all `ffmpeg-6to8/`; `CLAUDE.md` conflict
  resolved to main's) + `f1b6427` (09-08 handoff walkthrough summary restored); branch fast-forwarded
  to `main`; both pushed — `main`, branch, and both `origin` refs at `f1b6427` (fetched, verified).
- 2026-12-15: `results.csv`, `report_ff6.csv`, `findings.md` extracted from the Lenovo zip back into
  `Downloads/`; Appendix A resynced; R4 reworded (ids file = reproducibility root/scope); `CL` Status
  replaced by a pointer here.
- 2026-12-15 (uncommitted at handover): `samples_{driver,chunk,recover}.sh` got a two-route DB switch
  (SDM via `KALTURA_DB_PORT`, else `--defaults-extra-file=$SCRIPTS_FOLDER/kaltura_read_<region>.cnf
  -h$DB_SRV`, defaults from `my.dev.sh`); short runs pass on WSL and on pod `nvp1-backend-anatol-grav4-
  57dd6dd9d7-27lkp` (`/tmp/ff6to8_samples_test_20261215b/`). Appendices A–C resynced. The pod's
  `ff8tests/` copies are still the Sep-17 versions (not exported). S3 reachable from the pod via
  `s3tools.sh` (`tools/kaltura-access/README.md` §3).

## 4. Remaining work

Order follows the latest sources (H0920 → V2 App. E); items past A are not ordered by any source.

**A. Implement V2 Appendix E — "decided, not implemented"** (2026-09-21) [V2 App. E]
1. `samples_generate.py`: §4.2.6 drop rows with non-empty c26 `rca` before §4.2.7 dedup.
2. Report: per-chunk blocks → session totals (ids in, yielded, recovered, still dropped, malformed);
   drop `still_dropped_ids` and `rc`; keep `mysql_errors`; add timings and a malformed-row count.
3. Report histograms over joint / dropped / final: c3, c9 (bucketed), c11–c16, c20, c22, c25, c26, fps
   from c8 `-r`. One file; no window-population histogram.
4. Anomaly tests: c9 `==0` / `<3` / `>43200`; fps fractional tail; empty c8; skip c15 on audio-only,
   c16 on video-only. Rares: c13 only, threshold <1% of final (decided 2026-09-21).
5. Driver report (params, timestamp, id count, count==LIMIT, exit code, stderr errors, elapsed).
6. SQL: `copy_codec` rca in `samples_recover.sh`; NULL-safe `copy` filter in `samples_chunk.sh`; move
   the five date conditions from `on` into the `rca` case and drop the `exists()` subqueries.
7. Doc: write §4.3.2 (anomaly set), resync §4.3.1. (Resync Appendix A — done 2026-12-15.)
- Not carried into App. E from H0919 §5: check the 4-stage cascade order (item 6), measure
  rows-per-entry on prod after the date move (item 7, Unverified/Med), then decide whether
  `write_final` needs changing (item 8).

**B. Sample processing** [SP; H0918]: TEMP NOTE's 7 items; §3.1.8 run test not checked off (`-line`
byte-identity unverified); `rc` is raw waitpid status; `Popen`/`os.wait4` reap race (Unverified/Med);
the 2 `1_07qi48go` failures; compare (§2.2), extract-media (§2.3), §3.2/§3.3 unwritten.

**C. Full-steam test phase** [PLAN; CL]: run sets per PLAN §6; write `analyze_set.py`; PLAN §5 items
(containerId brand-family grouping, systematic-drift demo, audio CPU token); restate PLAN §4.4 per
RR0728 G1–G3 (VMAF = 15×2 s windows, PSNR-Y shift ≤0.5 s, VMAF opt-in); run `ffm8_report.py`'s 4 fixes
(C1/C3/H1/H3, 2026-06-21) against a real log for the first time; fix its inverted VMAF prose.

**D. Record hygiene** — the `CodeRoot/CLAUDE.md` registry row (Jul 31) is stale [H0917b; H0919b];
evidence files in `main` untracked (`_probe_*`, `_rca_*`, `drops_smp10K_*`, id lists)
[git status 2026-12-14]. (`CL` Status replaced 2026-12-15; the 09-01/09-02/09-08/12c/12d handoffs are
tracked on `main` since the 2026-12-15 merge.)

**E. setX loose ends** (record-hardening, not next per H0902): s39 `1_bl8a8pjb`/`1_uvo6y0nx` partner
id; setX-side `.conv.log` path; s48–s50 (`1_m35j8fvw`) — why 3 rows but no log; re-run the 4
INCOMPLETEs; regenerate empty `compare_ff6_ff8.res`; `1_hv3fszcl` gain vs threshold [CL].

**CL open threads (2026-09-14) — checked against later sources**

| thread | status |
|---|---|
| V2 §3.3.5 run test | superseded — recovery ran on the 133 (2026-09-15) and on 3087 drops; §3.3 done 2026-09-16 [H0915; H0916b] |
| `fa.partner_id=fs.partner_id` | closed — user: keep (2026-09-15) [H0915] |
| Appendix C TBD | closed — filled 2026-09-15; in sync with script (diffed 2026-12-14) |
| §3.5.2 anomaly set | now §4.3.2; content decided (App. E), doc text unwritten |
| §3.4 loop / §3.5–3.7 | loop written + e2e done (2026-09-17); aggregation folded into §4.2.1; reporting partly in code; validation = §4.4.1 identity only |
| §3.7.1 validation target | closed — comparison removed 2026-09-21 [git `2c631cc`] |
| restore `rand()` | done 2026-09-16 (`607bab8`); see §6 Q5 |
| rebind `samples_driver.sh` | rebound `395180_2_2` (2026-09-18) but read `[differ]`; staging dirs rotate — current state unknown |
| 2 drop-set differences | open — uninvestigated through H0918 |
| `1_du3bzgf4` | closed — recovery labels it `no_out_asset` (2026-09-15) [H0915] |
| v1 no LINK resolution | v1 superseded by V2; V2 does one hop, depth ≥2 still open |
| doubled drop rate | open — third point 30.9% [H0915]; H0919 retracted the causal/denominator framing |
| w1 (475 out-of-window rows), w2 (2 CC2 rows) | open; **origin not traceable in any handoff** — only in `CL` |
| 310 `_import` + 2 CC2 disposition | open; `_import` paths are not a defect (trap) [CL] |
| driver-selection reasoning → `docs/` | open since 2026-09-11 |
| persist `/tmp/kaltura-fetch/` | moot — `/tmp/kaltura-fetch/` and `/tmp/smp10k/` no longer exist (checked 2026-12-14) |
| commit `work/` + V2 files | mostly done (2026-09-15 … 2026-10-10); untracked evidence files remain in `main` |
| s39, setX `.conv.log`, s48–50, `ffm8_report.py`, INCOMPLETEs, `compare_ff6_ff8.res`, `1_hv3fszcl`, plan §4.4, `analyze_set.py`, Downloads scripts, build-ffmpeg edit | open; no later source touches them |

Other carried items: 4 `no_srcfs` rows untraced (H0915); H0916 vs H0916b contradiction on srctype-36
counts unresolved (H0916b); `_rca_*.ids/.pairs` hold the `updated_at` cut (no_src 61), not the
both-terms cut (1) (H0916); `probe_linked.sh` name no longer matches its content (H0916); malformed
`FINISH=2026-09-5` in the pre2 ids header (H0918); fold the 2026-09-02 DB-structure findings into IM
(H0902, carried to H0911b).

## 5. Known issues, hurdles, traps

**Traps that invert conclusions** [CL Traps unless noted]
- `results.csv` / `report_ff6.csv` diffs read **f1−f2 = prod − ours**.
- The VMAF gate is undirected: ours *better* trips it like worse. `ffm8_report.py` prose inverts VMAF
  direction on 8 of 15 rows; trust the token (`2nd+` = second operand better).
- `TestBench.11` returns **HTTP 200 with 0 bytes** for missing paths; the plain `.log` beside a
  `.conv.log` is 0 B.
- Prod runs chunked (`KChunkedEncode`) on ~93% of rows [H0912] while setX ran single-process.
- A CS label is not a cause; establish mechanisms per entry; an INCOMPLETE can be a crash (s10).
- `limit N` without `rand()` is deterministic, not a sample. `rand()` re-rolls if the driver is
  evaluated twice — V2 evaluates it once into a file.
- `_import`-form source paths are what prod encoded; do not "correct" them toward the asset row (= CC1).
- `actualFileSyncLocalPath` ≠ "what the encoder read" (retracted 2026-09-12).
- LINK `file_sync` has NULL `file_path`; V2 resolves **one** hop, `resolve()` recurses.
- Comma join → `left join` requires moving every condition into `on`; `group_concat(concat())` is NULL
  if either part is NULL.
- `schema.xml` is not the live DDL (`entry` does have an `updated_at` index in prod) [H0912b].
- A deleted asset's `deleted_at` is written into `updated_at`, dragging old content into the window;
  check `created_at` too [H0916].
- Row count ≠ sample count: samples = rows with empty c26 `rca` [V2 App. D].
- `write_final` has no `rca` filter: the pre2 final carries 3639 non-usable rows (pending §4.2.6) [H0919b].
- The `.rep` named `samples_final_*.rep` is the **joint** report [H0919].
- `samples_generate.py` opens `--joint` in append and chunk files in `"ab"` — re-runs duplicate rows;
  `samples_chunk.sh` is header-unaware (`#START…` line read as an id if run directly) [H0917b].
- c24 `repl_raw` extraction has zero real-data coverage (Unverified/Med) [H0917b].
- §4.2.7 dedup/cap is unseeded — two runs pick different rows [H0917b].

**Access constraints**
- No shell on the remote (`nvp1-arm4-gmmnq`); the user runs scripts and posts output under
  `/content/shared/tmp/`, fetched over plain HTTP [CL Instruments].
- Widget KS (no credentials) works only on `https://www.kaltura.com` [H0912b]; `flavorParams.get`,
  `conversionProfileAssetParams.list`, `flavorAsset.get` need a user-supplied admin KS [CL].
- Prod `.conv.log` / prod source: presigned S3 URL per object, user-supplied, 5-day expiry; no API
  serves convert logs [CL; H0901].
- `batch_job_sep` is periodically purged (~91 days on 2026-09-09) — samples outside retention drop by
  design [H0909; H0909b].
- Prod DB and backend pod reachable from WSL via StrongDM (`tools/kaltura-access/`), read-only
  (`data_team`: `SELECT ON kaltura.*`), verified 2026-12-15. The `samples_*.sh` scripts pick the
  route: SDM when `KALTURA_DB_PORT` is set, else `--defaults-extra-file=…/kaltura_read_<region>.cnf`
  (as `query_jobs.dev.sh`); both tested 2026-12-15 (WSL + pod `/tmp`). Was: no access [H0916b].
- `/tmp` is wiped on WSL reboot (evidence lost repeatedly) [CL]; kaltura-server 23.6.0 source is at
  `_zbale_/kaltura-server/` (reboot-proof) [H0908].
- Remote edits go only through `coedit export` (anything else arrives CRLF and bash fails); never export
  without asking; MobaXterm staging dirs rotate, rebind each session [H0913b; H0917b].
- `ff8tests/data/` is read-only for Claude; never write output there [H0916b; H0918].
- `git commit` needs explicit user approval; push scope is `prom-resp-handoff` only — the user pushes
  [H0917b; H0918; CL].
- **Downloads "foundation data":** `results.csv`, `report_ff6.csv`, `findings.md` extracted back into
  `Downloads/` from `Downloads/Lenovo-downloads-selected-2026-11-24.zip` (2026-12-15, sizes match).
  `samples_*_pre2_rand_10K.*` stay in the zip only (user: extract when needed); `server-West-23.6.0.zip`
  is already extracted at `_zbale_/kaltura-server/`. The zip is the only local copy of the pre2 files.

**Unresolved defects** — `rc` waitpid status and reap race in `sample_processing.py` [H0918];
one-hop LINK limit; `samples_driver.sh` header comment says `rand()`
is remarked but it is live [H0917b].

## 6. Open decisions awaiting the user

1. **"Non-standard" WxH (c17×c18):** frequency threshold vs aspect-ratio deviation [H0919b]. Conflict:
   App. E (2026-09-21) omits c17×c18 from histograms and thresholds c13 only; IM §6a (written the same
   day) says WxH is still to be covered, definition open. User handles it together with App. E
   (2026-12-15).
2. Whether to measure rows-per-entry on prod before implementing the date-condition move [H0919 Q1].
3. **Which sampling clause is meant to be live** — `rand()<$RATIO` or `order by rand()` [H0919 Q5].
   H0919 says the user uses `order by rand()`; the committed `samples_driver.sh` has `rand()<0.25` live
   and `order by rand()` commented. **Deferred (2026-12-15):** irrelevant during calibration; settle
   before the 1M operational run (memory `remind-rand-before-1m-run`).
4. **R4 "the run must be reproducible"** [V2 §1] vs unseeded `rand()` and unseeded §4.2.7 — H0919
   calls reproducibility the wrong frame (provenance only). **Closed 2026-12-15:** R4 reworded — the
   ids file is the reproducibility root/scope; later stages must cope with DB changes between runs.
5. `.err` deletion point vs reporting running last [H0917; H0917b] (deletion not implemented).
6. §2.1/§2.6 still name Aggregation as a stage; §4 folded it into §4.2.1 (user's text) [H0917].
7. Sample processing: `rc` raw vs `>>8`; fix the reap race or drop per-row cpu; investigate
   `1_07qi48go` now or defer; which TEMP NOTE items to promote next [H0918].
8. Investigate or leave: 2 drop-set differences, 4 `no_srcfs` rows, the drop-rate spread [H0915; H0918].
9. Regenerate `_rca_*` on the both-terms rule or keep; rename `probe_linked.sh`; keep `.lst` files
   [H0915; H0916].
10. w1 (475 out-of-window rows) and w2 (2 CC2 rows, deferred to conversion/comparison) [CL].
11. Disposition of the 310 `_import` + 2 CC2 rows; where the driver-selection reasoning lives in `docs/`
    [CL; H0911].
12. Whether the `1_hv3fszcl` ≥540p gain warrants a baseline/threshold change [CL].
13. Commit/persist the untracked evidence files in `main`.

H0920 §2 records "Open — blocking: none" (2026-09-20).

## 7. Where to resume

1. **`V2` Appendix E** — the live pending-change list (`_handoff_2026-09-20_claude.md` is a stub that
   points there). Then `_handoff_2026-09-19b_claude.md` → `_handoff_2026-09-19_claude.md` (report /
   anomaly decisions, measured pre2 data) → `_handoff_2026-09-18_claude.md` (sample processing).
2. **Work on the branch:** worktree `/home/anatolschwartz/CodeRoot/_zbale_/samples-query`, branch
   `fix/samples-query-script` — exists only to keep ffmpeg-6to8 work apart from the rest of `work/`.
3. **Branch and `main` are level** at `f1b6427` (2026-12-15): code, V2/SP docs and all handoffs on both.
   `CL`'s 2026-09-14 status block uses the old §3.x numbering (now §4.x).

## 8. File map

**Worktree `_zbale_/samples-query/ffmpeg-6to8/` (branch `fix/samples-query-script`)**
- `samples_driver.sh` — V2 §3.1: entry-id driver, `rand()<0.25` live, `#START/FINISH` header line.
- `samples_chunk.sh` — V2 §3.2: bj-route chunk query, 26 cols, `route=bj`.
- `samples_recover.sh` — V2 §3.3: asset-route recovery, left-joined, c26 `rca`, one LINK hop.
- `samples_generate.py` — V2 §4: chunk loop, recovery, post-processing, joint/final CSV, joint `.rep`.
- `sample_processing.py` — SP §3.1: convert driver over `test_ffmpeg8.php`, worker pool.
- `qqq_ffm8.sh` — v1 (24 cols, `limit 1000`, `rand()` commented) above the frozen original query.
- `probes.sh`, `probe_linked.sh` — inquiry probes (2026-09-15/16); the latter is now the rca/window probe.
- `docs/sample-extract-design-v2.md` — V2 design (§1–§4, App. A–E). `docs/sample-processing-design.md` — SP.

**`main` — `work/ffmpeg-6to8/`**
- `CLAUDE.md` — project rules, traps, instruments, open threads (Status stale at 2026-09-14).
- `_handoff_2026-09-01.md` … `_handoff_2026-09-20_claude.md` — session handoffs (see §3 for content).
- `_inquiry_nobj_entries_2026-09-15.md` — test plan for the no-bj clip entry `1_100pmdlv`.
- `_findings_2026-08-30.md` — Findings 1–4 (CC-relabelled) + s48–50 closure.
- `_rootcause_ff6_baseline_2026-08-28.md` — the 15 baseline failures, corrected in place (read header).
- `_rereview_findings_2026-07-28.md` — G1–G10 re-review of the gate/VMAF model.
- `_probe_*.res/.err` — persisted probe outputs (09-09 bj blob, 09-12 v1 run / 133 stages, 09-14 V2
  chunk, 09-16 rca-vs-window).
- `_dropped133_ids_…`, `_dropsv2_133_ids_…`, `_driver1000_ids_…`, `drops_smp10K_*`, `_rca_*` — id lists.
- `docs/ff8tests-analysis-plan.md` — frozen methodology, scoring model, per-set runbook.
- `docs/ff8tests_inquiry_method.md` — per-sample failure walk, CS/CC scheme.
- `docs/ffmpeg_6.0_to_8.1_risk_matrix.md`, `ffmpeg_upgrade_research_plan.md`,
  `kaltura-ffmpeg-inventory.md`, `ffmpeg_stats_output.md` (frozen snapshot), 4→6 guide/matrix.
- `test_ffmpeg8.php`, `run_test_ffmpeg8.sh`, `ffm8_report.py`, `extract_ffmpeg_stats.py`,
  `ffmpeg8.sh`, `ffprobe8.sh` — local read-only copies; the remote `TestBench.11` copies are canonical.
- `_mynotes_*` — the user's private notes; not read for this summary.

**Remote** — `http://ny-www.kaltura.com/content/shared/tmp/qualityTest/TestBench.11/ff8tests/`:
`convert/setX/` (setX logs), `convert/setY/` (the 10-row convert trial), `data/` (manifests, pre1/pre2
ids and sample CSVs; read-only for Claude) [PLAN §2; H0916b; H0918].
