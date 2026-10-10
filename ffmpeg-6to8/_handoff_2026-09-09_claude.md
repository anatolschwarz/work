# Handoff — 2026-09-09 — Claude Code (Opus 5)

Supersedes `_handoff_2026-09-08_claude.md` as the resume entry point. That file stays for its
§"Query review — answer carried forward" (the verbatim 3-part answer + the 4 candidate routes) and
its §"Walkthrough summary — 2026-09-09" (8 numbered points). Read those two sections there; do not
re-derive them.

**The decision now on the table:** whether and how to restructure the sample-selection query in
`qqq_ffm8.sh`. The provenance route is no longer a hypothesis — it is proven (below).

---

## What shipped this session

### 1. The `batch_job_sep` provenance route is PROVEN

Probe run on entry **`1_ti41hx62`** (ingested 2026-09-08 23:34, i.e. inside retention),
2026-09-09 06:46:37 EDT. Output persisted at **`_probe_batch_job_sep_2026-09-09.res`** in this
folder (9834 B) — the `/tmp/kaltura-fetch/` copy dies on reboot.

**Join shape confirmed** exactly as read from kaltura-server 23.6.0:

| column | value | meaning |
|---|---|---|
| `object_id` | the **output** flavor asset id | `kJobsManager.php:601` |
| `object_type` | `4` | `BatchJobObjectType::ASSET` |
| `job_type` | `0` | `BatchJobType::CONVERT` |
| `data` | PHP `serialize()` of `kConvertJobData` | `BatchJob.php:537` |

Five CONVERT rows on the entry, one per output flavor (`1_iilm551g`, `1_qa1vs72b`, `1_9fqxvjyr`,
`1_2kwtvak1`, `1_wb9pwfp4`), all naming the **same** source.

**`data` carries real provenance**, not a path guess. Verbatim from the Q6d blob (job 34539281923's
sibling, job `34539284273`, output `1_iilm551g`):

```
O:15:"kConvertJobData":24:{
  s:33:"\0kConvartableJobData\0srcFileSyncs";a:1:{i:0;O:25:"kSourceFileSyncDescriptor":7:{
    s:38:"\0kFileSyncDescriptor\0fileSyncLocalPath";
      s:71:"/nvp1-kalt-ovp-content/entry/flavors/hx/62/1_ti41hx62_1_1x3bgik1_11.mp4";
    s:38:"\0kFileSyncDescriptor\0fileEncryptionKey";N;
    s:38:"\0kFileSyncDescriptor\0fileSyncRemoteUrl";
      s:136:"http://ny-www.kaltura.com/index.php/extwidget/servefile/id/58484013353/hash/…/objectid/1_1x3bgik1/f/f.mp4";
    s:42:"\0kFileSyncDescriptor\0fileSyncObjectSubType";i:1;
    s:50:"\0kSourceFileSyncDescriptor\0actualFileSyncLocalPath";
      s:71:"/nvp1-kalt-ovp-content/entry/flavors/hx/62/1_ti41hx62_1_1x3bgik1_11.mp4";
    s:34:"\0kSourceFileSyncDescriptor\0assetId";s:10:"1_1x3bgik1";
    s:40:"\0kSourceFileSyncDescriptor\0assetParamsId";i:0;}}
  …
  s:38:"\0kConvertJobData\0destFileSyncLocalPath";
    s:71:"/nvp1-kalt-ovp-content//entry/flavors/hx/62/1_ti41hx62_1_iilm551g_1.mp4";
  s:37:"\0kConvertJobData\0logFileSyncLocalPath";
    s:79:"/nvp1-kalt-ovp-content/entry/flavors/hx/62/1_ti41hx62_1_iilm551g_1.mp4.conv.log";
  s:30:"\0kConvertJobData\0flavorAssetId";s:10:"1_iilm551g";
  s:36:"\0kConvertJobData\0conversionProfileId";i:4993281;
  s:32:"\0kConvartableJobData\0mediaInfoId";i:9816086583;
  s:41:"\0kConvartableJobData\0flavorParamsOutputId";i:8775103613;
}
```

Four things the blob hands over for free, all in one row:

