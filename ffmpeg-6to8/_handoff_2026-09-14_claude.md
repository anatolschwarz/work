# Handoff 2026-09-14 — the bjc→c5 swap, §3.3 recovery script, post-processing defined

Continues `_handoff_2026-09-13b_claude.md` (V2 §3.1/§3.2 built and run). That file stays the record for
the driver + chunk scripts and the harness boundary; this one carries the swap, the recovery script,
and the V2 drop set.

## 1. What shipped

### The `bjc`→c5 swap — executed and verified in production

The two `batch_job_sep` blob path extractors were **exchanged** in `samples_chunk.sh`:

| col | before | now |
|---|---|---|
| c5 `src_path` | `bjp` / `inputFileSyncLocalPath` | **`bjc` / `actualFileSyncLocalPath`** |
| c21 `b_src_path` | `bjc` / `actualFileSyncLocalPath` | **`bjp` / `inputFileSyncLocalPath`** |

Byte-neutral (4116 B before and after). The `bjp.data like '%inputFileSyncLocalPath\";s:%'` guard in
the `where` (L64) was **left in place** — it is still needed to resolve `faSrc.id`. c4 = `faSrc.updated_at`,
unchanged. Applied to Appendix B of the design doc as well, so the verbatim record matches the file.

**Rationale: `actualFileSyncLocalPath` is 100% nvp1/S3**, so the planned dc1→S3 path transform in
post-processing is no longer needed. **This is NOT a provenance claim** — "actual = what the encoder
read" was retracted in `_handoff_2026-09-12c_claude.md` §6 and stays retracted.

**Not applied to `qqq_ffm8.sh` (v1)** — the user said no. v1 keeps `inputFileSyncLocalPath` on c5.

**Verified in the real run.** `samples_chunk.res` (4732102 B, HTTP 200): 1861 lines = header + 1860
rows, 868 distinct col-1 values (867 entries + the header token), 26 tab fields on every line,
`route=bj` ×1860, `rca` empty ×1860, no mysql error.

| col | `/web/` (dc1) | nvp1 (S3) | empty |
|---|---|---|---|
| c5 `src_path` | **0** | 1860 | 0 |
| c21 `b_src_path` | **1548** | 312 | 0 |

Exactly inverted from the pre-swap run. c5==c21 on 312 rows. Persisted as
`_probe_v2chunk_postswap_2026-09-14.res`.

### §3.3 recovery — `samples_recover.sh` written (4746 B, +x, `bash -n` clean)

V2 stage 2b, the drops-recovery query on the fa/fs route, `route='asset'`.

```
bash samples_recover.sh "<id,id,...>" [start] [finish] [hdr]
```

`$1` = comma id list (the loop holds the dropped set in memory per §3.4.4 — **no per-chunk
dropped-ids file**); `$2`/`$3` = START/FINISH, defaults `2026-09-06`/`2026-09-11` **as in the other
two scripts**; `$4` = `hdr`.

Shape: the original `qqq` chain (`flavor_asset` src → `file_sync` → `flavor_asset` out → `file_sync`
→ `flavor_params_output`), **no `batch_job_sep`**, plus the one-hop LINK resolution
(`left join file_sync …l on …l.id=….linked_id` + `coalesce` on `file_root` *and* `file_path`) on both
the src and the out side. Same 26-column contract: c20 `engine` = `''`, c21 `b_src_path` = `''`
(bj is not joined), c22–c24 from `entry` as on the bj route, c25 = `'asset'`, c26 = `''`.

**The three §3.3 decisions were the user's**: input = comma list; **do not join bj's** on the recovery
route ("if there is another 'source' to retrieve col 20–24, I'll consider it"); c5 = the fa/fs asset-row
path with **CC1 accepted**, marked by `route=asset`.

**All five of the original's date conditions are in the `where`, verbatim** — this was restored after
they had been dropped on my own judgment:

| src | condition |
|---|---|
| `qqq_ffm8.sh` L77 | `src.updated_at>START and src.updated_at<FINISH` |
| L83 | `srcfs.updated_at>START and srcfs.updated_at<FINISH` |
| L86 | `src.created_at>START` (open-ended, **no FINISH**) |
| L87 | `fa.updated_at>START and fa.updated_at<FINISH` |
| L88 | `fs.updated_at>START and fs.updated_at<FINISH` |

**Not run.** §3.3.5 (the run test) is written into the doc but never executed.

### The V2 drop set — computed

1000 driver ids − 867 yielded = **133 drops**; yielded-not-in-driver = 0, so the set arithmetic closes.
Against v1's 133 (`_dropped133_ids_2026-09-12.txt`): **131 shared**. Only in v1: `0_6m7hslp9`,
`0_d2xyrrtw`. Only in v2: `1_bxsau7qr`, `1_tofslosj`. **The 2 differences are uninvestigated.**
Persisted as `_dropsv2_133_ids_2026-09-14.txt` (133 ids) and `_driver1000_ids_2026-09-14.txt`
(the 1000 driver ids).

### Doc edits (`docs/sample-extract-design-v2.md`, now 12214 B)

- Appendix B: the swap applied (L240 / L245) so the verbatim record matches the script.
- **§3.3.5 added** — run test: the §3.2.4 chunk's drops (driver ids minus the entry ids in the chunk
  CSV), header on; confirm 26 columns, `route=asset`, `engine`/`b_src_path` empty, count yielded vs
  still-dropped.
- **§2.7 Post-processing** — no longer TBD. One design paragraph: the joint CSV is reshaped for the
  harness (delimiter, path cleanup, the two raw `custom_data` columns, duplicate management).
