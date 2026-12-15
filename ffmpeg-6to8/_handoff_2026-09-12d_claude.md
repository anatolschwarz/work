# Handoff 2026-09-12d — the 133 dropped entries characterised; LINK resolution added

Supersedes `_handoff_2026-09-12c_claude.md` as the resume entry point. That file stays for CC1
closed against v1 (20/20) and the `faAst.version=fs.version` verification.

## 1. v1 reverted to inner joins — the left-join variant was a diagnostic only

The `left join` diagnostic ran once (25 cols, 1993 rows / 1000 entries — 133 entries emitting one
row each with NULL stage columns), served its purpose, and was **reverted**. v1 is back on inner
(comma) joins with all conditions in `where`.

Re-run after the revert: **1860 rows / 867 entries, 0.408 s, 24 columns, no ERROR** — matches the
pre-left-join baseline.

**v1's 24 columns** = the original's 19, same order, same expressions, + `engine`
(`bjc.job_sub_type`, last operational col) + 4 inquiry-only: `b_src_path`
(`actualFileSyncLocalPath`), `srctype` (`e.source`), `root_raw`
(`custom_data` slice at `rootEntryId";`), `repl_raw` (slice at `replacementStatus";`).
`fo_astver` and `ast_ver|fs_ver` were dropped from the output; the version **condition** stays in
the `where`.

Committed: **`3a69a1d`** on `fix/samples-query-script` (worktree
`_zbale_/samples-query`), `ffmpeg-6to8/qqq_ffm8.sh` only, +96/−10. Not pushed.

## 2. The 133 dropped entries — named and proven

At `limit 1000`, v1 returns 867 entries; the driver returns 1000. The **133** difference is now a
live `DROPPED="…"` list at line 44 of the anchor, and it is **byte-identical** (as a set) to the
133 the left-join run named. Persisted as `_dropped133_ids_2026-09-12.txt`.

The 133 all fail at `batch_job_sep` — **taken as settled and not re-probed**. The user's standing
instruction: *"no-bj is NOT a reason. STOP LOOPING IT!"* Everything below is what happens on the
**asset-row route**, i.e. what would still drop them if the bj stages were removed.

## 3. Per-entry drop reason apart from the bj absence — measured

Probe in the anchor at line 105+ (LIVE, ends with `exit`). 9 columns, each an independent
correlated subquery off the entry, so no join fanout and no stage masks another:
`d_entry, d_srctype, n_fa1, n_fa1_rdy, n_fs, n_fs_path, n_fo, fs_upd_max, fs_path`.

Latest run **2026-09-12 14:22:41 EDT** — 39597 B, 0.104 s, 0 ERROR, 133 rows. Persisted as
`_probe_d133_linkresolved_2026-09-12.res`. The earlier pre-link-fix run (14:13, 33440 B) is
superseded.

**Result after the LINK fix — the asset-row route is clean for 132 of 133:**

| stage | entries failing |
|---|---|
| `n_fa1=0` (no type=1 asset) | 0 |
| `n_fa1_rdy=0` (none READY) | 0 |
| `n_fs=0` (no dc=2/status=2/sub_type=1 sync) | 0 |
| `n_fs_path=0` (no resolvable path) | **0** — was 19 before the fix |
| `n_fo=0` (no `flavor_params_output`) | **1** — `1_du3bzgf4`, srctype 1 |

srctype spread of the 133: **66 × 1 FILE, 24 × 35 CLIP, 21 × 5 URL, 20 × 37 LECTURE_CAPTURE,
2 × NULL**.

`n_fo < n_fa1_rdy` on **86** of the 133 (a READY asset with no params-output row is common; only
`n_fo=0` is a drop).

## 4. `fs_upd_max` age — the 4-month question answered

`fs_upd_max` = `max(file_sync.updated_at)` over the same asset set. 0 NULLs across the 133.
Measured against the window start 2026-09-06:

- **> 4 months old: 112**
- 1–4 months: 4
- < 1 month: 17

Range 2020-09-28 → 2026-09-06 across 43 distinct months; heaviest 2026-09 (17), 2025-09 (12),
2020-10 (9).

