# Handoff — 2026-09-08 — Claude Code (Opus 5)

Supersedes `_handoff_2026-09-02.md` as the resume entry point.

**Next thing to discuss:** the §"Query review — answer carried forward" section at the bottom of this
file. It is the verbatim answer to the user's three questions (what qqq does / does it make sense /
is there a better way) and the decision to be taken is which of the four fix routes to adopt.

---

## Phase context

setX was the **testing-route calibration phase**, not a qualification of FF8 — no ship verdict was
or could be reached from ~50 samples. The project has moved to **fixing the sample selection**
before the full-steam test phase. The user's framing:

> CC1, CC2 are the major 'trouble' makers in setX. it caused by the same problem (i think) in the db
> query that extracted the samples for setX. the 'setup' that coz'ed this is very common. we need to
> fix it, before moving from 'inquiry study and calibration' phase into full steam test phase.

So: `qqq_ffm8.sh` is the sample-selection query, and it is the object of work now.

## Where the work lives

| what | where |
|---|---|
| branch | `fix/samples-query-script` |
| worktree | `/home/anatolschwartz/CodeRoot/_zbale_/samples-query` (of the `work` repo) |
| file under work | `ffmpeg-6to8/qqq_ffm8.sh` in that worktree — **modified, uncommitted** (+84 lines) |
| base commit | `ef6e531` "ffmpeg-6to8: add qqq_ffm8.sh from remote" (the pristine 1856-byte original) |
| coedit binding | anchor = the worktree file; external = `/mnt/c/Users/anatol.schwartz/Downloads/MobaXterm/RemoteFiles/66996_2_0/qqq_ffm8.sh` |
| kaltura server source 23.6.0 | `/home/anatolschwartz/CodeRoot/_zbale_/kaltura-server/` — **reboot-proof**, no longer `/tmp` |

MobaXterm temp ids rotate: re-`coedit bind` at the start of each session.

## File shape — `qqq_ffm8.sh`

Two parts separated by a bare `exit`:

- **part 1** = my probe (Q1–Q5). Single entry, no `rand()`, no date windows. Disposable scaffolding.
- **part 2**, under a `####…` / `# original` banner = **the untouched original query**, byte-identical
  to `ef6e531`. Verified. Do not let an editor reflow it.

The Q1…Q5 labels are mine, invented for this probe, not Kaltura terms:

| label | what it asks |
|---|---|
| Q1 | every `is_original=1` asset of the entry, **any** status |
| Q2 | every `file_sync` row for those assets, any status/dc/original |
| Q3 | the tested output flavor + its `flavor_params_output.command_lines` |
| Q4 | pair source→output by matching the source path inside `command_lines` — **returned nothing** |
| Q5 | the replacement rule: earliest-created `is_original` asset + its surviving dc=2 path — **works** |

Column abbreviations in the probe output: `dc` = datacenter id, `sub` = `file_sync.object_sub_type`
(1 = asset file, 2 = convert log), `ver` = version, `orig` = `file_sync.original`.

## The test case — proven end to end

Entry `1_lm9tt3i1`, output asset `1_ydfppz93` (640x360, 18 s). setX row s7. `results.csv` row 7:
`FAIL / FAIL / PASS`, `VMAF:BAD prod 80.573 vs ff8 92.881 (ff6 92.907 — mirrored; prod outlier)`.

Two `is_original=1` assets on the entry (Q1, run 2026-09-08):

| asset | status | ver | format | codec | WxH | size(KB) | created |
|---|---|---|---|---|---|---|---|
| `1_fu52lvnk` | **3 DELETED** | 11 | webm | v_vp9 | 1280x720 | 3776 | 00:01:17 |
| `1_r6n6ghih` | 2 READY | 1 | isom | avc1 | 1280x720 | 4307 | 00:01:33 |

- **Correct source** (what prod encoded): `entry/flavors/t3/i1/1_lm9tt3i1_1_fu52lvnk_11.webm`
- **Wrong source** (what setX encoded): `entry/flavors/t3/i1/1_lm9tt3i1_1_r6n6ghih_1.mp4`

`file_sync` rows for the webm (Q2) — **neither is READY**:

| fs_id | ver | original | status | dc | sub | path |
|---|---|---|---|---|---|---|
| 57483883632 | 11 | 1 | **4 PURGED** | 1 | 1 | `/web//content/r77v1/entry/data/3772/806/…webm` |
| 57483883642 | 11 | **0** | **3 DELETED** | 2 | 1 | `/nvp1-kalt-ovp-content/entry/flavors/t3/i1/…webm` |

