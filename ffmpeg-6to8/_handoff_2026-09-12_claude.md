# Handoff — 2026-09-12 — Claude Code (Opus 5)

Supersedes `_handoff_2026-09-11b_claude.md` as the resume entry point. That file stays for its §3
(the verified `entry.type` / `media_type` / `status` / `assetType` / `BatchJob` status enums) and §4
(the permission-scope correction — `work/.claude/settings.local.json` does **not** cascade into
`work/ffmpeg-6to8`). `_handoff_2026-09-11_claude.md` stays for its §2 (the **driver-selection
decision**, entry vs source vs output, with the KAVA flavor-params frequency evidence).
Read those there; do not re-derive.

**v1 RAN. Three times, all clean.** The query works end to end. The decision now on the table is
what to do with the two provenance disagreements it surfaced, and whether to commit.

---

## What shipped this session

### 1. v1 executed successfully — first real output

Three remote runs, each fetched to `/tmp/kaltura-fetch/qqq.res`, **no `ERROR` in any**:

| run | time (EDT) | cols | size | wall |
|---|---|---|---|---|
| 1 | Fri Sep 11 16:44:44 | 19 | 4,580,666 B | 9.47 s |
| 2 | Fri Sep 11 17:33:48 | 21 (`b_ast_path`, `engine`) | 4,720,069 B | 2.66 s |
| 3 | Fri Sep 11 17:50:41 | 21 (`b_src_path`, `engine`) | 4,716,938 B | 3.08 s |

**Stable across all three: 1859 data rows, 866 distinct entries** out of the `limit 1000` driver.
Arithmetic check: rows-per-entry histogram 394×1 + 249×2 + 65×3 + 58×4 + 64×5 + 34×6 + 2×8 →
394+249+65+58+64+34+2 = 866 entries, and 394+498+195+232+320+204+16 = 1859 rows. Both match.

Verified properties of the output:

- **866 unique source assets, 866 unique source paths — exactly one source per entry.** Zero
  entries returned more than one source. The multi-CONVERT_PROFILE worry (Unverified/Med since
  09-11) did not materialise on this window. Still not *proven* general; n=866 entries is now the
  evidence.
- **1859 distinct output asset ids — zero duplicates.** Objection 3's predicted duplication
  (CONVERT-by-entry also returning the promotion) **did not appear**: `out asset == src asset`
  on 0 rows, and no source id appears anywhere in the output-asset set. So no `is_original=0`
  filter is needed on this data.
- **The `substring_index` extractor works** — every extracted `flavorAssetId` resolved to a real
  `flavor_asset` row, on all 1859 rows. The `s:NN:`-stepping chain is confirmed in production.
- `src_frmt` mix: isom 1053, mp42 497, qt 173, webm 89, iso6 18, m4a 12, m4v 10, 3gp6 4, iso4 3.
- Run 1 `src_path` (from `bjp` = CONVERT_PROFILE) forms: **1547 pre-import `entry/data/`,
  312 `entry/flavors/`** (the `_import` group, see §3).

### 2. Two columns added, then one repurposed (3 targeted edits + 1 rename pass)

Anchor `_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh`: 4185 B → **4343 B**. `M` on
`fix/samples-query-script` (HEAD `2e96a0d`); v1 diff vs HEAD now **+53 / −233** across 5 files,
`qqq_ffm8.sh` alone −268 lines net. Part 2 (the original query below `exit`) untouched throughout.

- **col 21 `engine`** = `bjc.job_sub_type`. Populated on every row.
  **`92` CHUNKED_FFMPEG on 1727 rows, `2` FFMPEG on 132, no `99`.** First population-scale
  observation of the engine selector — prod runs chunked ~93% of the time.