## 5. The 21 "young" entries (`fs_upd_max` ≥ 2026-05-08)

| entry | srctype | n_fa1 | rdy | n_fs | n_fs_path | n_fo | fs_upd_max | path owner entry | paths | via link |
|---|---|---|---|---|---|---|---|---|---|---|
| 1_myuw68c1 | 35 | 3 | 2 | 2 | 2 | 2 | 2026-05-29 08:57:01 | self | 2 | 0 |
| 1_m89ieapn | 35 | 3 | 2 | 2 | 2 | 2 | 2026-05-29 09:55:58 | self | 2 | 0 |
| 1_l7cukfz8 | 35 | 3 | 2 | 2 | 2 | 2 | 2026-05-29 10:44:20 | self | 2 | 0 |
| 1_rx8s4qz8 | 1 | 9 | 8 | 8 | 8 | 7 | 2026-06-05 08:11:40 | **1_vbrxg59b** | 8 | 0 |
| 1_ggqxt8qd | 35 | 6 | 4 | 4 | 4 | 3 | 2026-09-05 23:59:58 | 1_qs7enmqd | 4 | 4 |
| 1_e9s6lyoj | 35 | 6 | 5 | 5 | 5 | 4 | 2026-09-06 00:00:06 | 1_mzpn8c6p | 5 | 5 |
| 1_szf9wm3t | 35 | 2 | 1 | 1 | 1 | 1 | 2026-09-06 00:02:44 | 1_g6ws76gw | 1 | 1 |
| 1_yh72q00w | 35 | 2 | 2 | 2 | 2 | 2 | 2026-09-06 00:03:07 | 1_85pj3ve8 | 2 | 2 |
| 1_xvxmmw6p | 35 | 2 | 2 | 2 | 2 | 2 | 2026-09-06 00:03:52 | 1_6tle0fdu | 2 | 2 |
| 1_v4yvawmo | 35 | 6 | 6 | 6 | 6 | 5 | 2026-09-06 00:05:19 | 1_8srj5r0c | 6 | 6 |
| 1_100pmdlv | 35 | 2 | 2 | 2 | 2 | 2 | 2026-09-06 00:05:41 | 1_yj846n1j | 2 | 2 |
| 1_rskfk3x9 | 35 | 6 | 6 | 6 | 6 | 5 | 2026-09-06 00:06:18 | 1_yrxt0nyn | 6 | 6 |
| 1_mzbr9kne | 35 | 2 | 2 | 2 | 2 | 2 | 2026-09-06 00:07:14 | 1_y9o9m6xy | 2 | 2 |
| 1_jcuit59r | 35 | 7 | 6 | 6 | 6 | 5 | 2026-09-06 00:09:09 | 1_a2apm5wg | 6 | 6 |
| 1_5evw1rnh | 35 | 2 | 2 | 2 | 2 | 2 | 2026-09-06 00:12:46 | 1_1xeqm4wb | 2 | 2 |
| 1_xisqupn5 | 35 | 2 | 2 | 2 | 2 | 2 | 2026-09-06 00:12:47 | 1_ii16vyhs | 2 | 2 |
| 1_hie3xu9y | 35 | 2 | 2 | 2 | 2 | 2 | 2026-09-06 00:12:48 | 1_9krof1zr | 2 | 2 |
| 1_mtcszfhi | 35 | 4 | 3 | 3 | 3 | 2 | 2026-09-06 00:16:48 | 1_og4lfb5p | 3 | 3 |
| 1_lu6qusoh | 35 | 2 | 2 | 2 | 2 | 2 | 2026-09-06 00:26:39 | 1_jjyc5g8k | 2 | 2 |
| 1_uycilgfo | 35 | 6 | 6 | 6 | 6 | 5 | 2026-09-06 00:27:20 | 1_it2oxwlq | 6 | 6 |
| 1_4y4v1nh0 | 35 | 2 | 2 | 2 | 2 | 2 | 2026-09-06 00:27:54 | 1_is1x3ydq | 2 | 2 |