1. **`assetId`** — the source asset id itself (`1_1x3bgik1`). True provenance; ends the entry_id guess.
2. **`fileSyncLocalPath` / `actualFileSyncLocalPath`** — the resolved source path (dc2 here).
3. **`destFileSyncLocalPath`** — the output path (replaces the `fs.file_path` join).
4. **`logFileSyncLocalPath`** — the prod `.conv.log` path, which was previously a separate hunt.

Also inside: `fileSyncRemoteUrl` (servefile URL bearing the dc2 `file_sync.id` `58484013353`),
`mediaInfoId` (a real duration source, vs the `size*8*1.024/bitrate` approximation),
`flavorParamsOutputId`, `conversionProfileId` (→ the CC4 `overloadParams` question).

`\0` = the NUL byte PHP puts around the declaring class name for a **private** property. SQL
`locate()`/`substr()` must therefore match the **bare** property name, never `class::prop`.

Non-CONVERT job types seen on the same entry, for orientation: `job_type` 10 (`object_type=1`,
i.e. entry-scoped), 14 (`object_type=4`, has `srcFileSyncs`), 11 (`object_type=4`, post-convert).
Only `job_type=0` was probed for content.

### 2. Retention is a date-window constraint, not a disqualifier

**User-supplied fact:** `batch_job_sep` is a huge table and is **periodically cleared**. That, not
any defect in the route, is why setX-era rows are gone while a 2026-09-08 entry still has them.

Measured bounds (Q7/Q7b, 2026-09-09): oldest surviving row `34000000002` @ **2026-06-10 15:07:09**;
newest ≈ now. So ~91 days at this moment. **The window slides — re-probe Q7 every run; never hardcode.**

setX's window was `START='2026-01-01'` / `FINISH='2026-06-01'` — entirely outside retention. The
original CC1 test case (entry `1_lm9tt3i1`, output `1_ydfppz93`, created 2026-05-01) returned zero
Q6 rows for exactly this reason, ~40 days before the oldest surviving row.

Consequence for the fix: **`START`/`FINISH` in `qqq_ffm8.sh` must sit inside the retention window.**

### 3. Route table, revised

