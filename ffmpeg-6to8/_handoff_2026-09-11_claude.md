# Handoff — 2026-09-11 — Claude Code (Opus 5)

Supersedes `_handoff_2026-09-09b_claude.md` as the resume entry point. That file stays for its §1
(entry `1_0088qffp` fully characterised + the CC1 detector Q8), §2 (all 7 job blobs), §3
(`conversionEngineType` enum + the engine-id-as-`command_lines`-selector correction) and §4 (the
query-shape objection table). Read those there; do not re-derive.

**The decision now on the table:** the v1 query is specified and agreed but **not written**. Driver
= entry, provenance = CONVERT_PROFILE + CONVERT cross-check, output shape = byte-identical to the
original 19 columns.

---

## What shipped this session

### 1. `qqq_ffm8.sh` probe scaffolding retired — all probe questions answered

`qqq.res` refetched 2026-09-11 (run 06:08:11 EDT, 9844 B, 0.067 s, no `ERROR`). It closed the last
open probe value — walkthrough item 7 of `_handoff_2026-09-09b_claude.md`, now marked CLOSED in that
file:

| job | out_asset | `job_sub_type` |
|---|---|---|
| 34543613983 | `1_mdr8quz5` | **92** |
| 34543614003 | `1_3a7hf72g` | **92** |

**92 = CHUNKED_FFMPEG on both converts** — prod ran entry `1_0088qffp` chunked (`KChunkedEncode`).
First real observation of the `job_sub_type`-as-engine-selector mechanism (source-verified before,
never seen). Non-CONVERT rows carry `sub`=0 except the email job (11492 / sub 11602).

**Anchor cleaned**: `_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh` 15695 B → **1923 B**, 263 → 33
lines. Shebang kept; Part 2 (the original query) byte-identical and now the whole file. Uncommitted
(`M`, −230 lines). **Not exported** — the coedit external still holds the old 15695 B probe version,
so the pair reads `DIFFER`.

### 2. Driver selection settled — entry, not source, not output

The decision and its reasoning, for the project record (see *Where this belongs* below):

**Evidence input — KAVA transcoding-usage, flavor-params frequency, last 7 days, top 50** (URL
fragment is lz-string-encoded; decoded spec = group by `flavorParamsId`, sort `count` desc, limit
50, `P7D`, `Etc/UTC`). Total 1,134,331 transcodes. Six stock H264/MP4 flavors = **87.1%**:

| flavorParamsId | label | count | share |
|---|---|---|---|
| 487041 | Basic/Small H264/400 | 264,808 | 23.3% |
| 487091 | HD/1080 H264/4000 | 238,569 | 21.0% |
| 487071 | SD/Large H264/1500 | 165,277 | 14.6% |
| 487051 | Basic/Small H264/600 | 140,084 | 12.3% |
| 487061 | SD/Small H264/900 | 103,588 | 9.1% |
| 487081 | HD/720 H264/2500 | 75,397 | 6.6% |

Then 301991 3GP 29,465 (2.6%), 487111 WebM 17,827 (1.6%), `-2` (source/ingest pseudo-id) 17,568
(1.5%), everything else ≤7,004. Ranks 23–50 are flat, 958–1,573 — per-partner customs (WM/LU-LOGO,
UT-, MONO, Toggle/Width, audio-only, document→image). **Cutoff: limit 50, floor 958** — anything
rarer is invisible in this table.

**Three candidate drivers, and why entry won:**