- **20 of 21 are srctype 35 CLIP**; only `1_rx8s4qz8` is srctype 1.
- The **17 dated 2026-09-05/06** reach **every** path through a LINK — these are the 19 that read
  `n_fs_path=0` before the fix (the other 2 of the 19 are outside the young cut).
- The 4 older ones have direct (non-link) paths. Three own their paths; `1_rx8s4qz8`'s 8 paths all
  carry a **different** entry id, `1_vbrxg59b`.
- **`n_bjc=0` on all 21** — measured in the earlier probe iteration, before the bj columns were
  removed on the user's challenge.

## 6. The LINK bug — found, root-caused in source, fixed

**The bug.** `n_fs_path` counted `!isnull(fs.file_path)` and I read its zeros as "the file has no
path". The user pasted a raw `file_sync` row for `1_4y4v1nh0`:

```
Link  58454475333  /nvp1-kalt-ovp-content/  /entry/flavors/3y/dq/1_is1x3ydq_1_wgwdb0ab_1.mp4  -1
```

— a real path, on an entry my probe reported as pathless.

**Root cause.** A LINK sync (`file_type=2`) carries a **NULL `file_path`**; the row it points at via
`linked_id` holds the real one. Verified in server source: `kFileSyncUtils::resolve()`
(`alpha/apps/kaltura/lib/storage/kFileSyncUtils.class.php:703-721`) follows `linked_id` **by PK,
recursively**, and returns the parent FileSync.

`FileSync::FILE_SYNC_FILE_TYPE_*`: 1 FILE, 2 LINK, 3 URL, 4 CACHE.

**Fix in the probe.** One `linked_id` hop on both `n_fs_path` and `fs_path`:

```sql
left join kaltura.file_sync fsl on fsl.id=fs.linked_id
...
and !isnull(coalesce(fs.file_path,fsl.file_path))
```

and in `fs_path`, `coalesce(fs.file_root,fsl.file_root)` + `coalesce(fs.file_path,fsl.file_path)`,
tagging link-derived paths `' [link-><linked_id>]'`.

**Effect:** `n_fs_path=0` went 19 → **0**; `fs_path` NULL went 19 → **0**; 19 rows now carry a
`[link->…]` tag. Anchor 15081 → **15793 B**, `bash -n` clean, exported, coedit pair in sync.

**This is ONE hop, not the full recursion.** `resolve()` recurses; the probe does not. A link chain
of depth ≥ 2 would still read as pathless. Not observed in this data (all 19 resolved on hop 1),
but the gap is real.

**v1 has no LINK resolution.** The probe was fixed; v1's `fs` join still requires
`!isnull(fs.file_path)` directly. That is the carried-over "original-query defect (a)".

## 7. Retracted / corrected this session

- **"`n_fs_path=0` means the file has no path."** Wrong — it means the *sync row* has no path.
  See §6. This mislabel drove several turns of wrong reasoning about the 19.
- **"The pasted row must be outside my filters, or my count is wrong."** Both false; the gap was
  the missing `linked_id` hop.
- **"Branch B returns the 133."** Wrong — at most 114, because 19 were pathless and branch B kept
  `!isnull(fs.file_path)`. The data to know this was already measured.
- **"The 133 emit one row per flavor asset"** (in the `faAlt` design) — wrong; the `ON` clause
  referenced nothing from `faAst`, so the fanout would have hit **all 1000** entries. Fix would be
  `and faAst.id is null` in `faAlt`'s `ON`.
- **"The indexed side is `fs.object_id`."** Unverified and wrong-headed: the declared `file_sync`
  index leads with `partner_id` (`partner_id_object_id_object_type_index`).
- **"`rand()` is non-deterministic, which normally forces materialization."** A guess presented as
  knowledge. No docs checked, server version unknown. **Retracted.**
- **Two over-generalised counter readings**: "no `batch_job_sep` row of either type" (the counters
  were filtered, not bare existence tests) and "`job_type=10` at any status" (that subquery had
  **no** status predicate).
