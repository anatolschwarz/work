# Handoff — 2026-09-09 (session b) — Claude Code (Opus 5)

Supersedes `_handoff_2026-09-09_claude.md` as the resume entry point. That file stays for its
§1 (the proven `batch_job_sep` join shape + the verbatim `kConvertJobData` blob), §2 (retention
measurement), §3 (route table) and §4 (permission allowlist). Read those there; do not re-derive.

**The decision now on the table:** the query restructure has a *shape* the user proposed and
Claude critiqued. Four of Claude's five objections were answered or withdrawn. What remains is
writing it.

---

## What shipped this session

### 1. CC1 confirmed on a real multi-source entry — the Med-confidence gap is closed

The previous handoff's watch-out said the provenance route was proven only on a *simple* entry
(`1_ti41hx62`, single `is_original`) and rated "resolves the CC1 ambiguity" at **Med**. That is now
**High**, observed.

**Q8 (new, a CC1 detector) works and shows CC1 is common, not rare.** Group `flavor_asset` by
`entry_id` where `type=1 and is_original=1`, `having count(*)>1`. Over a 2-hour `updated_at` window
it returned **20 entries, every one with `n_orig=2` and exactly 1 ready + 1 deleted** — the
promote-and-drop signature. Format-switch cases (deleted webm/mp42 original vs ready isom original):
`1_0088qffp`, `1_03kjylh5`, `1_043tl9bz`, `1_04fcl7dc`, `1_04knibme`, `1_04xn9ez7`, `1_036tbokz`,
`1_04gkokbq`, `1_05pzi6is`. No retention dependency — pure `flavor_asset`.

**Entry `1_0088qffp` fully characterised** (partner 958321, ingested 2026-09-09 12:55):

| asset | is_orig | params | status | ver | frmt/codec | WxH | created |
|---|---|---|---|---|---|---|---|
| `1_v9a5dvvw` | 1 | **0** | **3 DELETED** | 11 | webm / v_vp9 | 1920x1080 | 12:55:14 |
| `1_3a7hf72g` | 1 | 487091 | 2 | 1 | isom / avc1 | 1920x1080 | 12:57:44 |
| `1_mdr8quz5` | 0 | 487041 | 2 | 1 | isom / avc1 | 640x360 | 12:57:44 |

Job tree, single root `34543598173` (all partner 958321, dc 1, `bulk_job_id` NULL,
`batch_job_lock_id` NULL):

| job | type | object | ot | parent |
|---|---|---|---|---|
| 34543598173 | 10 CONVERT_PROFILE | `1_0088qffp` | 1 | — root |
| 34543598193 | 14 EXTRACT_MEDIA | `1_v9a5dvvw` | 4 | 598173 |
| 34543613983 | 0 CONVERT | `1_mdr8quz5` | 4 | 598193 |
| 34543614003 | 0 CONVERT | `1_3a7hf72g` | 4 | 598193 |
| 34543627033 | 11 POSTCONVERT | `1_mdr8quz5` | 4 | 613983 |
| 34543633393 | 11 POSTCONVERT | `1_3a7hf72g` | 4 | 614003 |
| 34543635913 | 11492 / sub 11602 | `1_0088qffp` | 1 | 633393 |

**Both CONVERT jobs name `assetId = 1_v9a5dvvw`** and
`actualFileSyncLocalPath = /nvp1-kalt-ovp-content/entry/flavors/qf/fp/1_0088qffp_1_v9a5dvvw_11.webm`.
So `1_3a7hf72g` is an **output of the webm** — the promotion — not a second source. That is the
disambiguation the route needed to demonstrate.

`1_mdr8quz5` has bj rows only under `1_0088qffp` (Q10, unconstrained by entry_id) ⇒ not CC2.

### 2. All 7 job blobs read (Q13) — three facts

