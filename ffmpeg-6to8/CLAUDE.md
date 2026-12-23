# ffmpeg-6to8

FFmpeg **6.0 → 8.1.1** upgrade for the media-encoding pipeline (Kaltura-based, AWS Graviton).

This folder is the project's **continuity layer** — curated docs + the root-cause record + status,
so the work can be resumed cold. The **test harness itself lives on the remote server**; its
sources are also fetchable over plain HTTP (see *Instruments*). Local copies are read-only.

Separate from the **BUILD track** (`build-ffmpeg.sh` + `dependencies8.json`, remote-only) — do not
conflate. The Jun-28 `magicyuv.c` work belongs to `_zbale_/ffmpeg6-cve-fix`, not here.

## Status — 2026-12-18

**Current state and where to resume: the latest `_handover_*_claude.md`** (currently
`_handover_2026-12-18_claude.md`, in this worktree `_zbale_/samples-processing`, branch
`samples-processing`). It supersedes the 2026-09-14 block below and *How to resume*.
Handover files (`_handover_*`, formerly `_handoff_*`) are not tracked in git — they live on disk only.
The extraction-phase handoffs are on disk in the old worktree `_zbale_/samples-query/ffmpeg-6to8/`
(detached HEAD, kept for reference — do not commit there).

In one line: V2 sample-extract pipeline built and run end-to-end on prod. **Operational test set,
until further notice:** `TestBench.11/ff8tests/data/samples_final_full_20261216.csv` (172678 rows,
driver `full` mode, window 2026-11-15…2026-12-15). 2026-12-18: design doc cleaned up (App. E folded
in and removed, Apps. A–C resynced, script header comments fixed). Next = the harness phase
(`run_test_ffmpeg8.sh`). No ship verdict exists.

## Status history — 2026-09-14 (superseded)

FFmpeg 8.1.1 built for **both arches** (x86_64 + aarch64 / Graviton 3+4). setX analysis complete.

**Current work = fixing sample selection before the full-steam test phase.** The sample-extract query
(`qqq_ffm8.sh`) is being rebuilt on `batch_job_sep` provenance instead of the `entry_id`-only pairing
that caused CC1/CC2. **Driver settled = entry** (not source, not output — reasoning in
`_handoff_2026-09-11_claude.md` §2). The `substring_index` blob extractor works in production on
every row.

**The V2 pipeline is designed (2026-09-13) — `docs/sample-extract-design-v2.md`.** It replaces the
single-query `faAlt` route as the answer to the `rand()` problem: the driver select runs **standalone
once**, writes entry ids to a **file**, and a script loops that file in 1K/10K chunks, injecting each
chunk's ids as a literal list into the driver position of a v1-derived template. Because the driver is
evaluated once and frozen, `rand()` cannot re-roll and **no temp table is needed**. Drops = chunk
input ids minus entry ids in the chunk CSV, recovered inside the same chunk by the fa/fs
(original-`qqq`) route with LINK resolution. Every row carries `route = bj | asset` + RCA flags.
Doc sections: §1 Requirements (R1–R14 + out-of-scope), §2 Design (2.1–2.7), §3 Implementation
actions (3.1–3.8), Appendices A/B/C. **§1 and §2 are the user's own text — do not rewrite them.**
Still TBD in the doc: **Appendix C** (drops processing query template) and **§3.5.2** (the anomaly
set). §2.7 Post-processing and Appendices A/B are filled.

**V2 stages 1, 2 and 2b are written; 1 and 2 have run against prod (2026-09-13b, 2026-09-14).** The
three scripts live in the branch worktree `_zbale_/samples-query/ffmpeg-6to8/` on
`fix/samples-query-script`, all **untracked**: `samples_driver.sh` (1688 B, §3.1 — ran, 1000 ids),
`samples_chunk.sh` (4116 B, §3.2 — ran, 1860 rows / 867 entries, 26 cols, `route=bj`),
`samples_recover.sh` (4746 B, §3.3 — **written, never run**). All three take
`START`/`FINISH` in qqq's own quoting form with defaults `2026-09-06`/`2026-09-11`; stdout is rows
only, all printouts to stderr. Column contract = 26: v1's 24 + `route` (c25) + `rca` (c26, one column,
appended last so cols 1–24 stay a comparable prefix).

**The `bjc`→c5 swap is done and verified in prod (2026-09-14).** In `samples_chunk.sh` the two
`batch_job_sep` blob extractors were **exchanged**: c5 `src_path` ← `bjc`/`actualFileSyncLocalPath`,
c21 `b_src_path` ← `bjp`/`inputFileSyncLocalPath`. Byte-neutral; the
`bjp.data like '%inputFileSyncLocalPath\";s:%'` guard stays in the `where` (still needed for
`faSrc.id`). Post-swap run: c5 **0** dc1 / 1860 nvp1, c21 **1548** dc1 / 312 nvp1 — exactly inverted;
c5==c21 on 312 rows. **So the planned dc1→S3 path transform in post-processing is no longer needed.**
**Not a provenance claim** — "actual = what the encoder read" stays retracted (12c §6). **v1
(`qqq_ffm8.sh`) was deliberately NOT swapped.** Detail: `_handoff_2026-09-14_claude.md` §1.