- **`not exists (job_type=10)` is not a true complement of branch A** — an entry holding that row
  but failing a later stage lands in neither branch.

## 8. The `rand()` / two-query problem — settled to one option

Goal: get the dropped entries into the CSV alongside the 867, at `limit 1000` **with `rand()`
restored**.

- **Two separate queries / `union all` / any two-pass shape: broken.** `rand()` in the driver
  derived table re-rolls on every evaluation, so the second pass samples a *different* 1000
  entries. Any construct that writes the driver twice has this problem.
- **`create temporary table`** materialises the driver once and fixes it — **ruled out by the
  user** ("no temp table").
- **Remaining option: a single query where the driver appears once**, with a left-joined fallback
  branch (`faAlt`) picking up entries that fail the bj route. Needs `and faAst.id is null` in
  `faAlt`'s `ON` to avoid fanning out over all 1000. **Not written.**

## 9. State

- Anchor `_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh` **15793 B**, exported, coedit pair in sync
  (`67910_2_0`). Working-tree diff vs `3a69a1d`: **+56/−1** (the LINK-resolving probe).
  Structure: CC1 probe (remarked) → stage probe (remarked) → `DROPPED` list **live** (L44) →
  sync-shape probe (remarked) → drop-reason probe **live** (L105+) → `exit` → v1 (24 cols) →
  `exit` → frozen `original`.
- Commit `3a69a1d` on `fix/samples-query-script`. **Not pushed** (push scope is
  `prom-resp-handoff` only; the user pushes).
- Persisted this session into `work/ffmpeg-6to8/`:
  `_probe_d133_linkresolved_2026-09-12.res`, `_probe_stage133_2026-09-12.res`,
  `_dropped133_ids_2026-09-12.txt`. Everything else is still only in `/tmp/kaltura-fetch/` and
  **dies on reboot** — notably `qqq.lj.res` (the 25-col left-join run, 4778897 B) and
  `qqq.rev.res` (the reverted 24-col run, 4724807 B).
- `work/` tree: `M ffmpeg-6to8/CLAUDE.md` + all `_handoff_*` / `_findings_*` / `_rootcause_*` /
  `_probe_*` files **untracked**. Nothing committed in `work/` this session.

## 10. Watch-outs

- **`n_fs_path` / `fs_path` in the probe now resolve one `linked_id` hop. v1 does not.** Do not
  compare the two columns across probe and v1 as if they meant the same thing.
- **One hop ≠ `resolve()`.** Depth-≥2 link chains would still read pathless.
- **The `-1` in the user's pasted `file_sync` row was never identified** — which column it belongs
  to is unknown.
- **`group_concat(concat(a,b))` yields NULL for a row when *either* part is NULL**, and
  `group_concat` skips NULL elements entirely. This is why `coalesce()` on both `file_root` and
  `file_path` was necessary, not just on `file_path`.
- **Converting a comma join to `left join` requires moving *every* condition on that table from
  `where` into its `on`** — anything left in `where` re-filters after the join and cancels it.
- Process, unchanged: `coedit` needs the **`bash ` prefix**; `instruction-refresh-counter.sh` must
  be called **bare**; use `git -C <path>`, never `cd … && git` (a compound was rejected);
  **never `coedit export` without asking**; **targeted edits only** on `qqq_ffm8.sh`;
  **no AI attribution in commits**; `_mynotes_*.md` are the user's — **skip entirely**.
- Everything in `CLAUDE.md` §Traps still applies.

## 11. Open — carried forward

- **`1_du3bzgf4`** (`n_fo=0`, srctype 1) — the single asset-route drop, uninvestigated.
- **Restore `rand()`** — only the single-query `faAlt` route remains (§8); not written.
- **v1 has no LINK resolution** and no dc1 coverage (original-query defects a and b).
- Persist the remaining `/tmp/kaltura-fetch/` evidence.
- Commit the untracked `work/` record files (nothing committed there this session).
- The 310 `_import` + 2 CC2 rows disposition; where the driver-selection reasoning gets promoted
  in `docs/`; whether to remove `fo_astver` (already dropped from v1's output, condition kept).
