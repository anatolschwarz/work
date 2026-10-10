# Handoff — 2026-09-12 (session b) — Claude Code (Opus 5)

Supersedes `_handoff_2026-09-12_claude.md` as the resume entry point. That file stays for its §1
(v1's first real output at `limit 1000` — 1859 rows / 866 entries, one source per entry, zero
duplicate output assets, `engine` 92×1727 / 2×132), §3 (the path findings: blob dest path ==
`file_sync` path byte-for-byte incl. the doubled slash; the `_import`-form rows; the `1_586agcsp`
CC2 pair) and §4 (the coedit `bash ` prefix rule). `_handoff_2026-09-11b_claude.md` stays for the
verified entry/asset/BatchJob enums and the permission-scope correction;
`_handoff_2026-09-11_claude.md` for the driver-selection decision. Read those there; do not
re-derive.

**The decision now on the table:** the 9 entries v1 drops at `limit 100` are named but the failing
join stage is not. The `left join` diagnostic and the two extra probe columns are drafted, not
written.

---

## What shipped this session

### 1. The driver probe — added to the anchor, exported, ran

New block at the top of `_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh`: the entry driver alone,
`where` clause and `limit` copied verbatim from v1's derived table so it hits the same plan.
Emits `p_entry, p_partner, p_updated`, then `exit`. v1 below untouched.

Anchor 4342 → **5029 B**. Coedit pair in sync. **External path changed** —
`Downloads/MobaXterm/RemoteFiles/**67910_2_0**/qqq_ffm8.sh` (was `67790_4_0`); rebound this session.

The user removed the `exit` on the remote, so **one run produced both** the probe and v1 output into
the same `qqq.res`.

### 2. `limit 100` runs — the query is deterministic, not a sample

Three runs read this session, all clean, no `ERROR`:

| run | time (EDT) | size | rows | entries | wall |
|---|---|---|---|---|---|
| A | Sep 12 01:20:34 | 519,824 B | 205 | 91 | 0.143 s |
| B | Sep 12 01:31:18 | 519,824 B | 205 | 91 | 0.083 s |
| probe+v1 | Sep 12 01:46:10 | 523,897 B | 100 probe / 205 v1 | 100 / 91 | 0.058 s / 0.290 s |

**A and B are byte-identical** — same 205 rows, same order, same content. Expected: `limit 100`
with no `rand()` and no `order by` on a stable table and plan is deterministic. It returns the same
91 entries every time. **Not a sample of anything.**

v1's internals at this scale match the `limit 1000` run: 205 distinct output assets (**zero
duplicates**), 91 distinct source assets (**one source per entry**), `engine` = 92 CHUNKED_FFMPEG
×191 / 2 FFMPEG ×14 (93% chunked), flavor mix 195/205 stock 487xxx, 66/205 `_import`-form.

### 3. The 9 dropped entries — named

Probe 100 entries vs v1 91. **Zero entries in v1 that are not in the probe**, so the driver set is
identical and the 9 are dropped by v1's joins, not by the driver.

| entry | partner | updated |
|---|---|---|
| `1_e9s6lyoj` | 2300331 | 2026-09-06 00:00:11 |
| `1_0o7vsuhy` | 670542 | 2026-09-06 00:00:14 |
| `1_fq4cof26` | 670542 | 2026-09-06 00:00:14 |
| `1_usm79fop` | 670542 | 2026-09-06 00:00:15 |
| `1_hmllvkxc` | 2159741 | 2026-09-06 00:00:37 |
| `1_rybuvf9v` | 2370711 | 2026-09-06 00:00:43 |
| `1_q55zzemr` | 1432812 | 2026-09-06 00:01:30 |
| `1_xj982u5y` | 601682 | 2026-09-06 00:01:41 |
| `1_mqjc9khm` | 5938552 | 2026-09-06 00:01:53 |

Three of the nine (`1_0o7vsuhy`, `1_fq4cof26`, `1_usm79fop`) share partner 670542 within 1 second —
likely one bulk ingest, so possibly one shared cause. Inferred, not checked.