**V2's drop set at `limit 1000` = 133** (1000 driver ids − 867 yielded; yielded-not-in-driver = 0, so
the arithmetic closes). Against v1's 133: **131 shared**. v1-only `0_6m7hslp9`, `0_d2xyrrtw`; v2-only
`1_bxsau7qr`, `1_tofslosj`. **The 2 differences are uninvestigated.** Ids persisted as
`_dropsv2_133_ids_2026-09-14.txt`.

**CC1 IS DONE (2026-09-12c).** v1's provenance route returns the file prod actually fed to ffmpeg on
**20/20** CC1 entries. The old asset-row route returns the *promoted* asset's path on 10 of those 20 —
that is CC1, and v1 does not reproduce it. Method: the CC1 detector named 20 entries (all `n_orig=2`),
they were force-selected in v1's driver, and a second probe reproduced the old route
(`is_original=1 and status!=3` → `file_sync`) on the same 20 for comparison. The 10 `0_` ids (all
partner 1449362, `src_st=2`, no promotion) agree; the 10 `1_` ids (`src_st=3`) differ, and there the
probe's asset is byte-identical to v1's **output** asset. Both probes and the 20 forced ids have since
been removed from the anchor; the CC1 detector stays in the file, remarked. Detail + the walked
example (`1_0003rxdy`): `_handoff_2026-09-12c_claude.md` §1.

**`faAst.version = fs.version` added to v1** and verified two ways in the server source (write key =
`getVersionForSubType(1)` returning `getVersion()` verbatim; increment and sync-add gated by the same
`if($data->getDestFileSyncLocalPath())` in `kFlowHelper.php`). It costs nothing: `ast_ver|fs_ver` =
`1|1` on all 1860 rows.

**Latest v1 run — 2026-09-12 07:40:41 EDT: 1860 rows / 867 entries, 2.492 s, no ERROR, 24 columns**
(was 1859/866 before the version condition, so +1/+1 — nothing dropped). `engine` 92 × 1728 /
2 × 132. Persisted as `_probe_v1_verscond_2026-09-12.res`. v1's 24 columns are now the original's 19
+ `engine` + `b_src_path`, `srctype`, `root_raw`, `repl_raw`; `fo_astver` and `ast_ver|fs_ver` were
dropped from the **output** (the version condition stays in the `where`).

**Anchor is now stripped to v1 + the frozen original — 5465 B**, `limit 1000`, `rand()` still
commented, `bjc.job_sub_type<100` (the plugin-engine filter) in the `where`. All probes and the
`DROPPED` list are gone from the working tree; they survive in commit `c2b807a`. Uncommitted anchor
diff vs `c2b807a`: **+1/−84**.

**The 133 dropped entries at `limit 1000` are named and characterised (2026-09-12d).** The
`left join` diagnostic ran (25 cols, 1993 rows / 1000 entries; the 133 emit one row each with NULL
stage columns), named them, and was then **reverted** — v1 is back on inner joins, re-run at
**1860 rows / 867 entries, 0.408 s, 24 columns, no ERROR**. The ids are persisted as
`_dropped133_ids_2026-09-12.txt`. All 133 fail at
`batch_job_sep`; **that is settled and is not to be re-probed or re-stated as "the reason"**.
On the asset-row route — what would still drop them if the bj stages went away — **132 of 133 pass
every stage**: `n_fa1`, `n_fa1_rdy`, `n_fs`, `n_fs_path`, `fs_path` all non-zero/non-NULL. The only
asset-route drop is **`1_du3bzgf4`** (srctype 1) at `n_fo=0`. srctype spread: 66 × 1 FILE,
24 × 35 CLIP, 21 × 5 URL, 20 × 37 LECTURE_CAPTURE, 2 × NULL. `fs_upd_max` age vs 2026-09-06:
**112 > 4 months**, 4 at 1–4 months, 17 < 1 month. Per-entry table + the young-21 table:
`_handoff_2026-09-12d_claude.md` §3–§5; probe output `_probe_d133_linkresolved_2026-09-12.res`.

**LINK file_syncs must be resolved via `linked_id` (2026-09-12d).** A LINK sync (`file_type=2`)
carries a **NULL `file_path`**; the row at `linked_id` holds the real one —
`kFileSyncUtils::resolve()` follows it **by PK, recursively**
(`kFileSyncUtils.class.php:703-721`). The drop-reason probe did **one** hop
(`left join … on fsl.id=fs.linked_id` + `coalesce`), which took `n_fs_path=0` from 19 to **0**.
**v1 still has no LINK resolution** and keeps `!isnull(fs.file_path)` directly; V2's recovery script
`samples_recover.sh` carries the hop on both the src and the out side.