| driver | what one draw is | verdict |
|---|---|---|
| **output** (`flavor_asset` where `is_original=0`) | one rendition | **rejected.** Weights each entry by its rendition count — a stock-profile entry gets 6 draws, an oddball with 1 flavor gets 1. Systematically under-samples the weird entries the large-scale session is hunting. |
| **source** (`flavor_asset` where `is_original=1`) — what the original query does | one ingest asset | **rejected.** Right axis, but a CC1 entry has *two* `is_original` rows, so it gets 2 draws and the draw can land on the promoted transcode — whose provenance then says the source was the *other* row. The drawn identity is discarded: either emit a row contradicting the draw, or redirect it and the draw was meaningless. Also duplicates the same true source on exactly the CC1 entries being hunted. |
| **entry** | one entry | **chosen.** Entry ≈ source at ~1:1, so it randomizes the same axis as source-driven without the CC1 double-draw. The source is then **resolved, not drawn** — CONVERT_PROFILE names it. One row per entry, correct by construction. Also reaches entries whose source `flavor_asset` row is gone/unretrievable (the CC3 shape), which source-driven cannot. |

**What the driver does NOT fix, stated to close the point:** the 87% stock-flavor share is a
property of production output, not of the sampling end. Uniform sampling from *any* end reproduces
the population distribution — sample entries uniformly, take their outputs, and ~87% of rows still
carry stock flavor params, because those sources really were encoded to stock flavors. Weird sources
and weird flavor params are two separate targets: the driver switch buys source diversity; only
stratification (a quota per flavor-params bucket, or explicit over-sampling of non-487xxx) would
move the flavor mix.

**User's position, which makes that a non-problem:** the goal is *"how std flvs handle random
sources"*. 87% stock is the intended condition, not a defect. At ~3,000 rows the tail is reachable
by volume anyway: ≈47 3GP, ≈47 WebM, ≈2–4 each of the rank-23–50 customs (Unverified projection
from the 7-day rates — Confidence: Med).

### 3. v1 query spec — agreed, not written