| route | forward selection (new samples) | retro-explaining setX rows |
|---|---|---|
| **`batch_job_sep` provenance** | **primary** — `assetId` + resolved src path, plus dest path, log path, mediaInfoId | dead (rows purged) |
| prod `.conv.log` (literal `-i` arg) | redundant — the blob already yields `logFileSyncLocalPath` | **the only route** |
| single-`is_original`-entries-only | **invalid** — `is_original` is mutable/demotable (walkthrough #1) | invalid |
| Q5 heuristic (earliest-created `is_original`) | fallback only, if a sample must come from outside retention | fallback only |

### 4. Permission allowlist

`work/.claude/settings.local.json` → `permissions.allow`, two entries appended (merged, now 24;
JSON validated with `python3 -c "import json…"` — `jq` is absent in this WSL):

```
Bash(curl -sS -o /tmp/kaltura-fetch/qqq*)
Bash(curl -s http://www.kaltura.com/content/shared/tmp/qqq*)
```

**instruction-refresh needed no settings change.** The existing global rule
`Bash(/home/anatolschwartz/CodeRoot/tools/instruction-refresh/instruction-refresh-counter.sh:*)`
already covers it; the prompts were caused by my prefixing the call with `bash `. Invoke the script
**directly**, no `bash ` prefix.

---

## What's still in flight

- **`qqq_ffm8.sh` restructure — not started.** The route is chosen (proven), the rewrite is not
  written. Part 2 of the file (the original query, below the `# original` banner) is still
  byte-identical to `ef6e531` and untouched.
- **Probe part 1** (Q0–Q7b) is disposable scaffolding, still uncommitted. Q4 is proven dead
  (`command_lines` holds `__inFileName__` placeholders); Q5 is now demoted to fallback; Q6/Q6b/Q6c/Q6d
  have served their purpose.
- **All record files in this folder remain untracked/uncommitted**, including the new
  `_probe_batch_job_sep_2026-09-09.res` and this handoff.

## Where the work lives

| what | where |
|---|---|
| branch | `fix/samples-query-script` |
| worktree | `/home/anatolschwartz/CodeRoot/_zbale_/samples-query` (of the `work` repo) |
| file under work | `ffmpeg-6to8/qqq_ffm8.sh` in that worktree — modified, uncommitted (189 lines, 11111 B) |
| base commit | `ef6e531` "ffmpeg-6to8: add qqq_ffm8.sh from remote" (pristine 1856-byte original) |
| coedit binding | anchor = worktree file; external = `/mnt/c/Users/anatol.schwartz/Downloads/MobaXterm/RemoteFiles/67016_2_0/qqq_ffm8.sh` |
| kaltura server source 23.6.0 | `/home/anatolschwartz/CodeRoot/_zbale_/kaltura-server/` — reboot-proof |
| probe output | `ffmpeg-6to8/_probe_batch_job_sep_2026-09-09.res` (this folder) |

Worktree `git status --short`: `M ffmpeg-6to8/CLAUDE.md`, `M _handoff_2026-09-01.md`,
`M _handoff_2026-09-02.md`, `M _handoff_2026-09-08_claude.md`, `M ffmpeg-6to8/qqq_ffm8.sh`.

MobaXterm temp ids rotate (`66996_2_0` → `67016_2_0` this session): re-`coedit bind` each session.

---

## Watch-outs

- **Retention slides.** Any query using `batch_job_sep` must probe the oldest surviving row in the
  same run and clamp its date window to it. A hardcoded `2026-06-10` will silently rot.
- **PHP private props serialize with NUL-delimited keys.** Match the bare property name in
  `locate()`/`substr()`. Matching `kSourceFileSyncDescriptor::assetId` finds nothing.
- **The route is proven on ONE entry, and that entry is simple** — a single `is_original` asset, all
  five CONVERT jobs naming the same source. It has **not** been shown to disambiguate a genuine
  multi-source entry (the CC1 shape), because no such entry survives inside the retention window yet.
  Confidence in the join shape and blob contents: **High** (read from source + observed).
  Confidence that it resolves the CC1 ambiguity: **Med** — mechanically it must (the source asset id
  is recorded per job), but unobserved on a multi-source case.
- **`assetParamsId` was `i:0`** on all five rows here — an ingest source carries no flavor params. Do
  not treat a `0` as missing data.
- `flavor_asset` **status 4** = NOT_APPLICABLE, not an error: Q0 shows three such outputs
  (`1_057cie7i`, `1_66peezve`, `1_7852lfoj`) with 0x0 / NULL codec. They are legitimately unproduced
  flavors, not failures.
- Everything already in `CLAUDE.md` §Traps still applies — in particular
  `results.csv` diff pairs read **prod − ours**, the VMAF gate is **undirected**, and
  `TestBench.11` returns **HTTP 200 with a 0-byte body** for missing paths.
- Process, reaffirmed: **never `coedit export` without asking first**; edit `qqq_ffm8.sh` with
  targeted edits only (a whole-file write once silently altered the "original" part); `jq` is absent
  — use `python3 -c "import json…"`.

---

## Open questions for the user

1. **Restructure `qqq_ffm8.sh` now, and how far?** The minimal version replaces the
   `src.entry_id = fa.entry_id` pairing with a `batch_job_sep` join and clamps `START`/`FINISH` to
   retention. The maximal version also takes `destFileSyncLocalPath`, `logFileSyncLocalPath` and
   `mediaInfoId` from the blob, dropping the `file_sync fs` and `flavor_params_output` joins
   entirely. Which?
2. **Sample date window.** Retention currently starts 2026-06-10. Accept "samples must be ≤ ~90 days
   old", or keep an out-of-retention tier served by the `.conv.log` route?
3. **Three query defects raised earlier, still undecided** — fix in the same pass or leave?
   (a) follow `file_sync.linked_id` for LINK-type syncs (walkthrough #5);
   (b) return dc1 paths as well as dc2 (walkthrough #2 — prod may encode from either);
   (c) the duplicated `src.partner_id=srcfs.partner_id` + missing `fa.partner_id=fs.partner_id`
   (walkthrough #7).
4. **Commit?** The probe (`qqq_ffm8.sh` part 1) on `fix/samples-query-script`, and/or
   `_probe_batch_job_sep_2026-09-09.res` + this handoff + the `settings.local.json` allowlist edit.
   Nothing has been committed. (Push scope is `prom-resp-handoff` only; you push.)
5. Carried forward, unchanged: whether to fold the DB-structure findings into the committed
   `docs/ff8tests_inquiry_method.md`, and a MobaXterm path for a real setX log so `ffm8_report.py`'s
   four 2026-06-21 fixes can finally be exercised.