| job | type | blob class | carries |
|---|---|---|---|
| 34543598173 | 10 | `kConvertProfileJobData` | 3 fields: `inputFileSyncLocalPath` = **`/web//content/r76v1/entry/data/3873/415/1_0088qffp_1_v9a5dvvw_11.webm`**, `flavorAssetId = 1_v9a5dvvw`, `extractMedia = b:1` |
| 34543598193 | 14 | `kExtractMediaJobData` | same `data/` path as `fileSyncLocalPath`; `fileSyncRemoteUrl` = the `/nvp1-kalt-ovp-content/entry/flavors/…` form; **`assetId` = N**; `flavorAssetId = 1_v9a5dvvw`; `mediaInfoId = 9817206503` |
| 34543627033 | 11 | `kPostConvertJobData` | src = its own output `…_1_mdr8quz5_1.mp4`; `flavorAssetId = 1_mdr8quz5`; `flavorParamsOutputId = 8776049233`; thumb h360 br365; **`assetId` = N** |
| 34543633393 | 11 | `kPostConvertJobData` | src = `…_1_3a7hf72g_1.mp4`; `flavorParamsOutputId = 8776049243`; thumb h1080 br2305; **`assetId` = N** |
| 34543635913 | 11492/11602 | `kEmailNotificationDispatchJobData` | **not a media job** — "entry ready" email, templateId 25271752, instance 498811 |

1. **Type 11492 = email notification plugin.** Irrelevant to provenance. Resolves the open id.
2. **Only `job_type=0` carries a populated `assetId`.** Types 14 and 11 have `srcFileSyncs` whose
   `assetId` is `N`; they identify their *subject* via `flavorAssetId`. Filtering `job_type=0`
   therefore loses no provenance.
3. **The ingest path exists in two storage forms.** Types 10/14 record the pre-import
   `/web//content/r76v1/entry/data/<3-4 digits>/<3 digits>/<entry>_<asset>_<ver>.<ext>`; type 0
   records the post-import `/nvp1-kalt-ovp-content/entry/flavors/<pp>/<qq>/…`. Same file, different
   stage. **CONVERT is the only blob with the flavors-form path.**

### 3. `conversionEngineType` enum read — the engine id is a `command_lines` selector

Verified `alpha/lib/enums/conversionEngineType.php`: 0 KALTURA_COM, 1 ON2, **2 FFMPEG**, 3 MENCODER,
4 ENCODING_COM, 5 EXPRESSION_ENCODER3, **92 CHUNKED_FFMPEG**, 98 FFMPEG_VP8, **99 FFMPEG_AUX**,
201 PDF2SWF, 202 PDF_CREATOR. Matches the user's "2, 92, 99".

**The engine id's purpose (user, corrective):** it selects *which* command line out of
`flavor_params_output.command_lines` prod actually executed, so the right one can be extracted and
handed to KDL. It is **not** a metadata field to report, and it is **not**
`flavor_params_output.engine_version` (Claude claimed that twice; wrong both times).