- **§3.8 renamed "Open" → "Post-processing"**, holding the five implementation items:

```
  3.8.1 Delimiter: tab → `~` (the harness `test_ffmpeg8.php` splits on `~`).
  3.8.2 Remove the doubled `//` in paths.
  3.8.3 c23 `root_raw` — extract the value out of the truncated `custom_data` slice, or drop the column.
  3.8.4 c24 `repl_raw` — same.
  3.8.5 Manage duplicates: duplicate rows on the same asset id → collapse to a single row;
  multiple assets per entry → keep up to N random assets per entry (e.g. 2).
```

  The old 3.8.1 ("Define post-processing (§2.7)") is gone. **§1 and §2 are the user's own text — 2.7's
  paragraph is mine, written at the user's instruction; do not rewrite the rest.**

### coedit

| binding | external | state |
|---|---|---|
| `samples_chunk.sh` | `132896_2_0` | **in-sync, 4116 B** (exported after the swap) |
| `samples_recover.sh` | `132896_2_1` | **in-sync, 4746 B** (re-exported after the date restore) |
| `samples_driver.sh` | `1379420_2_0` | **external-missing** — stale dir, needs rebinding |

**The MobaXterm session dir rotated again: `920634_2_0` → `132896_2_x`.** Older handoffs cite stale ones.

## 2. Still in flight

- **§3.3.5 run test — not executed.** Inputs are ready: `_dropsv2_133_ids_2026-09-14.txt` (133 ids)
  and `/tmp/kaltura-fetch/drops.csv` (the same ids as a comma list, 1463 B).
- **`fa.partner_id=fs.partner_id` in `samples_recover.sh` L76 is not in the original `qqq`.** It is
  copied from v1's `faAst.partner_id=fs.partner_id`, so it is v1's form, not invented — but the
  original has **no** partner condition between `fa` and `fs` (its duplicate sits on `src`/`srcfs`).
  **Flagged, not fixed, no user decision.**
- **Appendix C** (drops processing query template) still **TBD** — `samples_recover.sh` belongs in it
  per the §3.3 pattern.
- §3.4 chunk loop (settled: python3, calling the bash scripts not `mysql` directly), §3.5 reporting,
  §3.5.2 anomaly set, §3.6 aggregation, §3.7 validation — not started.
- **Restore `rand()`** (§3.1.2) — still not done; `limit 1000` is not a sample.
- Nothing committed in either repo this session.

## 3. Watch-outs

- **§3.2.4's confirmation is partial and §3.7.1's target is still broken.** Confirmed on the post-swap
  run: 26 columns, `route=bj`, `rca` empty. **Not confirmed**: cols 1–24 vs
  `_probe_v1_verscond_2026-09-12.res` — c5/c21 now differ *by the swap*, and cols 20–24 already
  differed because the baseline carries an older layout (`b_src_path, engine, 1, 1, 0`). Two
  independent reasons the comparison cannot pass as written. **The user's call.**
- **The full non-equivalence list of `samples_recover.sh` vs the original `qqq`** (the user asserted
  non-equivalence three times before I stopped arguing and listed it). Dates are since restored, so
  items 7–10 no longer apply:
  1. Driver: the original's `flavor_asset` derived table (`is_original=1`, `rand()`, `EXCL_PARTNERS`,
     `fa.updated_at` window) → an entry-id list [spec §3.3.4] — **the biggest deviation; I missed it
     on the first pass**
  2. `join kaltura.entry e` added [mine — needed for c22–c24]
  3. c1 `src.entry_id` → `e.id` [consequence of 2]
  4. Cols 20–26 added [spec §3.3.3]
  5. LINK hop `srcfsl`/`fsl` + `coalesce` [spec §3.3.2]
  6. `!isnull(fs.file_path)` → `!isnull(coalesce(fs.file_path,fsl.file_path))` [spec]
  7–10. Four date windows dropped [**RESTORED**]
  11. `src.partner_id=srcfs.partner_id` (2nd occurrence) → `fa.partner_id=fs.partner_id` [mine, v1's
      form — see §2]
  12. `src.entry_id=fa.entry_id` → both joined on `e.id` [consequence]
  13. Comma joins → explicit `join` [mine]
- **The doubled drop rate is still unexplained** — 13.3% at `limit 1000` (133/1000) vs 25.7% at
  `limit 10000`.
- `/tmp/kaltura-fetch/` still holds `base19.txt`, `new19.txt` (4580365 B each), `d.ids`, `y.ids`,
  `drops.csv`, `small_test_uniq.*`. The three that mattered are now persisted (see §1). **The rest dies
  on reboot.**
- Process, unchanged: `chmod +x` every new script; `coedit` needs the **`bash ` prefix** and the
  binding **name**, not a path; **never `coedit export` without asking**; the counter takes **one**
  `--instruction-file` flag with a comma-separated list **and `--mode tokens --threshold 50000
  --show-status`** (a bare call errors with `--mode must be turns or tokens`, and without
  `--show-status` it is silent below threshold); **targeted edits only** on `qqq_ffm8.sh`;
  `_mynotes_*.md` are the user's — skip.

## 4. Open questions for the user

1. **`fa.partner_id=fs.partner_id`** in `samples_recover.sh` — keep v1's form, or drop it to match the
   original exactly?
2. **§3.7.1's validation target** — how to fix it, given both the baseline's older 20–24 layout and the
   c5/c21 swap.
3. **The 2 drop-set differences** (`0_6m7hslp9`/`0_d2xyrrtw` v1-only, `1_bxsau7qr`/`1_tofslosj`
   v2-only) — investigate or leave?