Confirmed by the runs: **one source per entry** (867/867 and 91/91, no multi-CONVERT_PROFILE),
**zero duplicate output assets** (objection 3's predicted promotion duplication did not occur).
**`limit N` without `rand()` is deterministic** — two consecutive runs came back byte-identical.

**No ship verdict exists.** setX was the **testing-route calibration phase** (~50 samples) — it
calibrates the method, it does not qualify FF8. Its result (reproduced twice, 2026-07-31): setX
surfaced **no ff8-introduced quality regression among the rows it covered**. That is a
calibration-phase observation only; the full-steam test phase has not run.

- setX: 50 planned / 46 executed. prod-vs-ff8 **28 PASS / 18 FAIL / 4 INCOMPLETE**. 15 of the 18
  fails mirror prod-vs-ff6, i.e. pre-existing.
- Sole ff8-only divergence: s13/s14/s15 (`1_hv3fszcl` ≥540p) — ff8 VMAF ~**+6.3–6.7 higher** than
  prod/ff6, tripping the ≥6 diff gate. An improvement, not a regression (the gate is undirected —
  see *Traps*).
- Methodology frozen 2026-07-30 in `docs/ff8tests-analysis-plan.md`.

**Aug–Sep work = hardening the record, not reopening the verdict.** Of the 19 failing rows
(15 gate FAIL + 4 INCOMPLETE), **16 carry a cause**; s48/s49/s50 (`1_m35j8fvw`) carry none — they
were closed as *not an ff8 question*, a scope decision. Causes, two-axis scheme (CS = symptom,
CC = cause) defined in `docs/ff8tests_inquiry_method.md` §0:

| CC | abbr | cause | rows |
|---|---|---|---|
| CC1 | `DRSRC` | prod encoded the original ingest file (flagged deleted, still on storage); setX encoded the promoted source asset | s7, s9, s24, s26, s29, s31, s35, s37, s39 |
| CC2 | `REPL` | entry was replaced; assets are links to a temp entry's files | s32, s33, s34, s40 |
| CC3 | `DLTAS` | prod's asset row unretrievable → harness falls back to hardcoded flavor 487061, then PHP fatal | s10 |
| CC4 | `PRMOL` | conversion-profile `overloadParams` never merged; command uses bare flavorParams | s40, s41, s42 |

Retired ids `V1`–`V7` are cited in older text — see the `V→CC` map in the inquiry method §0.

## How to resume

1. **Read `docs/sample-extract-design-v2.md` first** — it is the active design. Then
   **`_handoff_2026-09-14_claude.md`** for the current state of the build: the `bjc`→c5 swap verified
   in prod, `samples_recover.sh` written (with its full non-equivalence list vs the original `qqq` and
   the restored date conditions), the V2 drop set, and the coedit dir rotation. Then
   **`_handoff_2026-09-13b_claude.md`** for §3.1/§3.2 as built and the **harness boundary** (
   `test_ffmpeg8.php` takes `-line` split on `~`, mapping cols 1–9 + 13 — V2's joint CSV is its input),
   and **`_handoff_2026-09-13_claude.md`** for the design decision record.
   Then **`_handoff_2026-09-12d_claude.md`** for the evidence base (the 133 dropped
   entries characterised per entry; the young-21 table; the LINK/`linked_id` bug root-caused in
   server source and fixed in the probe; v1 reverted to inner joins and committed as `3a69a1d`;
   eight retractions). Its §8 `rand()` conclusion — "only the single-query `faAlt` route remains" —
   is **superseded by V2's file-based driver**. Then
   `_handoff_2026-09-12c_claude.md` for CC1 closed against
   v1, 20/20, with the two-probe method and the per-entry table; the version condition verified and
   its zero cost; the 1860/867 run; `fo_astver` shown dead; `file_sync.flavor_asset_version` does not
   exist. It points back to `_handoff_2026-09-12b_claude.md` for the driver probe,
   the 9 dropped entries and `1_e9s6lyoj`'s characterisation, to `_handoff_2026-09-12_claude.md` for
   v1's three clean runs at `limit 1000` (1859 rows / 866 entries), the 21-column shape, the `_import`
   + CC2 path disagreements and the coedit-prefix correction, to `_handoff_2026-09-11b_claude.md` for
   the verified entry-table enums and the settings-scope correction, to
   `_handoff_2026-09-11_claude.md` for the driver-selection decision
   and the agreed v1 spec, to
   `_handoff_2026-09-09b_claude.md` for the CC1 confirmation + job blobs + objection table, to
   `_handoff_2026-09-09_claude.md` for the proven join shape + retention, to
   `_handoff_2026-09-08_claude.md` for the query review + walkthrough, and to
   `_handoff_2026-09-01.md` for the per-row closure table and access map.
2. Then `docs/ff8tests_inquiry_method.md` for method, `docs/ff8tests-analysis-plan.md` for the
   frozen scoring model.
3. Re-fetch working evidence if `/tmp` was wiped (see *Instruments*).
4. Update this Status + the handoff before stopping.

## The record — root-level files

- `_handoff_2026-09-14_claude.md` — **the current build state.** The `bjc`→c5 swap (before/after
  table, the dc1/nvp1 counts proving it inverted, why the `bjp` `like` guard stays, why v1 was not
  swapped); `samples_recover.sh` written with the three §3.3 decisions the user made (comma-list
  input, **don't join bj's**, fa/fs c5 with CC1 accepted) and **the original's five date conditions
  restored verbatim** after I had dropped them; the **13-item non-equivalence list vs the original
  `qqq`** with each item attributed spec/mine/consequence; the V2 drop set (133, 131 shared with v1);
  §2.7/§3.8 post-processing filled; the coedit table.
- `_probe_v2chunk_postswap_2026-09-14.res` — the post-swap V2 chunk run (4732102 B, 1861 lines =
  header + 1860 rows, 867 entries, 26 cols, `route=bj`) backing it.
- `_dropsv2_133_ids_2026-09-14.txt` — V2's 133 drop ids. `_driver1000_ids_2026-09-14.txt` — the 1000
  driver ids they were computed against.
- `_handoff_2026-09-13b_claude.md` — §3.1 and §3.2 built and run: the driver's stdout/stderr split
  (settled), the chunk script slicing the ids file itself with `sed -n` (**no per-chunk id files**),
  the 26-column contract, and **the harness boundary verified not inferred** — `test_ffmpeg8.php`
  `parseLine` L541–547 splits on `~` and maps cols 1–9 + 13; V2 selects, the harness executes one row.
  Also the **CRLF trap**: any route into the MobaXterm staging dir other than `coedit export` arrives
  with CRLF and bash dies at `syntax error near unexpected token '}'`.
- `_handoff_2026-09-13_claude.md` — the V2 design session: what the design retires (the single-query
  `faAlt` route, the temp table), drops as an exact set difference, and why every row carries `route`.
- `_handoff_2026-09-12d_claude.md` — **the evidence base for the current work.** The **133 dropped
  entries at
  `limit 1000`** named and characterised per entry (9-col drop-reason probe: 132 of 133 clean on the
  asset-row route, sole drop `1_du3bzgf4` at `n_fo=0`; srctype spread; `fs_upd_max` age buckets
  112 / 4 / 17); the **young-21 table** (20 of 21 srctype 35 CLIP, the 17 dated 2026-09-05/06 reach
  every path through a LINK, `n_bjc=0` on all 21, `1_rx8s4qz8`'s paths carry `1_vbrxg59b`); the
  **LINK/`linked_id` bug** root-caused via `kFileSyncUtils::resolve()` and fixed with a one-hop
  `coalesce` (19 → 0 pathless) with the one-hop-≠-recursion limit stated; v1 **reverted to inner
  joins** and committed as `3a69a1d`; eight retractions (notably `n_fs_path`-means-"no path",
  "branch B returns the 133", the `faAlt` fanout, the `fs.object_id` index claim, and
  "`rand()` forces materialization"). **§8 is superseded** — see the V2 doc.
- `_probe_d133_linkresolved_2026-09-12.res` — the 14:22 EDT drop-reason probe output (39597 B, 133
  rows, 9 cols, link-resolved) backing it.
- `_probe_stage133_2026-09-12.res` — the earlier stage probe over the same 133.
- `_dropped133_ids_2026-09-12.txt` — v1's 133 ids. (The anchor's live `DROPPED` list is gone; it
  survives in commit `c2b807a`.)
- `_handoff_2026-09-12c_claude.md` — retained for **CC1 closed against v1
  (20/20)**, with the two-probe method, the `0_`/`1_` split table, the 5 entries whose source path
  carries the deleted asset's id at `version=11`, and the walked `1_0003rxdy` example; the
  `faAst.version=fs.version` condition verified two ways with file:line and shown to cost nothing;
  the 2026-09-12 07:40 run (1860/867, 2.492 s, 24 cols); `fo.flavor_asset_version` shown to be dead
  weight (4 write sites, never updated, zero business-logic readers); `file_sync` has **no**
  `flavor_asset_version` column; the two CC1 items the user put out of scope; three retractions
  (`actualFileSyncLocalPath` = "what the encoder read", the setY source-path resolution, "10 of 20
  failed").
- `_probe_v1_verscond_2026-09-12.res` — the 2026-09-12 07:40 v1 output (4728123 B) backing it.
  **This was V2's validation baseline (§3.7.1) — the target is now broken; see Traps.**
- `_handoff_2026-09-12b_claude.md` — retained for the driver probe added to the anchor and exported;
  the `limit 100` runs and their determinism (A ≡ B byte-for-byte);
  **the 9 dropped entries named**, with the driver set proven identical to v1's; `1_e9s6lyoj`
  characterised via API (CLIP, `rootEntryId=1_mzpn8c6p`, 6 assets, one `NOT_APPLICABLE`); the two
  column sources (`sourceType` = `entry.source` column; `rootEntryId` = in `custom_data`) with
  file:line; the `left join` diagnostic drafted with the `on`-not-`where` rule; the `| file` vs
  `| tee` trap; the widget-KS host correction; the `entry`-has-no-`updated_at`-index retraction.
- `_handoff_2026-09-12_claude.md` — retained for v1's three clean runs and the
  first real output: 1859 rows / 866 entries, one source per entry, zero duplicate output assets,
  `engine` 92×1727 / 2×132; the two added columns (`b_src_path` = `actualFileSyncLocalPath`,
  `engine` = `bjc.job_sub_type`); the path findings (blob dest path == `file_sync` path byte-for-byte
  incl. the doubled slash; 310 `_import`-form rows with no asset id; 2 CC2 rows on `1_586agcsp`);
  the 134 unattributed dropped entries; coedit needs the **`bash ` prefix** and is already allowed
  globally.
- `_handoff_2026-09-11b_claude.md` — retained for the verified `entry.type` / `media_type` /
  `status` / `assetType` / `BatchJob` status enums and the permission-scope correction. v1 written
  into the anchor (4185 B, +38/−227) and exported; the `substring_index` asset-id / source-path extractor; the
  verified `entry.type` / `media_type` / `status` / `assetType` / `BatchJob` status enums; why `faSrc`
  carries no status filter; `limit 1000` without `rand()` is not a sample; `modified_at` is not a
  substitute for `updated_at` (its "`entry` has no `updated_at` index" claim is **retracted** —
  see `_handoff_2026-09-12b_claude.md` §6); **`work/.claude/settings.local.json` does not apply to
  sessions launched in `work/ffmpeg-6to8`** (no parent cascade) — new
  `work/ffmpeg-6to8/.claude/settings.local.json`, git-ignored.
- `_handoff_2026-09-11_claude.md` — retained for the **driver-selection decision**
  (entry vs source vs output) with the KAVA flavor-params frequency evidence behind it; the v1 query
  spec as agreed (chain, 3 index seeks, Sep 6–10, `limit 1000`, output byte-identical to the original
  19 columns); objections 1 and 3 resolved; probe scaffolding retired, anchor cleaned to 1923 B.
- `_handoff_2026-09-09b_claude.md` — CC1 detector + CC1 confirmed on `1_0088qffp`; all 7 job blobs
  read; `conversionEngineType` enum; the proposed query chain and the objection table.
  `job_sub_type`=92 (CHUNKED_FFMPEG) on both converts, closed 2026-09-11.
- `_handoff_2026-09-09_claude.md` — the proven `batch_job_sep` join shape + verbatim blob, retention
  measurement, route table, permission allowlist.
- `_probe_batch_job_sep_2026-09-09.res` — the probe output backing it (entry `1_ti41hx62`).
- `_handoff_2026-09-08_claude.md` — the query review (3-part answer + 4 candidate routes) and the
  8-point walkthrough summary. Still the reference for both.
- `_handoff_2026-09-01.md` — per-row closure table, access map, gotchas.
- `_findings_2026-08-30.md` — Findings 1–4 + the s48–50 section. CC-relabelled 2026-09-02.
- `_rootcause_ff6_baseline_2026-08-28.md` — the §A–§E baseline, **corrected in place** 2026-09-02
  (several original hypotheses retracted; read the header map first).
- `_rereview_findings_2026-07-28.md` — G1–G3 re-review of the plan.
- `_mynotes_*.md` (renamed from `_notes_*.md` on 2026-09-03; a stale `_notes_2026-09-01.md.bak`
  remains) — **the user's. Skip entirely.** Do not read, edit, or take an agenda from them.

## Curated docs — `docs/`

- `sample-extract-design-v2.md` — **the active design: the V2 sample-extract pipeline.** It now lives
  in the branch worktree, `_zbale_/samples-query/ffmpeg-6to8/docs/`, not here (12214 B, untracked).
  §1 Requirements (R1–R14 + out-of-scope), §2 Design (2.1 Stages, 2.2 Driver generation,
  2.3 Chunked samples generation, 2.4 Drop detection and recovery, 2.5 Reporting, 2.6 Aggregation,
  2.7 Post-processing), §3 Implementation actions (3.1 Driver, 3.2 Samples chunk generation,
  3.3 Recovery query, 3.4 Chunk loop, 3.5 Reporting, 3.6 Aggregation, 3.7 Validation,
  3.8 Post-processing), Appendices A (driver query, **filled** — `samples_driver.sh` verbatim) /
  B (chunk processing query template, **filled** — `samples_chunk.sh` verbatim) / C (drops processing
  query template, **still TBD** — `samples_recover.sh` belongs in it). **§1 and §2 are the user's own
  text — do not rewrite them.** §3 numbering is `N.N.N`, two-space indent, no bullet markers, no
  blank line between items, two trailing spaces per line.
- `ff8tests-analysis-plan.md` — frozen methodology + acceptance/scoring model (§4), per-set E2E
  runbook (§6)
- `ff8tests_inquiry_method.md` — the per-sample failure-walk method; destined to become a skill
- `ffmpeg_upgrade_research_plan.md`, `ffmpeg-4to6-migration-guide.md`
- `ffmpeg_6.0_to_8.1_risk_matrix.md` (the 6→8 matrix), `ffmpeg_4.4_to_6.0_risk_matrix.md`
- `kaltura-ffmpeg-inventory.md`
- `ffmpeg_stats_output.md` — **frozen snapshot** (live original regenerates in Downloads)

LLM-generated; newer versions tend to land in Downloads → **promote the keeper here**, replacing.

## Instruments — what actually works from here

| need | route |
|---|---|
| setX convert/compare logs | plain HTTP: `http://ny-www.kaltura.com/content/shared/tmp/qualityTest/TestBench.11/ff8tests/convert/setX/convert_ff6_<entry>_<asset>.conv.log` |
| harness + PHP sources | same server root, `TestBench.11/` |
| entry + asset rows | **widget KS, no credentials**, on **`https://www.kaltura.com`** (not `ny-www` — it returns `SERVICE_ACCESS_CONTROL_RESTRICTED` for this action): `session.startWidgetSession?widgetId=_<partnerId>&format=1` → `baseEntry.get`, `flavorAsset.getByEntryId` |
| `flavorParams.get`, `conversionProfileAssetParams.list`, `flavorAsset.get` | **admin KS** — user must supply |
| prod's `.conv.log` / prod's source | **presigned S3 URL, user-supplied**, per object. `nvp1-kalt-ovp-content`, path `entry/flavors/<pp>/<qq>/<entry>_<asset>_<ver>.<ext>.conv.log`. `X-Amz-Expires=432000` = 5 days |
| V2 run output | the user runs the script on the remote and posts it under `/content/shared/tmp/`, fetched over plain HTTP |
| re-run an INCOMPLETE row | no shell on `nvp1-arm4-gmmnq` — user runs `test_ffmpeg8.php -line …` |

- **No API action serves a convert log** (verified in server source 23.6.0). It is a file sync
  (`FileSyncObjectType::ASSET` subType 2); no `fileSync` service exists in `api_v3/services/`.
  An admin KS buys nothing here.
- **Path partition rule** (verified on 5 ids): `getPathFromId(entryId)` = **last 4 chars of the
  entry id, split 2/2** (`1_cz6jl1xv` → `l1/xv`). Highest-yield single check in the whole process.
- `/tmp/kaltura-fetch/` (logs, `test_ffmpeg8.php`) and `/tmp/kaltura-server/` (server source
  23.6.0) are **wiped on WSL reboot** — re-fetch.
- Remote harness files, still the server-side source of truth: `ffm8_report.py` (parser),
  `run_test_ffmpeg8.sh`, `test_ffmpeg8.php`, `test_kdl_compare.php`, `build-ffmpeg.sh`,
  `dependencies8.json` (FF8 wrappers → `/web/content/shared/bin/ffmpeg-8.1.1-{arm,x86}-bin/`).
  MobaXterm's local cache (`Downloads/MobaXterm/RemoteFiles/<session_id>/`) rotates — treat as
  neither complete nor stable. **Current coedit staging dirs: `132896_2_0` (`samples_chunk.sh`) and
  `132896_2_1` (`samples_recover.sh`)**, both in-sync. `samples_driver.sh` is still bound to the stale
  `1379420_2_0` — **external-missing, needs rebinding.** (Earlier dirs cited in older handoffs:
  `920634_2_0`, `67910_2_0`, `1379420_2_x`.)

## Traps — these invert conclusions

- `results.csv` / `report_ff6.csv` diff pairs read **f1−f2 = prod − ours**. Backwards flips
  every conclusion.
- The VMAF gate is an **undirected parity test** on the score gap: our output being *better*
  trips it identically to worse.
- `ffm8_report.py`'s `Severity Details` **prose inverts VMAF direction** on 8 of 15 rows. The
  token (`BAD` / `SF-GD` / `2nd+`) is correct; `2nd+` = second operand better. Extract the sign
  yourself.
- `TestBench.11` returns **HTTP 200 with a 0-byte body for missing paths** — 200 ≠ exists.
- The plain `.log` beside a `.conv.log` is 0 B. Always take `.conv.log`.
- Prod may run **chunked** (`KChunkedEncode`) while setX runs single-process ffmpeg — an
  independent confound on any byte-level comparison.
- A **CS label is not a cause**; one CS can map to several CCs.
- An **INCOMPLETE row can be a hard crash, not a hang** (s10 = PHP fatal at `KDLWrap.php:50`,
  0.12 s, no ffmpeg). Check the log tail before assuming a fetch stall. No log at all ⇒ the run
  may never have happened (s48–50).
- Establish the mechanism once per **entry**, not per row.
- `unzip` is absent in this WSL — use `python3 -c "import zipfile…"`.
- Never cite a sample as bare `sN` — always attach entry + asset id.
- **§3.7.1's validation target is broken, for two independent reasons.** V2's chunk output cannot be
  compared on cols 1–24 against `_probe_v1_verscond_2026-09-12.res`: (a) the baseline carries an older
  20–24 layout (`b_src_path, engine, 1, 1, 0`) while v1/chunk emit
  (`engine, b_src_path, srctype, root_raw, repl_raw`); (b) c5/c21 now differ **by the swap**. Cols
  1–19 do match. **Unresolved — the user's call.**
- **CRLF breaks the remote script.** Any route into the MobaXterm staging dir other than
  `coedit export` arrives with CRLF and bash dies with `syntax error near unexpected token '}'`.
  Signature: the external byte count exceeds the anchor by exactly the line count.
- **`alpha/config/schema.xml` is the Propel schema, not the live DDL.** Production carries indexes it
  does not declare — `entry` **has** an `updated_at` index despite the file listing none. Never
  conclude "no index ⇒ scan" from that file.
- **`| /path/to/file` is not a redirect.** `qqq_ffm8.sh 2>&1 | /web/…/qqq.res` pipes into the old
  result file *as a program* and bash executes its contents. Use `| tee <path>` or `> <path>`.
- **`limit N` without `rand()`/`order by` is deterministic** — the same N entries every run. It is
  not a sample.
- **A `_import`-form source path is not a defect.** `…/<entry>_import.<ext>` carries no asset id, so
  the path alone cannot confirm the blob's `flavorAssetId` — but it is the file prod encoded. Do not
  "correct" it toward the asset-row path; that path is the CC1 error.
- **`actualFileSyncLocalPath` ≠ "what the encoder read".** That reading was retracted (12c §6). What
  *is* measured: it is 100% nvp1/S3 on 1860/1860 rows. Use it as a path source, not as provenance.
- **`file_sync` has no `flavor_asset_version` column.** The only two in the schema are in
  `media_info` and `flavor_params_output`. Do not cite it.
- **A LINK `file_sync` (`file_type=2`) has a NULL `file_path`** — the row at `linked_id` carries the
  real path, and `kFileSyncUtils::resolve()` follows it **recursively by PK**
  (`kFileSyncUtils.class.php:703-721`). `!isnull(fs.file_path)` alone therefore reads a linked file
  as pathless. `file_type`: 1 FILE, 2 LINK, 3 URL, 4 CACHE. **V2 carries ONE hop; depth ≥2 still
  reads pathless.**
- **`group_concat(concat(a,b))` returns NULL for a row when *either* part is NULL**, and
  `group_concat` skips NULL elements entirely — so `coalesce()` is needed on `file_root` as well as
  `file_path`, not just the one you were chasing.
- **Converting a comma join to `left join` requires moving *every* condition on that table from
  `where` into its `on`.** Anything left in `where` re-filters after the join and cancels it.
- **`rand()` in the driver derived table re-rolls on every evaluation.** Any shape that writes the
  driver twice (`union all`, two passes) samples a *different* 1000 entries. V2 avoids this by
  evaluating the driver **once** into a file; a temp table would also work but is ruled out by the
  user.
- **The engine filter `bjc.job_sub_type<100`** excludes plugin engines that live in `dynamic_enum`
  (10031 FastStart, 10542 Mp4box). Core: 2 FFMPEG, 92 CHUNKED_FFMPEG, 98 FFMPEG_VP8, 99 FFMPEG_AUX.
- **Extracting rows from `_probe_v1_verscond_2026-09-12.res` needs `awk -F'\t' 'NF==24'`** — line 1 is
  a date, and grepping ids alone produces a garbage diff.

## Working rules

- **Persist before stopping.** Everything in `/tmp` dies on reboot; two runs of evidence have
  already been lost that way. Copy anything worth citing into this folder.
- **All record files are currently untracked and uncommitted.**
- **Push scope is `prom-resp-handoff` only** — never `work/`, `tools/`, `home/`. The user pushes.
- **All CLAUDE.md edits in one move** — a single write, one approval, not a series of Edits.
- **Do not rewrite §1/§2 of `docs/sample-extract-design-v2.md`** — they are the user's own text.
- **`chmod +x` every new script** at creation.
- **`coedit` needs the `bash ` prefix and the binding *name*, not a path**; **never `coedit export`
  without asking**; use `coedit list` (there is no `status` action).
- **`instruction-refresh-counter.sh` needs `--mode tokens --threshold 50000 --show-status` plus ONE
  `--instruction-file` flag carrying a comma-separated list.** A bare call errors with
  `--mode must be turns or tokens`; without `--show-status` it prints nothing below threshold; a
  repeated `--instruction-file` flag overwrites (`instruction_file=$2`, line 83).
- **Targeted edits only** on `qqq_ffm8.sh`. Use `git -C <path>`, never `cd … && git`.
- **No AI attribution in commits.**

## Other files in Downloads (do NOT move or overwrite — foundation data)

`/mnt/c/Users/anatol.schwartz/Downloads`

- Roll-ups: `results.csv` (`n,entry,asset,WxH,dur,prod_v_ff6,prod_v_ff8,ff6_v_ff8,ff8_regression,category,detail`),
  `report_ff6.csv` (Result, Severity+details, VMAF, SourceCompare 1st/2nd, 13 `diff<field:…>` cols).
  `results.csv`'s CS8/category-X detail strings are **stale** — not ours to edit.
- Scripts (ours): `extract_ffmpeg_stats.py`, `KDLOperatorFfmpeg0_10.php`, `test_ffmpeg7.dev.php`
  — relationship to the remote harness **to confirm**.
- Data (read-only): `report_ff6.csv.orig`, `ffmpeg_stats_output.md` (live),
  `BuildNotes.ffmpeg-7.0 - setA_ff6_ff7.csv`
- Reference binaries: `ffmpeg-6.0-…amd64.tar.gz`, `ffmpeg-4.4-…amd64.tar.gz`,
  `ffmpeg-7.1-essentials_build.7z`
- MagicYUV test asset: `magicyuv_yuv422p.avi` (belongs to `ffmpeg6-cve-fix`)
- Lipsync media (parked, separate thread): `1_v9fjnlso_lipsync_596-608.mp4`,
  `1_v9fjnlso_1_qn2iwn07_src.mp4`, `1_v9fjnlso_1_9l1ayldb_540p.mp4`

## Open threads

- [ ] **Prod vs ff6 on setZ: explain every regression / advantage** (user, 2026-12-23). To handle when
      the setZ compare runs complete, and **before** the final ff6-vs-ff8 report. There should not be
      any; the user wants to understand why if there are. Check per differing row: same source file;
      regenerated command (`-kdl 2`) vs prod's; prod's ffmpeg version; chunking; a frame shift that
      skews VMAF (the harness only detects a late output, not an early one). If all match, convert
      again with ff6. CPU may differ with no real cause. Output: one line per row, its cause or
      "unexplained". Runs: new script on grav4 `/tmp/setZ_compare`; original script on amd (rows 1-50)
      and grav3 (rows 51-100) `/tmp/setZ_compare_old`.
- [x] *(closed 2026-12-18 — extraction phase closed)* **V2 §3.3.5 run test — not executed.** Inputs ready: `_dropsv2_133_ids_2026-09-14.txt`.
      Confirm 26 columns, `route=asset`, `engine`/`b_src_path` empty, count yielded vs still-dropped.
- [ ] **`fa.partner_id=fs.partner_id` in `samples_recover.sh`** — it is v1's form, but the original
      `qqq` has **no** partner condition between `fa` and `fs` (its duplicate sits on `src`/`srcfs`).
      Flagged, not fixed, **no user decision**.
- [x] *(closed 2026-12-18 — extraction phase closed)* **V2 Appendix C** — drops processing query template. Still TBD; `samples_recover.sh` goes in it.
- [x] *(closed 2026-12-18 — extraction phase closed)* **V2 §3.5.2 — the anomaly set to detect** is undefined.
- [x] *(closed 2026-12-18 — extraction phase closed)* **V2 §3.4 chunk loop** — settled to be **python3**, calling the bash scripts not `mysql`
      directly. Not written. Then §3.5 reporting, §3.6 aggregation, §3.7 validation.
- [x] *(closed 2026-12-18 — extraction phase closed)* **§3.7.1's validation target** — how to fix it (see Traps). The user's call.
- [x] *(closed 2026-12-18 — extraction phase closed)* **Restore `rand()`** — the target window is 1m, and `limit N` without it is not a sample. V2's
      file-based driver is the route (§3.1.2). Not written.
- [x] *(closed 2026-12-18 — extraction phase closed)* **Rebind `samples_driver.sh`** in coedit — external-missing on the stale `1379420_2_0`.
- [x] *(closed 2026-12-18 — extraction phase closed)* **The 2 drop-set differences** — `0_6m7hslp9`/`0_d2xyrrtw` (v1-only),
      `1_bxsau7qr`/`1_tofslosj` (v2-only). Uninvestigated.
- [x] *(closed 2026-12-18 — extraction phase closed)* **`1_du3bzgf4`** (`n_fo=0`, srctype 1) — the single asset-route drop among the 133,
      uninvestigated.
- [x] *(closed 2026-12-18 — extraction phase closed)* **v1 has no LINK resolution** (and no dc1 coverage) — original-query defects (a) and (b).
      V2's recovery script carries one `linked_id` hop; `resolve()` recurses and one hop does not.
- [x] *(closed 2026-12-18 — extraction phase closed)* **The doubled drop rate is unexplained** — 13.3% at `limit 1000` (133/1000) vs 25.7% at
      `limit 10000`. Never raised or investigated.
- [ ] **w1** — 475 out-of-window rows: the user will decide whether to keep them.
- [ ] **w2** — 2 CC2 rows: deferred by the user until conversion/comparison.
- [ ] The 310 `_import` + 2 CC2 rows disposition.
- [ ] Where the driver-selection reasoning gets promoted in `docs/`.
- [ ] **Persist the rest of `/tmp/kaltura-fetch/`** — `base19.txt` / `new19.txt` (4580365 B each),
      `d.ids`, `y.ids`, `drops.csv`. Also still unpersisted from earlier sessions: `qqq.res` (the
      10000-entry run, 36534752 B / 14362 lines), `qqq.lj.res`, `qqq.rev.res`. All die on reboot.
- [ ] **Commit the untracked `work/` record files** (nothing committed in `work/` since 2026-09-12)
      and the untracked V2 scripts + doc in `_zbale_/samples-query` on `fix/samples-query-script`
      (HEAD `c2b807a`, plus the anchor's uncommitted +1/−84).
- [ ] **s39 partner id** (entry `1_bl8a8pjb`) — blocks upgrading that row's setX input from
      inferred (Med) to probed. Prod's log carries no `partnerId`, so no widget KS can be minted.
- [ ] **setX-side `.conv.log` path on `TestBench.11`** — unknown; candidate paths all 200/0-byte.
- [ ] **s48/s49/s50 (`1_m35j8fvw`)** — 8 roll-up rows vs 5 convert logs. Why did three sessions
      produce a row but no log? The "malformed source / hung at scan-type" label is **retracted**.
- [ ] **`ffm8_report.py`** — the 4 fixes (`C1/C3/H1/H3`, applied 2026-06-21) have **never been run
      against a real log**. Also unresolved: were they saved back to the server? And the
      VMAF-direction prose bug above.
- [ ] Re-run the 4 INCOMPLETEs (s10 = CC3 crash, s48–50 = no log).
- [ ] Regenerate the empty `compare_ff6_ff8.res`.
- [ ] Decide whether the `1_hv3fszcl` ≥540p gain warrants a baseline/threshold change.
- [ ] Restate plan §4.4 per G1–G3 of `_rereview_findings_2026-07-28.md`.
- [ ] `analyze_set.py` (plan §3) still unwritten — setX was analysed ad hoc.
- [ ] Confirm the loose `Downloads` scripts/csv vs the remote harness — same layer or not.
- [ ] Confirm the purpose of the 2026-06-28 `build-ffmpeg.sh` edit (BUILD track).
- [ ] (Later) the lipsync media.

## Notes / chat log

<!-- Drop exported chats, decisions, and running notes below. -->