The user confirmed the object is still live in S3:
`s3://nvp1-kalt-ovp-content/entry/flavors/t3/i1/1_lm9tt3i1_1_fu52lvnk_11.webm`,
`2026-05-01 00:01:29  3867034` bytes. (3776 KB × 1024 = 3 866 624 ≈ 3 867 034 — the row matches the
object.) So **`file_sync.status=3` does not mean the bytes are gone.**

`file_sync` status constants, verified in `alpha/lib/model/FileSync.php:18-22`:
`-1 ERROR, 1 PENDING, 2 READY, 3 DELETED, 4 PURGED`.
`flavor_asset` status constants, `alpha/lib/model/asset.php:16-61`:
`-1 ERROR, 0 QUEUED, 1 CONVERTING, 2 READY, 3 DELETED, 4 NOT_APPLICABLE, 5 TEMP, 6 WAIT_FOR_CONVERT,
7 IMPORTING, 8 VALIDATING`. **There is no status 200** — a `status!=200` predicate is a no-op.

## Q5 — the rule that returned the right file

Verified output, 2026-09-08 07:01 EDT:

```
--Q5  entry       out_asset   src_asset   src_status src_ver fs_status fs_dc src_path
      1_lm9tt3i1  1_ydfppz93  1_fu52lvnk  3          11      3         2     /nvp1-kalt-ovp-content/entry/flavors/t3/i1/1_lm9tt3i1_1_fu52lvnk_11.webm
```

Rule: among the entry's `is_original=1` assets take the **earliest `created_at`** (any status); take
its `file_sync` with `object_sub_type=1`, `dc=2`, `status in (2,3)`, `file_path is not null`,
**ignoring `file_sync.original`**; `order by src.created_at, srcfs.version desc limit 1`.

**It is a heuristic, not provenance.** It happens to be right here; nothing guarantees the earliest
`is_original` asset is what the encoder was handed.

## Watch-outs discovered this session

- **`flavor_params_output.command_lines` is not provenance.** It is a PHP-serialized map keyed by
  ffmpeg-version id (`a:3:{i:92;…i:2;…i:99;…}`) whose command strings carry `__inFileName__` /
  `__outFileName__` **placeholders**, never a resolved path. Q4's `like` match therefore returns
  zero rows. Any plan that reads the real input out of this column is dead.
- **`flavor_asset` carries no parent/source FK** — provenance is simply not recorded on the asset.
- **A `file_sync` row with `status=3 DELETED` can still resolve on S3** (proven above). Filtering on
  `status=2` is what loses the true ingest.
- **`file_sync.original=1` also loses it** — the surviving dc=2 copy of the webm has `original=0`.
- Path partition rule holds again on a 6th id: `1_lm9tt3i1` → `t3/i1` (last 4 chars, split 2/2).

## Process constraints reaffirmed by the user this session

- **Never `coedit export` without asking first.** Ask a direct question and wait for the answer.
- **No pseudo-offer phrasing** ("say the word", "let me know", etc.). Ask a question or stay silent.
- **Explain every abbreviation** on first use. The Q1/Q2/… labels were opaque to the user.
- Edit `qqq_ffm8.sh` with targeted edits, never a whole-file rewrite — a whole-file write once
  silently altered the "original" part (trailing whitespace) and had to be reverted from `ef6e531`.

---

## Query review — answer carried forward (the next thing to discuss)

> Verbatim reply to: *"do u understand what that query do? does the way qqq does it make sense? is
> there a better way?"*

**1. What qqq does**

Picks a random ~25% slice of ingest ("source") assets updated in a date window, then for each one
emits every non-original ready flavor asset **of the same entry**, with: the source's storage path,
the flavor's storage path, the flavor's `command_lines`, a derived duration, and codec/format/size
columns. That's the (source → prod-output) pair list the bench re-encodes with FF8 and compares.

**2. Does the way it does it make sense?**

The shape is right; the source↔output pairing is wrong. Defects, worst first:

- **Pairing is `src.entry_id = fa.entry_id` only.** No provenance link, so on any entry with more
  than one `is_original` asset the query pairs the output with whichever source happens to survive
  the filters. That *is* CC1/CC2.
- **`src.status=2`** — the real ingest is often status 3 DELETED (as here), so it is filtered out and
  its replacement is substituted silently.
- **`srcfs.original=1`** — the surviving copy of that ingest has `original=0` (this entry), so this
  predicate discards it too.
- **No `srcfs.dc` filter** while the output has `fs.dc=2`, so a source path can come from dc=1
  (`/web/content/...`, not S3) — mixed storage in one row.