Verified in `alpha/config/schema.xml`: `<table name="flavor_params_output">` opens at **line 1372**;
inside it `conversion_engines varchar(1024)` at **1401**, `conversion_engines_extra_params` at
**1402**, `engine_version smallint` at **1409**. (Lines 1361/1362/1369 are the same three columns on
the preceding `flavor_params` table — don't confuse them.)

**`engineVersion` in the CONVERT blob was `N` on every row observed** — all 5 on `1_ti41hx62`, both
on `1_0088qffp`. So the blob is not a usable source for the engine id.

### 4. Query design — the user's proposed shape, and where it stands

Established first: **do not drive the sample selection from `batch_job_sep`** (user: "bj is a HUGE
table. i don't want to run random on such table"). Use `bj` only as an **index seek** on an
already-picked row — `object_index_id (object_id, object_type, id)` for asset-keyed lookups,
`entry_id_index_id (entry_id, id)` for entry-keyed. No `rand()` on `bj`.

**User's proposed chain:**

```
random entry
  ==> CONVERT_PROFILE bj  by entry_id     ==> source asset id + source path
      ==> faSrc  (w, h, …)
  ==> successful CONVERT bj by entry_id   ==> output asset id, output path, engine id
      ==> faAst  (w, h, …)
      ==> flavorParamsOutput by asset id  ==> command_lines
```

Claude's five objections and their disposition:

| # | objection | status |
|---|---|---|
| 1 | CONVERT_PROFILE's source path is the pre-import `data/` form, not the flavors form the harness needs | **open, narrowed.** User: derive the S3/flavors path from it, and use the CONVERT blob's path as *verification*. Claude's counter: CONVERT already holds the real path, so the derivation adds a step and a failure mode — use CONVERT primary, CONVERT_PROFILE as cross-check. Not settled. |
| 2 | Two entry_id lookups can cross-pair a source from one profile run with an output from another | **withdrawn.** User: "entry has only one convert profile." |
| 3 | "Successful CONVERT by entry" also returns the **promotion** — job 34543614003 produced `1_3a7hf72g`, `is_original=1`, and it succeeded. `status` does not separate it | **STILL OPEN.** Requires `faAst.is_original=0`. User's "success full Convert bj ==> access Convert bj" did not address it. |
| 4 | engine id isn't in the blob | **reframed** — see §3. Blob `engineVersion` is NULL; the value must come from `flavor_params_output`. |
| 5 | `rand()` on `entry` is a full scan of another huge table — date-window it first | not discussed. |

**Path partition rule** (already in CLAUDE.md, re-confirmed here): flavors path =
`entry/flavors/<last 4 chars of entry id, split 2/2>/<entry>_<asset>_<ver>.<ext>` — `1_0088qffp` →
`qf/fp`. This is what a `data/` → flavors derivation would rely on.

---

## What's still in flight

- **The restructured query is not written.** No fix proposal exists in the script or on disk. Only
  the shape above, plus objection 3 unresolved and objection 1 unsettled.
- **`qqq_ffm8.sh` (the coedit anchor) currently holds probe scaffolding only**, 15426 B:
  - Q0–Q6d, Q7/Q7b, Q8 — all **commented out** (`-- ` prefix). Q4 proven dead
    (`command_lines` = `__inFileName__` placeholders); Q5 demoted to fallback.
  - Q12, Q9, Q10, Q11, Q13 — **active**, the `1_0088qffp` inquiry block.
  - Header pins `ENTRY="'1_0088qffp'"` / `ASSET="'1_mdr8quz5'"`.
  - Part 2, below `exit` and the `# original` banner, is still **byte-identical to `ef6e531`**.
- **How `conversion_engines` pairs with `command_lines`** (order, delimiter) — **unverified**. Needed
  before the engine-id selector can be implemented.
- **Uncommitted.** Worktree `/home/anatolschwartz/CodeRoot/_zbale_/samples-query`, branch
  `fix/samples-query-script`, `git status --short`: `M ffmpeg-6to8/CLAUDE.md`,
  `M ffmpeg-6to8/_handoff_2026-09-01.md`, `M ffmpeg-6to8/_handoff_2026-09-02.md`,
  `M ffmpeg-6to8/_handoff_2026-09-08_claude.md`, `M ffmpeg-6to8/qqq_ffm8.sh`. Branch has 2 commits
  past `ef6e531`: `09171ca` (Q1–Q5 probe), `5a193a0` (handoffs 09-01/09-02/09-08).
  Main worktree `work/ffmpeg-6to8`: `M CLAUDE.md` + 11 untracked record files including
  `_probe_batch_job_sep_2026-09-09.res` and this file.

## Where the work lives

| what | where |
|---|---|
| branch / worktree | `fix/samples-query-script` @ `/home/anatolschwartz/CodeRoot/_zbale_/samples-query` |
| coedit anchor | `_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh` |
| coedit external | `/mnt/c/Users/anatol.schwartz/AppData/Local/Temp/Mxt211/RemoteFiles/133426_2_0/qqq_ffm8.sh` — **in-sync**, 15426 B |
| remote result file | `http://www.kaltura.com/content/shared/tmp/qqq.res` (remote runs `ff8tests/qqq_ffm8.sh \| tee` there) |
| local fetch | `/tmp/kaltura-fetch/qqq.res` — dies on reboot |
| kaltura server 23.6.0 | `/home/anatolschwartz/CodeRoot/_zbale_/kaltura-server/` — reboot-proof |

MobaXterm temp ids rotate (`67016_2_0` → `133426_2_0`, and the base moved from
`Downloads/MobaXterm/RemoteFiles/` to `AppData/Local/Temp/Mxt211/RemoteFiles/`): re-`coedit bind`
each session.

---

## Watch-outs

- **A SQL error kills the entire `mysql -e` batch.** `ERROR 1054 Unknown column
  'bj.execution_attempts'` aborted at line 166 in 0.011 s, so Q10–Q13 never ran and the truncated
  `.res` looked like a hang. `execution_attempts` is on **`batch_job_lock`**, not `batch_job_sep`;
  `batch_job_lock_id` is the column that exists. **Read the `.res` tail for `ERROR` before
  diagnosing anything as slow or stuck.** Claude asserted "still running / output buffering" across
  four turns with two fabricated mechanisms; both were wrong.
- The remote pipes through `tee`, so the fetched `.res` is **line-buffered and current** — what's
  there is what has printed. It is not a buffering artifact.
- **`batch_job_sep` index list** (verified, `schema.xml:533-610`): `entry_id_index_id (entry_id,id)`,
  `object_index_id (object_id,object_type,id)`, `status_job_type_index`,
  `created_at_job_type_status_index`, `partner_id_index`, `priority_index`, `bulk_job_id_index`,
  `root_job_id_index`, `parent_job_id_index`, `partner_type_index`, `partner_type_status_index`.
- **PHP private props serialize with NUL-delimited keys** (`\0Class\0prop`). `locate()`/`substr()`
  must match the **bare** name.
- **`flavor_asset.is_original=1` is not "the ingest".** On a CC1 entry two assets carry it; the
  promoted transcode has `flavor_params_id=487091` while the real ingest has **`0`**. `params=0` +
  `status=3` + highest `version` is the ingest fingerprint on the observed cases (n=1 entry read in
  full — **inferred**, not proven as a general rule).
- **`destFileSyncLocalPath` has a doubled slash** (`/nvp1-kalt-ovp-content//entry/flavors/…`) while
  `actualFileSyncLocalPath` does not. Any string comparison against a `file_sync`-derived path must
  normalise.
- Everything in `CLAUDE.md` §Traps still applies — `results.csv` diffs read **prod − ours**, the VMAF
  gate is **undirected**, `TestBench.11` returns **HTTP 200 with a 0-byte body** for missing paths.
- Process, reaffirmed hard this session: **never `coedit export` without asking first** (violated
  once, reverted); **targeted edits only** on `qqq_ffm8.sh`; `jq` absent — `python3 -c "import json…"`;
  `unzip` absent — `python3 -c "import zipfile…"`; **`updated_at` for time conditions, `created_at`
  for printouts only** (user instruction); never cite a sample as bare `sN`.

## Open questions for me

1. **Objection 3** — add `faAst.is_original=0` to the CONVERT-output pick, or is there a reason to
   keep the promotion in the sample set?
2. **Objection 1** — derive the flavors path from CONVERT_PROFILE's `data/` path and verify against
   CONVERT's, or take CONVERT's path as primary?
3. **`conversion_engines` ↔ `command_lines` pairing** — read it out of the KDL/`kBusinessPreConvertDL`
   source, or probe a row in the DB?
4. Carried forward, undecided: sample date window (accept ≤~90 days inside `bj` retention, or keep an
   out-of-retention tier on the `.conv.log` route); the three query defects — (a) follow
   `file_sync.linked_id` for LINK syncs, (b) return dc1 as well as dc2, (c) the duplicated
   `src.partner_id=srcfs.partner_id` + missing `fa.partner_id=fs.partner_id`; whether to commit
   anything; whether to fold the DB-structure findings into `docs/ff8tests_inquiry_method.md`.

---

## Walkthrough summary — 2026-09-10

1. **Retention clamp rejected** (2026-09-10). `START`/`FINISH` stay hardcoded as the user set them —
   they are the boundaries of interest. Out-of-bounds samples are dropped by design; losing them is
   accepted. The retention line of reasoning is dropped. This overrides open question 4 above and
   §2 of `_handoff_2026-09-09_claude.md` as a *design* input.
2. **Samples manifest located** — `ff8tests/data/small_test_uniq.csv` (~23 MB) and
   `testset_uniq_2026_01_01_2026_05_25.csv` (3.57 GB), `~`-delimited, 19 fields, header row. This is
   the output shape of `qqq_ffm8.sh`.
3. **Two rows read.** `cmd_lines` (field 8) = `a:3:{i:92;…i:2;…i:99;…}`; paths are
   `__inFileName__` / `__outFileName__` placeholders, trailing `;;;FS`. Within a row keys 92 and 2 are
   byte-identical; 99 drops `-crf 23` and raises `-max_muxing_queue_size` 1024 → 10240.
   Rows: `1_5njdzgms` / `1_5v79jg7s` (640x360, libx264 + libfdk_aac 64k) and
   `1_e5g0qx3c` / `1_ywyvqzg7` (360x360, `-an`).
4. **The `cmd_lines` array keys are `conversionEngineType` ids** — 2 FFMPEG, 92 CHUNKED_FFMPEG,
   99 FFMPEG_AUX. Written at `KDLWrap.php:540` (`$commandLines[$cdlTrnsId] = $transObj->_cmd`).
5. **`batch_job_sep.job_sub_type` carries that same engine id for `job_type=0`** (user's point,
   verified in source): `kJobsManager.php:588` `setJobSubType($dbCurrentConversionEngine)`, and
   `:581` `createChild(BatchJobType::CONVERT, $dbCurrentConversionEngine, $sameRoot)`. The value comes
   from `getNextConversionEngine()` (`:667`) — `reset(explode(',', conversion_engines))` when
   `engine_version` is falsy (`:678-680`), else the first operator's `id` (`:700`).
   **Consequence:** `job_sub_type` tells you which `command_lines` entry prod executed, i.e. which
   test convert flow to take — 92 ⇒ chunked (`KChunkedEncode`), 2 ⇒ plain single-process ffmpeg. This
   turns the CLAUDE.md "prod may run chunked while setX runs single-process" confound into a per-row
   selector. Resolves §3 / objection 4 and open question 3 above.
6. **This does not remove the `flavor_params_output` read** — `command_lines` lives there. It removes
   the need to *parse* `conversion_engines` to infer which engine ran. (A claim made earlier in the
   same session that the `flavor_params_output` read could be skipped was wrong.)
7. ~~**Open:**~~ **CLOSED 2026-09-11.** The `job_sub_type` values on the two `job_type=0` rows of
   `1_0088qffp` were selected by Q12/Q9/Q10 (anchor script lines 186/197/221) and so were present in
   the `.res` already run, but the §1 job table above did not transcribe the column, and
   `/tmp/kaltura-fetch/qqq.res` was gone (reboot). **Re-probed** — `qqq.res` refetched 2026-09-11
   (run 06:08:11 EDT, 9844 B, 0.067 s, no `ERROR`):

   | job | out_asset | `job_sub_type` |
   |---|---|---|
   | 34543613983 | `1_mdr8quz5` | **92** |
   | 34543614003 | `1_3a7hf72g` | **92** |

   **92 = CHUNKED_FFMPEG on both converts** — prod ran this entry chunked (`KChunkedEncode`), so the
   matching test flow is the chunked one, not plain single-process ffmpeg. Confirms item 5's
   `job_sub_type`-as-selector mechanism on real rows (first observation; source-verified before,
   never seen). All other rows carry `sub`=0 except the email job (11492 / sub 11602). Everything
   else in the `.res` matches §1–§2 as already recorded.

   **Consequence for the anchor script:** no probe question remains open — `qqq_ffm8.sh`'s Q0–Q13
   scaffolding is fully spent and can be cleaned back to Part 2.
