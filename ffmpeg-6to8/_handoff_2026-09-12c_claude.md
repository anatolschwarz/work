# Handoff 2026-09-12c — CC1 closed against v1; version condition added

Supersedes `_handoff_2026-09-12b_claude.md` as the resume entry point. That file remains the
reference for the driver probe and the 9 dropped entries at `limit 100`.

## 1. CC1 is DONE — v1 extracts prod's real conversion input

**The finding.** v1's provenance route (`batch_job_sep` blob paths) returns the file prod actually
fed to ffmpeg, on **20/20** CC1 entries. The old asset-row route returns the promoted asset's path
on 10 of those 20 — that *is* CC1, and v1 does not reproduce it.

Method: the CC1 detector probe (`flavor_asset` `type=1 and is_original=1`, group by entry, `having
count(*)>1`, `limit 20`) named 20 entries, all `n_orig=2`. Those 20 were force-selected in v1's
driver derived table; v1 returned 24 rows / 20 entries, clean. A second probe then reproduced the
**old** route on the same 20 — `is_original=1 and status!=3` joined to `file_sync` — and its path
was compared against v1's `src_path` (col 5) and `b_src_path` (col 20).

| group | n | probe asset vs v1 source | src_st | reading |
|---|---|---|---|---|
| `0_` ids (all partner 1449362) | 10 | **same asset** | 2 | no promotion happened; nothing for the old route to get wrong |
| `1_` ids (distinct partners) | 10 | **different** — probe returns v1's *output* asset | 3 | promotion happened; the old route names the promoted file, v1 names the deleted ingest |

On the 10 `1_` entries the probe's asset is byte-identical to v1's output asset and output path.
The deleted ingest (`src_st=3`, `src_prm=0`) is what prod encoded; v1 names it correctly.

**5 of the 10 `1_` entries carry the asset id in the source path**, which confirms the blob's
`flavorAssetId` against the blob's own path independently — same asset id in both, `version=11`,
and it is the `status=3` asset:

| entry | v1 src_path | v1 src asset |
|---|---|---|
| 1_0006mfjp | `…/1_0006mfjp_1_y4soo75p_11.mp4` | 1_y4soo75p |
| 1_001einaz | `…/1_001einaz_1_37tw8yh5_11.mp4` | 1_37tw8yh5 |
| 1_001qikc4 | `…/1_001qikc4_1_w8khsf5d_11.webm` | 1_w8khsf5d |
| 1_001xwg3q | `…/1_001xwg3q_1_emidgcgz_11.mp4` | 1_emidgcgz |
| 1_002cvzxf | `…/1_002cvzxf_1_tt8wij94_11.MP4.mp4` | 1_tt8wij94 |

The other 5 (`1_0003rxdy`, `1_00210v1h`, `1_0026i86v`, `1_0029xmt5`, `1_002uk53i`) are the
`_import` form — no asset id in the path, so the path alone does not confirm the id.

**Walked example, `1_0003rxdy`:** v1 source `1_1lscxktp`, `src_path` == `b_src_path` ==
`/nvp1-kalt-ovp-content//entry/flavors/rx/dy/1_0003rxdy_import.mp4`. v1 output `1_h4ygoj1s`
(`flavor_params_id=487091`, `is_original=1`, `status=2`) — the promoted source. The old-route probe
returns `1_h4ygoj1s`'s path. v1's `_import` path is the correct one.

**Both probes and the 20 forced ids have been removed from the anchor.** The CC1 detector remains in
the file, remarked out (lines 11-22).

### Out of scope, per the user — do not reopen unbidden
- Whether the deleted ingest's file still exists on storage (v1 has no `file_sync` check on the
  source, so nothing verifies the path is fetchable).
- The CC1 detector's `limit 20` truncated the list, so the window's true CC1 count is unknown —
  20/20 is a spot check, not coverage.

## 2. `faAst.version = fs.version` added to v1 — verified correct, costs nothing

New line in v1's `where`:

```sql
and faAst.id=fs.object_id and faAst.partner_id=fs.partner_id and faAst.version=fs.version
```