**The user's call: these 9 are CC2.**

### 4. `1_e9s6lyoj` characterised via API — 1 of 9

Widget KS minted on **`https://www.kaltura.com`**; `ny-www.kaltura.com` **refuses**
`session->startWidgetSession` (`SERVICE_ACCESS_CONTROL_RESTRICTED`). The access-map row in
`CLAUDE.md` naming `ny-www` for widget KS is wrong for this action.

- `sourceType=35` = **CLIP** (`alpha/lib/enums/EntrySourceType.php:22`)
- **`rootEntryId = 1_mzpn8c6p`**, `replacementStatus=0`, `status=2 READY`, `type=1`, `mediaType=1`
- 1080×720, 250 s, `conversionProfileId=8828701`, `flavorParamsIds = 0,301991,487041,487061,487081`
- 6 assets, all present: `1_c0q2dpam` (params 0, isOriginal, qt/mov, ver 11), four READY renditions
  (`1_8axfx2lf` 487041, `1_55nmcrwj` 487061, `1_53ahzqlh` 487081, `1_ic0pw4zw` 301991), and
  `1_3u71xdhp` (487091) at **`status=4 NOT_APPLICABLE`**, 0×0
- Root entry `1_mzpn8c6p` is `sourceType=1 FILE`, same name / duration / dims / flavor ids

So the drop is **not** "no output asset" — assets exist and are READY.

`EntrySourceType` full enum, verified: 1 FILE, 2 WEBCAM, 5 URL, 6 SEARCH_PROVIDER, 29 AKAMAI_LIVE,
30 MANUAL_LIVE_STREAM, 31 AKAMAI_UNIVERSAL_LIVE (dep.), 32 LIVE_STREAM, 33 LIVE_CHANNEL,
34 RECORDED_LIVE, **35 CLIP**, 36 KALTURA_RECORDED_LIVE, 37 LECTURE_CAPTURE,
42 LIVE_STREAM_ONTEXTDATA_CAPTIONS.

### 5. Two column sources located (for the probe)

- **`sourceType` = the `entry.source` column, direct.** `getSourceType()`
  (`alpha/lib/model/entry.php:3686-3691`) returns `getSource()` verbatim; only search-provider
  values are remapped. No extraction needed.
- **`rootEntryId` is in `entry.custom_data`, not a column.** `setRootEntryId()` (`:2002`) does
  `putInCustomData("rootEntryId", $v)`; `getCustomDataRootEntryId()` (`:2418`) reads it back.
  Needs the same `substring_index` treatment as the job blobs. `getRootEntryId()` (`:2400`) returns
  **the entry's own id** when the key is absent — SQL will yield blank instead.

### 6. `entry` DOES have an `updated_at` index — standing watch-out retracted

The 0.083 s wall on a `limit 100` window query cannot be a scan. `alpha/config/schema.xml`'s `entry`
table (lines 171–274, 13 index blocks at 228–273) declares **no** `updated_at` index — but that is
the Propel schema, not the live DDL. **Production has indexes the schema file does not declare.**

The watch-out repeated in `_handoff_2026-09-11_claude.md`, `_handoff_2026-09-11b_claude.md` and
`_handoff_2026-09-12_claude.md` — *"`entry` has no `updated_at` index ⇒ the driver scans"* — is
**wrong**. Do not carry it forward. The `entry.modified_at`-is-not-a-row-mtime finding
(2 writers, `:253` and `:1687`) is unaffected and still stands.

Verified index lists from the schema file (declared, may be incomplete vs. production):
`file_sync` → `partner_id_object_id_object_type_index (partner_id, object_id, object_type)`,
`dc_status_index (dc, status)`, `linked_index (linked_id)`. `flavor_params_output` → **none
declared**.

---

## What's still in flight