- **Date windows on `srcfs.updated_at` / `fs.updated_at`** cut on file-sync mtime, which has no
  relation to when the source was ingested; older sources get dropped.
- **`src.partner_id = srcfs.partner_id` appears twice** (once as itself, once where
  `fa.partner_id = fs.partner_id` was presumably intended) — so the fa↔fs pair is unconstrained on
  partner.
- Duration from `size*8*1.024/bitrate` instead of `media_info.duration` — approximate.
- `rand()<0.25` scans all of `flavor_asset` before any narrowing — cost, not correctness.

**3. Better ways, strongest first**

- **`batch_job_sep.data`** — the convert job's serialized `kConvertJobData` carries `srcFileSyncs` →
  `fileSyncLocalPath`, keyed by `object_id` = the output flavor asset id, `object_type` = ASSET,
  `job_type` = CONVERT. That is the actual input path the encoder was given: real provenance, in the
  DB. *Unverified whether rows this old (2026-05) are still retained — Confidence: Med.* Worth one
  probe query.
- **The prod `.conv.log`** (`file_sync` `object_sub_type=2`, path already returned by Q2) records the
  literal `-i` argument. Authoritative, but needs an S3 read per row rather than SQL.
- **Exclude ambiguous entries from the sample**: require the entry to have exactly one `is_original`
  asset (`group by entry_id having count(*)=1`) and no `file_sync.linked_id`. For a random sample you
  lose nothing you need, and CC1/CC2 become impossible by construction. Cheapest correct fix.
- **Q5's rule** (earliest-created `is_original`, any status; its dc=2 `sub_type=1` sync with status 2
  or 3) only as a fallback when multi-source entries must be kept — it is a heuristic, not
  provenance.

`command_lines` is not a route: it stores `__inFileName__` placeholders, per Q3/Q4.

### Evidence for the `batch_job_sep` route

- `alpha/config/schema.xml:533` — `<table name="batch_job_sep" phpName="BatchJob">`; columns include
  `job_type`, `job_sub_type`, `object_id` (varchar), `object_type`, **`data` (longvarchar)**,
  `entry_id`, `partner_id`, `created_at`, `dc`, `custom_data`.
- `alpha/apps/kaltura/lib/batch2/model/kConvartableJobData.php:11,54,61,67` — private
  `$srcFileSyncs`, `$srcFileSyncLocalPath`, `$actualSrcFileSyncLocalPath`, `$srcFileSyncRemoteUrl`;
  they are packed into a `kSourceFileSyncDescriptor` (lines 74-80).
- What is **not** verified: retention of 2026-05 rows, and whether `data` for a CONVERT job actually
  serialises the descriptor's path (vs. only the file-sync id). One probe query settles both.

---

## Walkthrough summary — 2026-09-09

1. `is_original` is mutable/demotable — not a valid filter (code sites verified)
2. dc1 (`/web/…/entry/data/<num>/<num>/`, temp shared storage) → dc2 (`entry/flavors/<pp>/<qq>/`, S3)
   lifecycle; prod may encode from either
3. Ambiguity detector: `count(*)>1` on `is_original=1` per entry. Status identifies removed vs live,
   at any N. It never identifies the encode input. That needs provenance.
4. Path deduction: basename from any `file_sync` row + `<pp>/<qq>` from the entry id — and where it
   breaks
5. `file_sync.file_type` 1 FILE / 2 LINK / 3 URL / 4 CACHE; LINK must be followed via `linked_id`;
   must be supported, not excluded
6. `object_type=4` + `sub_type` 1/2 are the only relevant file_sync types
7. The duplicated `src.partner_id=srcfs.partner_id` (L103/L107) = dead predicate + missing
   `fa.partner_id=fs.partner_id`
8. Transcoding from the promoted source is a valid flow that must be supported; the resolver can't
   assume either role

NOTE (CC2, not the current topic): CC2 paths mismatch on **both** entry and asset
(s40, `1_gc18dapy` → `1_nbze5w4c`)

---

## Open questions for the user

1. Which fix route for the pairing — `batch_job_sep` provenance, `.conv.log` provenance,
   single-source-entries-only, or Q5's heuristic? (Or: probe `batch_job_sep` first and decide after.)
2. Commit the current `qqq_ffm8.sh` probe on `fix/samples-query-script`, or keep it uncommitted
   scaffolding until the real fix lands?
3. Still owed from earlier handoffs, unchanged: whether to fold the DB-structure findings into the
   committed `docs/ff8tests_inquiry_method.md`, and a MobaXterm path for a real setX log so
   `ffm8_report.py`'s four 2026-06-21 fixes can finally be exercised.