**Chain (the user's, from `_handoff_2026-09-09b_claude.md` §4):**

```
random entry, date-windowed
  ==> CONVERT_PROFILE bj  by entry_id  ==> source asset id + source path (pre-import 'data/' form)
      ==> faSrc (w, h, frmt, codec, …)
  ==> CONVERT bj          by entry_id  ==> output asset id, output path, ENGINE ID (job_sub_type)
      ==> faAst (w, h, …)
      ==> flavor_params_output by asset id ==> command_lines
```

Three **index seeks**, no scan of `batch_job_sep`: entry → `entry_id_index_id (entry_id,id)`,
entry → the `flavor_asset` entry index, asset → `object_index_id (object_id,object_type,id)`.
Standing constraint (user): **never `rand()` on `bj`** — "bj is a HUGE table."

**Parameters:**
- `START="'2026-09-06'"` / `FINISH` covering through **Sep 10** (user: "6-10"). Inside `bj`
  retention (oldest surviving row 2026-06-10 as of 09-09).
- `rand()` / `RATIO` **commented out**, replaced by `limit 1000`.
- Retention clamp stays **rejected** (2026-09-10 decision): `START`/`FINISH` hardcoded, out-of-bounds
  samples dropped by design.

**Output: byte-identical to the original's 19 columns**, same order, same expressions —
`entry, source, partner, updated, src_path, asset, ast_path, cmd_lines, dur, |||, src_frmt, src_vid,
flavor, ast_frmt, ast_vid, ast_audio, ast_wid, ast_hgt, created`; `dur` =
`round(fa.size*8*1.024/fa.bitrate)`; `'|||'` literal at position 10; header as its own `select` of
quoted strings; `-NB`.

Consequence: **v1 adds no new columns.** The engine id (`job_sub_type`), `logFileSyncLocalPath` and
`mediaInfoId` are all available from the blob and all deliberately **excluded from v1**. The
`flavor_params_output` join stays (it feeds `cmd_lines` + 5 codec/geometry columns); the `file_sync
fs` join stays (it feeds `ast_path`). Only the source↔output **pairing** changes.

**Objections 1 and 3 resolved by the user this session:**
- **Obj 1** (which job supplies the source path) — take the blob's path; it already carries the
  storage root, so use it as-is; if a form without a root turns up, omit the root. The two path forms
  are **not string-comparable** — CONVERT_PROFILE holds the pre-import
  `/web//content/r76v1/entry/data/3873/415/1_0088qffp_1_v9a5dvvw_11.webm`, CONVERT holds the
  post-import `/nvp1-kalt-ovp-content/entry/flavors/qf/fp/…`. **The basename is the join key**
  (it carries entry + asset + version), and the **comparison is deferred to post-processing of the
  query result**, not done in SQL. The query emits both paths raw.
- **Obj 3** (CONVERT-by-entry also returns the promotion) — **promoted sources are legitimate** for
  the rows that actually used them. No `is_original=0` filter on that account. Duplicate rows are
  accepted for now: *"there might be duplications, we'll see how to deal with them."*

---

## What's still in flight

- **The v1 query is not written.** Spec above is complete enough to write it. Nothing exists on disk
  or in the anchor beyond the cleaned original.
- **`assetId` extraction from the serialized blob is unsolved.** A `substr(bj.data,
  locate('assetId', bj.data), 60)` window is a raw string, not a joinable id. Joining `flavor_asset`
  on it needs an exact extract — a `substring_index` chain around `assetId";s:10:"` … `"`. Asset ids
  were 10 chars on every row observed, but the length is not guaranteed, so the `s:NN:` length prefix
  should be parsed rather than assumed. **Mine to solve, not a question for the user.**
- **How `conversion_engines` pairs with `command_lines`** (order, delimiter) — still unverified.
  Not needed for v1 (no engine column), needed before the engine id becomes a column.
- **Coedit pair is out of sync.** External = 15695 B (old probe), anchor = 1923 B (cleaned). An
  export is required before the remote runs anything, and **export needs the user's explicit
  go-ahead**.
- **Uncommitted everywhere.** Worktree `_zbale_/samples-query` (branch `fix/samples-query-script`,
  HEAD `2e96a0d`): `M ffmpeg-6to8/CLAUDE.md`, `M _handoff_2026-09-01.md`, `M _handoff_2026-09-02.md`,
  `M _handoff_2026-09-08_claude.md`, `M ffmpeg-6to8/qqq_ffm8.sh`. Main tree `work/ffmpeg-6to8`:
  `M CLAUDE.md` + 12 untracked record files including this one.

## Where this belongs — the doc question

The driver-selection reasoning in §2 is currently recorded **only here**. For post-project
documentation it needs a home in `docs/`. Two candidates:

- `docs/ff8tests-analysis-plan.md` — the frozen methodology; §3 is the sample-set section and
  `analyze_set.py` still lives there unwritten. Sample *selection* is arguably plan territory.
- `docs/ff8tests_inquiry_method.md` — the per-sample failure-walk method, destined to become a
  skill. The CC scheme (§0) lives here, and the driver choice is justified by CC1/CC3.

Not promoted to either — that is open question 1 below.

## Where the work lives

| what | where |
|---|---|
| branch / worktree | `fix/samples-query-script` @ `/home/anatolschwartz/CodeRoot/_zbale_/samples-query` |
| coedit anchor | `_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh` — 1923 B, cleaned |
| coedit external | `/mnt/c/Users/anatol.schwartz/Downloads/MobaXterm/RemoteFiles/656628_2_0/qqq_ffm8.sh` — **15695 B, stale**, `DIFFER` |
| remote result file | `http://www.kaltura.com/content/shared/tmp/qqq.res` |
| local fetch | `/tmp/kaltura-fetch/qqq.res` — dies on reboot |
| kaltura server 23.6.0 | `/home/anatolschwartz/CodeRoot/_zbale_/kaltura-server/` — reboot-proof |

MobaXterm session ids rotate (`67016_2_0` → `133426_2_0` → `656628_2_0`, and the base has moved
between `Downloads/MobaXterm/RemoteFiles/` and `AppData/Local/Temp/Mxt211/RemoteFiles/`):
re-`coedit bind` each session.

---

## Watch-outs

- **More than one CONVERT_PROFILE row per entry: the user says no, and there is no counter-example.**
  Verified single `job_type=10` on **one** entry only (`1_0088qffp`, full Q9 job tree read). The
  concern was a re-convert / add-flavor / replace launching a second `job_type=10` whose
  `flavorAssetId` is the *promoted* asset while older renditions' CONVERT rows still name the real
  ingest — which would make step 2 return multiple sources and need a pick rule. **Taken as settled
  per the user; Unverified, Confidence: Med.** A `count(*) group by entry_id` on `job_type=10` over
  the sample window would settle it for free inside the prototype.
- **Only `job_type=0` carries a populated `assetId`.** Types 14 and 11 have `srcFileSyncs` whose
  `assetId` is `N`; they identify their subject via `flavorAssetId`. CONVERT_PROFILE (type 10) uses
  `flavorAssetId` too.
- **`engineVersion` in the CONVERT blob is `N` on every row observed** (5 on `1_ti41hx62`, 2 on
  `1_0088qffp`). The engine id comes from `job_sub_type`, not the blob.
- **`destFileSyncLocalPath` has a doubled slash** (`/nvp1-kalt-ovp-content//entry/…`) while
  `actualFileSyncLocalPath` does not. Normalise before any string comparison.
- **A SQL error kills the entire `mysql -e` batch.** Read the `.res` tail for `ERROR` before
  diagnosing anything as slow or stuck. The remote pipes through `tee`, so the fetched `.res` is
  line-buffered and current — a short file is a short file, not a buffering artifact.
- **PHP private props serialize with NUL-delimited keys** (`\0Class\0prop`). Match the **bare** name.
- **`flavor_asset.is_original=1` is not "the ingest".** On a CC1 entry two assets carry it; the
  promoted transcode has a real `flavor_params_id` while the real ingest has **`0`**. `params=0` +
  `status=3` + highest `version` is the ingest fingerprint on the observed cases (n=1 entry read in
  full — inferred, not proven general).
- Everything in `CLAUDE.md` §Traps still applies — `results.csv` diffs read **prod − ours**, the VMAF
  gate is **undirected**, `TestBench.11` returns **HTTP 200 with a 0-byte body** for missing paths.
- Process: **never `coedit export` without asking first**; **targeted edits only** on `qqq_ffm8.sh`;
  `jq` absent — `python3 -c "import json…"`; `unzip` absent — `python3 -c "import zipfile…"`;
  `updated_at` for time conditions, `created_at` for printouts only; never cite a sample as bare
  `sN`; **invoke `instruction-refresh-counter.sh` directly, no `bash ` prefix** (the allowlist rule
  matches the bare path).
- **KAVA admin_console URLs cannot be fetched** — they need an authenticated session. The URL
  fragment is lz-string-compressed base64 and *is* decodable locally (no `lzstring` module in this
  WSL; a hand-rolled `decompressFromBase64` was written to `/tmp/lzs.py`, which dies on reboot). It
  yields the query spec only, never the data — the user must paste the table.

## Open questions for me

1. **Where does the driver-selection logic get promoted** — `docs/ff8tests-analysis-plan.md` §3, or
   `docs/ff8tests_inquiry_method.md`? (This session's explicit ask; not yet acted on.)
2. **Export the cleaned `qqq_ffm8.sh` to the coedit external now, or after v1 is written into it?**
   The external is stale by 13772 B.
3. **Commit?** The clean (−230 lines) on `fix/samples-query-script`, and/or this handoff + the 11
   other untracked record files in the main tree. Nothing is committed. (Push scope is
   `prom-resp-handoff` only; you push.)
4. Carried forward, undecided: the three original-query defects — (a) follow `file_sync.linked_id`
   for LINK syncs, (b) return dc1 as well as dc2, (c) the duplicated `src.partner_id=srcfs.partner_id`
   + missing `fa.partner_id=fs.partner_id`; whether to fold the DB-structure findings into
   `docs/ff8tests_inquiry_method.md`; a MobaXterm path for a real setX log so `ffm8_report.py`'s four
   2026-06-21 fixes can finally be exercised.