- **Why v1 drops the 9 is unknown.** `qqq.res` holds survivors only. Candidate stages: no
  `job_type=10` row; blob missing `flavorAssetId` / `inputFileSyncLocalPath`; extracted `faSrc.id`
  has no `type=1` row; no `job_type=0` with `status=5`; output not `status=2`; no `file_sync` at
  `dc=2, status=2, object_sub_type=1` with non-null `file_path`; no `flavor_params_output` row.
- **The `left join` diagnostic is drafted, not written to the anchor.** Convert v1's comma-joins to
  `left join`s off the entry derived table. **Every join condition must move from `where` into that
  table's `on` clause** — anything referencing a left-joined table left in `where` re-filters after
  the join and cancels it. `where` then holds nothing; all 100 entries return, and the **first NULL
  column left-to-right names the failing stage**. Join order: `bjp` → `faSrc` → `bjc` → `faAst` →
  `fs` → `fo`.
- **`rootEntryId` + `sourceType` not added** to the probe. Adding columns to **v1** would not bring
  the 9 back — they are dropped by the joins; the probe has no joins, so the columns belong there.
- **8 of the 9 are unexamined.** Only `1_e9s6lyoj` was characterised. Whether all nine are clips —
  or CC2 in §0's replacement sense — is untested.
- **Nothing persisted.** `/tmp/kaltura-fetch/qqq.probe.res`, `qqq.runA.res`, `qqq.runB.res`,
  `entries.runA.txt` all die on reboot. The `limit 1000` run-3 `qqq.res` from the previous session
  **was already lost that way** — third loss.
- **Nothing committed.** Worktree `_zbale_/samples-query` (branch `fix/samples-query-script`, HEAD
  `2e96a0d`): `M ffmpeg-6to8/CLAUDE.md`, `M _handoff_2026-09-01.md`, `M _handoff_2026-09-02.md`,
  `M _handoff_2026-09-08_claude.md`, `M ffmpeg-6to8/qqq_ffm8.sh` — `+68 / −233` across 5 files,
  `qqq_ffm8.sh` alone −283/+… net. Main tree `work/`: `M ffmpeg-6to8/CLAUDE.md` + 15 untracked
  `ffmpeg-6to8/_*` files (this one included) + `CLI-RULES.md`, `mynotes.md` and their `.bak`s at
  `work/` root.
- **Carried, untouched this session:** original-query defects (a) `file_sync.linked_id` for LINK
  syncs and (b) dc1 as well as dc2; the 310 `_import` rows + 2 CC2 rows disposition; the 134 dropped
  entries at `limit 1000`; driver-selection reasoning not promoted to `docs/`; `rand()` still
  commented out.

## Where the work lives

| what | where |
|---|---|
| branch / worktree | `fix/samples-query-script` @ `/home/anatolschwartz/CodeRoot/_zbale_/samples-query` |
| coedit anchor | `_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh` — **5029 B**, probe + `exit` + v1 (21 cols) + original |
| coedit external | `/mnt/c/Users/anatol.schwartz/Downloads/MobaXterm/RemoteFiles/**67910_2_0**/qqq_ffm8.sh` — in sync |
| remote result file | `http://www.kaltura.com/content/shared/tmp/qqq.res` |
| local fetches | `/tmp/kaltura-fetch/{qqq.probe.res, qqq.runA.res, qqq.runB.res, entries.runA.txt}` — **die on reboot** |
| kaltura server 23.6.0 | `/home/anatolschwartz/CodeRoot/_zbale_/kaltura-server/` — reboot-proof |
| session permissions | `work/ffmpeg-6to8/.claude/settings.local.json` — git-ignored, 2 grep rules |

---

## Watch-outs

- **`| /path/to/file` is not a redirect.** Running `ff8tests/qqq_ffm8.sh 2>&1 | /web/content/shared/tmp/qqq.res`
  pipes into the *old result file as if it were a program*, and bash tries to execute its contents
  (`Fri: command not found`, `syntax error near unexpected token '|'`). The script was fine. Use
  `| tee <path>` or `> <path>`.
- **`entry` HAS an `updated_at` index in production** — see §6. The schema file's index list is
  incomplete; do not conclude "no index ⇒ scan" from `schema.xml`.
