# Handoff — 2026-09-11 (session b) — Claude Code (Opus 5)

Supersedes `_handoff_2026-09-11_claude.md` as the resume entry point. That file stays for its §2
(the **driver-selection decision** — entry vs source vs output — with the KAVA flavor-params
frequency evidence), its §3 (the v1 spec as agreed), and its *Where this belongs* doc question.
Read those there; do not re-derive.

**The decision now on the table:** v1 is **written and exported**, never run. The next step is a
remote run and reading the `.res`.

---

## What shipped this session

### 1. v1 query written into the anchor, and exported

`_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh` — **4185 B**, `M` on `fix/samples-query-script`
(HEAD `2e96a0d`), diff vs HEAD = **+38 / −227**. v1 sits above a bare `exit`; Part 2 (the original
query) is untouched below the `# original` banner.

Coedit pair **in-sync** (exported 2026-09-11, 4185 B, with the user's `exp` go-ahead).
External this session: `Downloads/MobaXterm/RemoteFiles/**67790_4_0**/qqq_ffm8.sh` (id rotated
again from `656628_2_0`).

**What v1 actually contains** (beyond the frozen spec):

| element | value | source |
|---|---|---|
| window | `START='2026-09-06'` / `FINISH='2026-09-11'` | user "6-10", `<` FINISH ⇒ through Sep 10 |
| `rand()` | `#and rand()<\$RATIO`, `RATIO=` also commented | user: remark rand |
| cap | `limit 1000` **inside the entry derived table** | user |
| entry filter | `e.type=1 and e.media_type in (1,5) and e.status=2` | verified enums, below |
| source asset | `faSrc.type=1`, **no status filter** | CC1 reasoning |
| output asset | `faAst.status=2 and faAst.type=1`, `bjc.object_type=4` | original + `assetType` |
| CONVERT status | `bjc.status=5` (`BATCHJOB_STATUS_FINISHED`) | user's word "successful" |
| partner exclusion | `not in (203422,2464251,1578831)` carried from the original | original |
| output columns | the original 19, same order/expressions, `'\|\|\|'` at 10, header `select`, `-NB` | spec |

Also folded in while the joins were being rewritten: **defect (c) fixed** — `faAst.partner_id =
fs.partner_id` now present (the original had `src.partner_id=srcfs.partner_id` twice and no fa↔fs
partner constraint). Defects (a) `file_sync.linked_id` for LINK syncs and (b) dc1-as-well-as-dc2 are
**still not addressed**.

### 2. The `assetId` extraction problem is SOLVED

Was the last open blocker in `_handoff_2026-09-11_claude.md` ("mine to solve"). PHP serializes as
`flavorAssetId";s:10:"1_v9a5dvvw";`. The chain:

```sql
substring_index(substring_index(substring_index(bjp.data,'flavorAssetId";s:',-1),'"',2),'"',-1)
```

1. `…'flavorAssetId";s:',-1` → `10:"1_v9a5dvvw";…rest`
2. `…'"',2` → `10:` + `"1_v9a5dvvw`
3. `…'"',-1` → `1_v9a5dvvw`

It steps **over** the `s:NN:` length prefix via quote positions instead of parsing NN, so **any id
length works** — the "10 chars is not guaranteed" worry is void. The same shape extracts the source
path from `inputFileSyncLocalPath";s:` (used for column 5, `src_path`).

Guards: `bjp.data like '%flavorAssetId";s:%'` and `like '%inputFileSyncLocalPath";s:%'` so a blob
missing the field cannot yield a garbage id. **Note:** in the shell heredoc every `"` inside the SQL
is backslash-escaped (`\"`); the un-escaped form above is the SQL as MySQL sees it.

### 3. Entry-table enums verified (local 23.6.0 source)

- `entry.type` — `alpha/lib/enums/entryType.php`: −1 AUTOMATIC, **1 MEDIA_CLIP**, 2 MIX, 5 PLAYLIST,
  6 DATA, 7 LIVE_STREAM, 8 LIVE_CHANNEL, 10 DOCUMENT.
- `entry.media_type` — `alpha/lib/model/entry.php:40-53`: −1 AUTOMATIC, 0 ANY, **1 VIDEO**, 2 IMAGE,
  3 TEXT, 4 HTML, **5 AUDIO**, 6 SHOW, 7 SHOW_XML, 9 BUBBLES, 10 XML, 11 DOCUMENT, 12 SWF, 13 PDF,
  101–103 GENERIC.
- `entry.status` — `alpha/lib/enums/entryStatus.php`: −2 ERROR_IMPORTING, −1 ERROR_CONVERTING,
  0 IMPORT, 1 PRECONVERT, **2 READY**, 3 DELETED, 4 PENDING, 5 MODERATE (dep.), 6 BLOCKED (dep.),
  7 NO_CONTENT.
- `assetType` — `alpha/lib/enums/assetType.php`: **1 FLAVOR**, 2 THUMBNAIL, 3 LIVE.
- `BatchJob` status — `alpha/lib/model/BatchJob.php:28,35`: **5 FINISHED**, 12 FINISHED_PARTIALLY.

**Both entry columns are required.** `type=1` alone admits images and documents; media_type is what
separates video/audio.

### 4. Permission scoping — settled, and a live assumption corrected

Created `work/ffmpeg-6to8/.claude/settings.local.json` (98 B, **git-ignored** — shows as `!!`) with
exactly:

```json
{ "permissions": { "allow": [ "Bash(grep -rn:*)", "Bash(grep -n:*)" ] } }
```

Takes effect at **next session start** (settings load at launch, not mid-session).

**Verified against the docs** (`code.claude.com/docs/en/settings.md`, `.../permissions.md`) — this
overturns a standing assumption:

- Claude Code loads `.claude/settings.json` + `settings.local.json` from **the launch cwd only**.
  **No cascade from parent directories, no loading from subdirectories.**
- ⇒ **`work/.claude/settings.local.json` (24 entries) does NOT apply** to sessions launched in
  `work/ffmpeg-6to8`. That file has been assumed active in earlier handoffs (the 2026-09-09
  allowlist §4 additions among them). It only applies to sessions started in `work/` itself.
- Shell **redirects are checked separately**: `grep … > /tmp/out` matches the grep prefix rule but
  the `>` raises its own Edit check. So *grep-to-tmp-file is not prompt-free* — grep output must
  come straight back, no redirect. (User's constraint: **no broad `*` for any command that is not
  strictly informative.**)

User's standing rule from this session: use tmp files for grep→awk/sed handoff **if** awk/sed are
ever needed; do not request broad wildcards for non-informative commands.

---

## What's still in flight

- **v1 has never been run.** No `.res` exists for it. Everything below is untested.
- **Two original-query defects still open:** (a) follow `file_sync.linked_id` for LINK-type syncs;
  (b) return dc1 as well as dc2. Only (c) was fixed.
- **Duplicate rows are expected and unhandled.** CONVERT-by-entry returns the promotion too
  (objection 3, accepted: *"there might be duplications, we'll see how to deal with them"*). No
  `faAst.is_original=0` filter.
- **Path comparison is deferred to post-processing**, by design. The two path forms are not
  string-comparable (`/web//content/r76v1/entry/data/…` vs `/nvp1-kalt-ovp-content/entry/flavors/…`);
  basename is the join key. v1 emits both raw. Nothing has been written to do that post-processing.
- **`conversion_engines` ↔ `command_lines` pairing** (order, delimiter) — still unverified. Not
  needed for v1 (no engine column); needed before `job_sub_type` becomes a column.
- **Uncommitted everywhere.** Worktree `_zbale_/samples-query` (branch `fix/samples-query-script`,
  HEAD `2e96a0d`): `M ffmpeg-6to8/CLAUDE.md`, `M _handoff_2026-09-01.md`, `M _handoff_2026-09-02.md`,
  `M _handoff_2026-09-08_claude.md`, `M ffmpeg-6to8/qqq_ffm8.sh` (**the v1 work**). Main tree
  `work/`: `M ffmpeg-6to8/CLAUDE.md` + 13 untracked `ffmpeg-6to8/_*` record files (this one included)
  + `CLI-RULES.md`, `mynotes.md` and their `.bak`s at `work/` root.
- **Driver-selection reasoning still not promoted to `docs/`** — open question 1 of
  `_handoff_2026-09-11_claude.md`, unchanged.

## Where the work lives

| what | where |
|---|---|
| branch / worktree | `fix/samples-query-script` @ `/home/anatolschwartz/CodeRoot/_zbale_/samples-query` |
| coedit anchor | `_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh` — **4185 B, v1 + original** |
| coedit external | `/mnt/c/Users/anatol.schwartz/Downloads/MobaXterm/RemoteFiles/**67790_4_0**/qqq_ffm8.sh` — **in-sync** |
| remote result file | `http://www.kaltura.com/content/shared/tmp/qqq.res` |
| local fetch | `/tmp/kaltura-fetch/qqq.res` — dies on reboot |
| kaltura server 23.6.0 | `/home/anatolschwartz/CodeRoot/_zbale_/kaltura-server/` — reboot-proof |
| session permissions | `work/ffmpeg-6to8/.claude/settings.local.json` — git-ignored |

MobaXterm session ids rotate (`67016_2_0` → `133426_2_0` → `656628_2_0` → **`67790_4_0`**, base has
moved between `Downloads/MobaXterm/RemoteFiles/` and `AppData/Local/Temp/Mxt211/RemoteFiles/`):
re-`coedit bind` each session.

---

## Watch-outs

- **`limit 1000` without `rand()` is not a sample.** It returns the first 1000 rows the optimizer
  emits, in whatever order it produces them — an arbitrary, likely correlated slice (id/insert
  order). Fine for a prototype; **do not treat v1 output as a random sample of anything.** Stated to
  the user; accepted for v1.
- **`entry` has no index for an `updated_at` window.** Verified — `entry` spans `schema.xml:171-274`;
  its indexes are `views`, `votes`, `created_at`, `type`, `indexed_custom_data_1..3`, `producer_id`,
  `display_in_search`, `partner_group`, `partner_kuser_indexed_custom_data`, `partner_status`,
  `partner_moderation_status`, `partner_modified_at`. So the entry driver **scans**. There *is*
  `created_at_index` — but the standing rule is `updated_at` for time conditions.
- **`entry.modified_at` is NOT a row mtime — do not substitute it for `updated_at`.** Only two
  writers in `alpha/lib/model/entry.php`: `:253` (set once on insert) and `:1687` (set when the DATA
  content file is replaced). `updated_at` is Propel's automatic column. So
  `partner_modified_at_index` indexes a different, sparsely-updated column and is not a usable
  substitute. (I claimed it was, then retracted.)
- **`faSrc` must carry no `status` filter.** The real ingest is frequently `status=3 DELETED` (the
  promote-and-drop signature — all 20 entries the Q8 CC1 detector returned). Since the source is now
  *resolved* from CONVERT_PROFILE rather than drawn, a status filter can only discard the correct
  row. Adding `status=2` back reintroduces CC1.
- **`faAst.status=2` excludes `status=4 NOT_APPLICABLE`** — legitimately unproduced flavors, 0x0 /
  NULL codec (three seen on `1_ti41hx62`). That exclusion is intended.
- **v1's cost and correctness are Unverified, Confidence: Low.** Unchecked without a run: whether
  `substring_index` behaves on a `longvarchar` blob of this size; the entry-scan cost; whether the
  two `batch_job_sep` index seeks actually resolve as seeks in the plan; whether any row survives all
  the joins at once.
- **A SQL error kills the entire `mysql -e` batch.** Read the `.res` tail for `ERROR` before
  diagnosing anything as slow or stuck. The remote pipes through `tee`, so the fetched `.res` is
  line-buffered and current — a short file is a short file, not a buffering artifact.
- **More than one CONVERT_PROFILE row per entry:** the user says no, verified on **one** entry only
  (`1_0088qffp`). Taken as settled per the user; **Unverified, Confidence: Med**. If v1 returns
  unexpected row multiplication, this is the first thing to check.
- **`destFileSyncLocalPath` has a doubled slash** (`/nvp1-kalt-ovp-content//entry/…`);
  `actualFileSyncLocalPath` does not. Normalise before any string comparison.
- **PHP private props serialize with NUL-delimited keys** (`\0Class\0prop`) — match the **bare** name.
  The `substring_index` chains above rely on this.
- Everything in `CLAUDE.md` §Traps still applies — `results.csv` diffs read **prod − ours**, the VMAF
  gate is **undirected**, `TestBench.11` returns **HTTP 200 with a 0-byte body** for missing paths.
- Process: **never `coedit export` without asking first**; **targeted edits only** on `qqq_ffm8.sh`;
  `jq` absent — `python3 -c "import json…"`; `unzip` absent — `python3 -c "import zipfile…"`;
  `updated_at` for time conditions, `created_at` for printouts only; never cite a sample as bare
  `sN`; **invoke `instruction-refresh-counter.sh` directly, no `bash ` prefix**.
- **There is no Grep tool in this session** — content search is Bash `grep` only. `awk`/`sed` pipes
  and multi-command compounds prompt for approval; plain `grep -rn` / `grep -n` do not (from next
  session, per the new settings file).

## Open questions for me

1. **Run v1?** It needs a remote run (`ff8tests/qqq_ffm8.sh | tee` → `qqq.res`) — that is the user's
   action, not mine. Nothing further can be verified until then.
2. **Where does the driver-selection logic get promoted** — `docs/ff8tests-analysis-plan.md` §3, or
   `docs/ff8tests_inquiry_method.md`? Carried over unanswered from `_handoff_2026-09-11_claude.md`.
3. **Commit?** The v1 anchor work (+38/−227) on `fix/samples-query-script`, and/or the 13 untracked
   record files in the main tree. Nothing is committed. (Push scope is `prom-resp-handoff` only; the
   user pushes.)
4. Carried forward, undecided: original-query defects (a) `file_sync.linked_id` and (b) dc1+dc2;
   whether to fold the DB-structure findings into `docs/ff8tests_inquiry_method.md`; a MobaXterm path
   for a real setX log so `ffm8_report.py`'s four 2026-06-21 fixes can finally be exercised.