Verified two independent ways in the server source:
- **Write key.** `asset::getSyncKey($sub_type)` → `getVersionForSubType($sub_type)`
  (`alpha/lib/model/asset.php:320`); for `object_sub_type=1` (SUB_TYPE_ASSET) it returns
  `getVersion()` **verbatim** (`:328`). CONVERT_LOG (sub_type 2) uses `getLogFileVersion()` (`:331`)
  — a different column, so the pin is only valid for sub_type 1, which is what v1 filters on.
- **No orphan bump.** In `kFlowHelper.php`, `incrementVersion()` (`:903-905`) and the sync creation
  (`:921-923` → `:989`/`:1000`/`:1004`/`:1013`) are gated by the **same**
  `if($data->getDestFileSyncLocalPath())`, and `$syncKey` is built after the save (`:914`), so it
  reads the already-incremented version. No version bump can exist without a matching sync.

**Cost: zero.** All 1860 rows of the current run carry `ast_ver|fs_ver` = `1|1`.

## 3. Current v1 run — 2026-09-12 07:40:41 EDT

Persisted as `_probe_v1_verscond_2026-09-12.res` (4728123 B) — the `/tmp` copy dies on reboot.

- 1860 rows / **867 entries**, 2.492 s, no ERROR, 24 columns.
- Prior run (pre-version-condition) was 1859 / 866 — so **+1 row, +1 entry**, not a loss. The
  version condition dropped nothing.
- `engine` (`bjc.job_sub_type`): 92 CHUNKED_FFMPEG × 1728, 2 FFMPEG × 132.
- `ast_ver|fs_ver|fo_astver` = `1|1|0` on all 1860 rows.

Anchor 5050 B, coedit pair **in sync** (`67910_2_0`).

## 4. `fo.flavor_asset_version` (col 24 `fo_astver`) is dead weight

It correlates to `asset.version` **at flavor_params_output row-creation time**, which for flavors is
`0` — and nothing ever updates it. 4 write sites, all `$asset->getVersion()`:
`kBatchManager.php:127` (createFlavorAsset), `:171` (createErrorFlavorAsset),
`kBusinessPreConvertDL.php:184` (thumb, after increment), `:1819`/`:1869` (source-flavor).
`kBatchManager.php:51` has `incrementVersion()` commented out and `:61` does `setVersion(0)`. The
asset increments later at `kFlowHelper.php:904`; the params-output column is never touched again.
Read only as an exact-match predicate at `assetParamsOutputPeer.php:72,89-91`; **zero**
business-logic callers of `getFlavorAssetVersion()`. Also `asset.php:119-126` `copyToEntry` copies
the row without re-setting the version, unlike the mediaInfo copy at `:134`.

Consistent with the run: `fo_astver=0` on all 1860 rows. **Removal offered, not decided.**

## 5. `file_sync.flavor_asset_version` does not exist

Claimed in an earlier turn, then disproven: `alpha/config/schema.xml` has exactly **2** hits for
`flavor_asset_version` — `:1325` (inside `media_info`) and `:1379` (inside `flavor_params_output`).
`file_sync` starts at `:1229`, has `version`, has no `flavor_asset_version`. Do not cite that column.

## 6. Retracted this session

- **"actualFileSyncLocalPath is what the encoder read."** Name-based inference; no code or convert
  log was checked. What is actually established: both job blobs carry the same path string.
- **"A setY run would resolve `…_1_h4ygoj1s_1.mp4`."** Rests only on the project record's CC1
  definition, not on any harness code read this session (`test_ffmpeg8.php` was not present in
  `/tmp/kaltura-fetch`). **Unverified, Confidence: Med.**
- **"10 of 20 failed."** Backwards. The DIFF is the old route reproducing CC1, not v1 breaking.

## 7. State

- Anchor `_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh` 5050 B — not a git repo, not committed.
- `work/ffmpeg-6to8`: `CLAUDE.md` modified; all `_handoff_*`, `_findings_*`, `_rootcause_*`,
  `_probe_*` files still **untracked**. Nothing committed this session.
- Carried over, undecided: remove `fo_astver`; whether to restore `rand()` for the 1m window target;
  the `left join` diagnostic to name the stage dropping the 9 entries at `limit 100`; the 310
  `_import` + 2 CC2 rows disposition; the 134 dropped entries at `limit 1000`; the one-row-per-entry
  post-processing pass (explicitly "not for v1"); whether v1 needs version pins on `fo`/`bjc`; where
  the driver-selection reasoning gets promoted in `docs/`.