- **Widget KS: use `https://www.kaltura.com`, not `ny-www.kaltura.com`.** `ny-www` returns
  `SERVICE_ACCESS_CONTROL_RESTRICTED` for `session->startWidgetSession`.
- **`limit N` without `rand()`/`order by` is deterministic, not random.** Runs A and B proved it
  byte-for-byte. Every run returns the same 91 entries.
- **A `left join` diagnostic must not double as the production query.** It pins `entry` as the driver
  and carries every row through all six stages, losing the optimizer's early elimination. Estimated
  **~6% extra index seeks** at 1M output rows (0.09 × 488k × 4 ≈ 176k extra on ≈2.75M) —
  **Unverified, Confidence: Low**, no `EXPLAIN`, no run at scale.
- **v1 vs the source-driven original at 1M rows: no measurement exists.** Structurally v1 costs more
  per row — 2 `batch_job_sep` seeks + 2 leading-wildcard `like` on a longtext blob + 3 nested
  `substring_index` per emitted row, none of which the original has. The original instead does a
  `srcfs` `file_sync` lookup v1 skips. `rand()` defeats the index on both drivers, so both scan their
  window. **Unverified, Confidence: Low** — settling it needs `EXPLAIN` on both, or timed runs at
  `limit 10000`.
- **`1_e9s6lyoj` is a CLIP with a root entry, `replacementStatus=0`** — not §0's CC2 wording
  (assets link to a **temp** entry's files). Same "assets point at another entry's content" shape,
  different mechanism. n=1 of 9.
- **`_import` rows: `src_path` and `b_src_path` agree** on which rows are `_import`-form (66/205 at
  `limit 100`), so the two blob fields do not disagree about the group membership.
- Everything in `CLAUDE.md` §Traps still applies — `results.csv` diffs read **prod − ours**, the
  VMAF gate is **undirected**, `TestBench.11` returns **HTTP 200 with a 0-byte body** for missing
  paths.
- Process: **never `coedit export` without asking first**; **targeted edits only** on `qqq_ffm8.sh`;
  coedit needs the **`bash ` prefix** (`coedit.sh *`), `instruction-refresh-counter.sh` must have
  **no** prefix (`.sh:*`); `coedit status` is not an action — it is `list` / `compare`; `jq` absent —
  `python3 -c "import json…"`; `unzip` absent — `python3 -c "import zipfile…"`; `updated_at` for
  time conditions, `created_at` for printouts only; never cite a sample as bare `sN`;
  `_mynotes_*.md` are the user's — **skip entirely**.
- **MobaXterm session ids rotate** (`656628_2_0` → `67790_4_0` → **`67910_2_0`**): re-`coedit bind`
  each session.
- **There is no Grep tool in this session** — content search is Bash `grep` only. `python3 -c` and
  `cd … &&` compounds both prompt; absolute paths remove only the compound, not the `python3 -c`
  prompt.

## Open questions for me

1. **Write the `left join` diagnostic into the anchor?** It is the only way to name the failing stage
   per entry without a second counting query.
2. **Add `rootEntryId` + `sourceType` to the probe?** Both sources located (§5); `rootEntryId` needs
   a `substring_index` chain on `custom_data`.
3. **Check the other 8 dropped entries via the API** to test whether all nine share the clip shape?
4. **Persist the `/tmp` fetches?** ~1.5 MB total across the four files. Third reboot loss already
   happened.
5. **Commit?** `+68/−233` on `fix/samples-query-script`, and/or the 15 untracked record files in the
   main tree. Nothing is committed. (Push scope is `prom-resp-handoff` only; the user pushes.)
6. Carried, undecided: original-query defects (a) `linked_id` and (b) dc1+dc2; the 310 `_import` +
   2 CC2 rows disposition; the 134 dropped entries at `limit 1000`; where the driver-selection
   reasoning is promoted in `docs/`; whether to restore `rand()` before the full-steam phase.