- **col 20**, first `b_ast_path` = `destFileSyncLocalPath` from the `bjc` blob, then (user's call)
  switched to **`b_src_path` = `actualFileSyncLocalPath`** — bjc's *source* path.
- Aliases: renamed `bjp`→`p` / `bjc`→`b`, then reverted to **`bjp` / `bjc`** at the user's
  instruction. Current file uses `bjp` (CONVERT_PROFILE) and `bjc` (CONVERT).

Coedit exported twice with explicit `exp` go-ahead. Pair **in-sync**, 4343 B, external
`Downloads/MobaXterm/RemoteFiles/**67790_4_0**/qqq_ffm8.sh` (id unchanged from last session).

### 3. What run 2 and run 3 proved about the paths

**Run 2 — the blob dest path and the `file_sync` path are byte-identical.** `b_ast_path`
(`destFileSyncLocalPath`) vs `ast_path` (`concat(fs.file_root,fs.file_path)`): **equal on
1859/1859 rows, exactly, including the doubled slash.** So the doubled slash
`/nvp1-kalt-ovp-content//entry/…` is **not a blob artifact** — `file_sync` carries it too. The
09-11 watch-out ("normalise before comparison") is narrower than stated: for *this* pair no
normalisation is needed. All 1859 were the `entry/flavors/` form.

**Run 3 — `b_src_path` (bjc's `actualFileSyncLocalPath`) is a real source path, and it disagrees
with `bjp` on 312 rows.** 866 unique values (one per entry), all `entry/flavors/` form, **312 with
the doubled slash and 1547 without** — the slash tracks the group, not the field. It never equals
the output path (0/1859 basename match), so it is genuinely the source.

Agreement with col 2 `source` (the asset id `bjp` named), by parsing the asset id out of the
filename `<entry>_<asset>_<ver>.<ext>`:

| group | rows | shape |
|---|---|---|
| agree | **1547** | `b_src_path` names the same asset id as `bjp`'s `flavorAssetId` |
| **no asset id in path** | **310** | filename is `<entry>_import.mp4` — e.g. `1_0tafdygv_import.mp4` while col 2 says `1_rk8j385t`. Not comparable by asset id. These are the doubled-slash rows. |
| **genuine mismatch** | **2** | entry `1_586agcsp`: `b_src_path` = `/nvp1-kalt-ovp-content//entry/flavors/ag/os/1_kl8oagos_1_dzdfym26_1.mp4` — **a different entry entirely**. The CC2 (`REPL`) shape: assets linking to another entry's files. |

Other `_import` examples for the record: entry `1_4xtkdwcd` (`b_src` `1_4xtkdwcd_import.mp4`,
col 2 `1_hf7qtbvj`), `1_64zjo8h3` (col 2 `1_hcfjf0pb`), `1_s6mkdv6s` (col 2 `1_ld9ylwao`).

### 4. Coedit permissions — a standing wrong assumption corrected

Coedit **is already prompt-free**, granted in the **global** `~/.claude/settings.json` as
`"Bash(bash /home/anatolschwartz/CodeRoot/tools/coedit/coedit.sh *)"`.

The form matters and is the opposite of the other tool:

- coedit → **`bash <path>/coedit.sh <action>`** — `bash ` prefix required, plain space before args
  (the rule ends `.sh *`, not `.sh:*`).
- `instruction-refresh-counter.sh` → **bare path, no `bash ` prefix** (rule ends `.sh:*`).

Two calls failed this session from getting that backwards, plus `coedit status` — **not an action**;
it is `list` / `compare`. I then stated a new settings entry was needed; that was wrong, retracted.

Also confirmed: `work/ffmpeg-6to8/.claude/settings.local.json` holds only the two `grep` rules;
`work/.claude/settings.local.json` (24 entries) has no coedit rule and does not apply here anyway.

### 5. Standing rule recorded

`/run-subagents` skill read and saved as a memory (`assess-complexity-then-subagent.md`, indexed in
`MEMORY.md`): for every future task, classify complexity against the skill's triggers and delegate
when it matches; inline otherwise.

---

## What's still in flight

- **The 134 dropped entries are unattributed.** 1000 driver rows in, 866 entries out.
  `qqq.res` contains only survivors, so *which* join dropped them cannot be read from it.
  Candidate stages: no `job_type=10` row (bj retention — 10 survivors have sources created in
  June/July, so the window edge is live); blob missing `flavorAssetId` / `inputFileSyncLocalPath`;
  extracted `faSrc.id` has no `type=1` row (CC3 shape); no `job_type=0` with `status=5`
  (all-failed, still-running, or `status=12` FINISHED_PARTIALLY); output not `status=2`
  (e.g. `4 NOT_APPLICABLE`); no `file_sync` at `dc=2,status=2,object_sub_type=1` with non-null
  `file_path` (**defect (b), dc1-only rows**; LINK syncs = **defect (a)**); no
  `flavor_params_output` row. Attribution needs `left join`s + per-stage counts, or a second
  counting query. **Offered, not built.**
- **The 310 `_import` rows and the 2 CC2 rows have no disposition.** Nothing decided about whether
  they stay in the sample set, get flagged, or get filtered.
- **Two original-query defects still open:** (a) follow `file_sync.linked_id` for LINK-type syncs;
  (b) return dc1 as well as dc2. Only (c) (`faAst.partner_id = fs.partner_id`) was fixed, on 09-11.
- **`conversion_engines` ↔ `command_lines` pairing** (order, delimiter) — still unverified. Not
  needed now that `engine` is a column taken from `job_sub_type` directly.
- **Path comparison post-processing still unwritten**, though run 3 changes its shape: with
  `b_src_path` in the flavors form, the source path is now directly comparable to the harness form
  for 1547/1859 rows without derivation.
- **Nothing is committed.** Worktree `_zbale_/samples-query` (branch `fix/samples-query-script`,
  HEAD `2e96a0d`): `M ffmpeg-6to8/CLAUDE.md`, `M _handoff_2026-09-01.md`,
  `M _handoff_2026-09-02.md`, `M _handoff_2026-09-08_claude.md`, `M ffmpeg-6to8/qqq_ffm8.sh`
  (+53/−233 total). Main tree `work/`: `M ffmpeg-6to8/CLAUDE.md` + 14 untracked
  `ffmpeg-6to8/_*` files (this one included) + `CLI-RULES.md`, `mynotes.md` and their `.bak`s at
  `work/` root.
- **Driver-selection reasoning still not promoted to `docs/`** — open since 09-11, unchanged.
- **`qqq.res` lives only in `/tmp/kaltura-fetch/` — it dies on reboot.** 4.7 MB. Two runs of
  evidence have already been lost this way. Nothing has been copied into the project folder.

## Where the work lives

| what | where |
|---|---|
| branch / worktree | `fix/samples-query-script` @ `/home/anatolschwartz/CodeRoot/_zbale_/samples-query` |
| coedit anchor | `_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh` — **4343 B**, v1 (`bjp`/`bjc`, 21 cols) + original |
| coedit external | `/mnt/c/Users/anatol.schwartz/Downloads/MobaXterm/RemoteFiles/**67790_4_0**/qqq_ffm8.sh` — **in-sync** |
| remote result file | `http://www.kaltura.com/content/shared/tmp/qqq.res` |
| local fetch | `/tmp/kaltura-fetch/qqq.res` — **run 3, 4,716,938 B, dies on reboot** |
| kaltura server 23.6.0 | `/home/anatolschwartz/CodeRoot/_zbale_/kaltura-server/` — reboot-proof |
| session permissions | `work/ffmpeg-6to8/.claude/settings.local.json` — git-ignored, 2 grep rules |

---

## Watch-outs

- **`-1` in the `substring_index` chain takes the LAST occurrence in the blob.** If a CONVERT blob
  ever holds more than one `srcFileSyncs` entry, `b_src_path` returns the last, not the first.
  Unexamined; no counter-example seen.
- **`limit 1000` without `rand()` is not a sample.** Carried forward, unchanged and still true:
  v1 output is an arbitrary, likely id-correlated slice. **Do not treat these 1859 rows as a random
  sample of anything.** `#and rand()<\$RATIO` is still commented out.
- **CC1 cannot be detected from `qqq.res`.** It carries no `is_original` and no asset `status`.
  Detection needs the 09-09 Q8 detector (`flavor_asset` group by `entry_id`,
  `type=1 and is_original=1 having count(*)>1`). Known CC1 entries remain the 09-09 batch —
  `1_0088qffp` (characterised), `1_03kjylh5`, `1_043tl9bz`, `1_04fcl7dc`, `1_04knibme`,
  `1_04xn9ez7`, `1_036tbokz`, `1_04gkokbq`, `1_05pzi6is`. **No new CC1 sample was produced.**
- **The doubled slash is not universal and not a blob artifact.** `ast_path` (from `file_sync`)
  and the blob's `destFileSyncLocalPath` both carry it on 1859/1859; `b_src_path` carries it on
  312/1859. Check per field per row; don't assume.
- **The two `1_586agcsp` mismatch rows are a CC2 read, inferred** from the path naming a foreign
  entry — not confirmed against `flavor_asset` / `file_sync.linked_id`. Unverified,
  Confidence: Med.
- **`engine=92` on 93% of rows** means the CLAUDE.md "prod may run chunked while setX runs
  single-process" confound is the *normal* case, not the exception.
- **A SQL error kills the entire `mysql -e` batch.** Read the `.res` tail for `ERROR` before
  diagnosing anything as slow or stuck. `tee` is line-buffered — a short file is a short file.
- **`faSrc` must carry no `status` filter** (the real ingest is often `status=3 DELETED`); adding
  `status=2` back reintroduces CC1. **`faAst.status=2` deliberately excludes `status=4
  NOT_APPLICABLE`.**
- **`entry` has no `updated_at` index** ⇒ the driver scans. `entry.modified_at` is **not** a row
  mtime and is not a substitute (only 2 writers in `alpha/lib/model/entry.php`, `:253` insert and
  `:1687` DATA-replace).
- **PHP private props serialize with NUL-delimited keys** (`\0Class\0prop`) — match the **bare**
  name. In the shell heredoc every `"` inside the SQL is backslash-escaped.
- Everything in `CLAUDE.md` §Traps still applies — `results.csv` diffs read **prod − ours**, the
  VMAF gate is **undirected**, `TestBench.11` returns **HTTP 200 with a 0-byte body** for missing
  paths.
- Process: **never `coedit export` without asking first**; **targeted edits only** on
  `qqq_ffm8.sh`; coedit needs the **`bash ` prefix**, `instruction-refresh-counter.sh` must have
  **no** prefix; `jq` absent — `python3 -c "import json…"`; `unzip` absent —
  `python3 -c "import zipfile…"`; `updated_at` for time conditions, `created_at` for printouts
  only; never cite a sample as bare `sN`; `_mynotes_*.md` are the user's — **skip entirely**.
- **There is no Grep tool in this session** — content search is Bash `grep` only.

## Open questions for me

1. **Attribute the 134 dropped entries?** Needs a `left join` / staged-count query. Not built.
2. **What happens to the 310 `_import`-form rows and the 2 CC2 rows** (`1_586agcsp`)? Keep, flag,
   or filter?
3. **Persist `qqq.res`?** It is 4.7 MB in `/tmp` and will not survive a reboot. Copy into
   `work/ffmpeg-6to8/` (or a subfolder), or let it go?
4. **Commit?** The v1 anchor work (+53/−233) on `fix/samples-query-script`, and/or the 14 untracked
   record files in the main tree. Nothing is committed. (Push scope is `prom-resp-handoff` only;
   the user pushes.)
5. **Where does the driver-selection reasoning get promoted** — `docs/ff8tests-analysis-plan.md` §3
   or `docs/ff8tests_inquiry_method.md`? Carried unanswered from 09-11.
6. Carried forward, undecided: original-query defects (a) `file_sync.linked_id` and (b) dc1+dc2;
   whether to restore `rand()` before the full-steam phase; a MobaXterm path for a real setX log so
   `ffm8_report.py`'s four 2026-06-21 fixes can finally be exercised.
