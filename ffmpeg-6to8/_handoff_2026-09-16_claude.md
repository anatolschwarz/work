# Handoff 2026-09-16 — the 310 rca rows characterised against the date window

Continues `_handoff_2026-09-15_claude.md` (the 10K run, the recovery redesign, Appendix C/D). That
file stays the record for the pipeline state; this one carries only the rca/date-window analysis and
the two script edits made here.

## 1. What shipped

### The 310 non-`src_out_of_window` rca rows split against the window

The 10K recovery run (`rec_smp10K.csv`, 3468 rows / 3087 entries) breaks down on c26 as:

| c26 rca | rows | entries |
|---|---|---|
| `src_out_of_window` | 2629 | 2621 |
| `''` (usable) | 528 | — |
| `no_src` | 266 | 262 |
| `no_fo` | 23 | 3 |
| `no_out_asset` | 17 | 17 |
| `no_srcfs` | 4 | 4 |

`probe_linked.sh` was rewritten to re-run each failing stage **with the date terms removed** and
report the dates of the rows that do exist, per source asset for `no_src`. Result:

| rca | entries | in-window | out-of-window | no row to date |
|---|---|---|---|---|
| `no_src` | 262 | **1** | 260 | 1 |
| `no_fo` | 3 | **3** | 0 | 0 |
| `no_out_asset` | 17 | **11** | 0 | 6 |
| `no_srcfs` | 4 | **4** | 0 | 0 |

**In-window = the stage's candidate rows exist and are dated inside 2026-09-06..2026-09-11 on every
date term that stage carries.** The number is only a date measurement — in all four labels the
non-date conditions are what actually failed, so "in-window" says the date is not the reason, nothing
more. `no_fo`'s 3 are in-window *by definition*: `flavor_params_output` is joined on
`flavor_asset_id` only, with no date condition at all, so no date could ever exclude it.

The in-window ids, entry + asset:

```
no_src (1)
  1_pqryiw78  1_s5heds6y
no_fo (3 entries / 8 assets)
  1_9xrt7hqw  1_8m9ehu71 / 1_b5iybvfr / 1_h0oa4vkb / 1_iiepqfvv / 1_syy72wd3
  1_lqd2fdf0  1_1c0x41fv / 1_f8ezfyyv
  1_zlvr4ok1  1_mi8px8ns
no_out_asset (11, no asset id — the label fires because no output asset matched)
  1_0g4ef1pu 1_3smde643 1_8rew6rg9 1_djyywha6 1_lkoaplw5 1_mg4p0jt7
  1_oliegepq 1_pxcg49bz 1_szf9wm3t 1_vai813r4 1_yojtt3vx
no_srcfs (4, asset = the source asset)
  1_7ai44c0i  1_bqrrn59k
  1_anklp4az  1_8kq5nrxf
  1_t3tuvndc  1_lvdr3q95
  1_usbwhl2g  1_07vlu0uh
```

### What each label's rows actually look like

- **`no_src`** — 277 `is_original=1` assets over 261 entries (1 entry has none at all). **275 are
  `status=3`**, 1 is `status=-1`. **No entry anywhere in the 262 has an
  `is_original=1 status=2 type=1` row at any date** — the stage cannot be satisfied by widening the
  window. `created_at` is out of window on 276 of 277.
- **The 61-vs-1 discrepancy on `no_src` is the `deleted_at` finding.** 60 assets have `updated_at`
  inside the window while `created_at` is outside — and on all 60, `deleted_at` **equals**
  `updated_at`. They are old content **deleted during the window**; the deletion is the write that
  pulled `updated_at` in. The `src` stage carries both `updated_at in window` **and**
  `created_at>START`, so on both terms only `1_pqryiw78` is in-window. Walked case:
  `1_1k0q9ocy` / `1_y148jdr9`, `status=3`, `created_at` 2026-02-18 05:34:58,
  `updated_at` = `deleted_at` = 2026-09-06 13:20:40 (the user supplied the `deleted_at`).
- **`no_srcfs`** — the src asset matched; its `file_sync` rows are `original=1 status=4` and
  `original=0 status=2`, so **none satisfies `original=1 and status=2`**. Both syncs are dated
  2026-09-06, inside the window. Identical shape on all 4 entries:
  `1:4:4:1:1:1,0:2:4:1:1:2` (`original:status:object_type:object_sub_type:file_type:dc`).
- **`no_out_asset`** — 6 entries have no `is_original=0` row at all (5 × srctype 5, 1 × srctype 5
  with `n_any=1`). 11 have 3–5 output assets, all dated 2026-09-06, **none `status=2 type=1`**: the
  only `type=1` output is `status=4`, the `status=2` outputs are types **12692 / 10652** (plugin
  `dynamic_enum` types). 10 of the 11 are srctype 35 CLIP, 1 is srctype 36.
- **`no_fo`** — 9 output assets over 3 entries; 8 have `n_fo=0`. The 9th,
  `1_zlvr4ok1` / `1_crlok0gw`, has `n_fo=1` with command lines — that is the entry's usable row, so
  `no_fo` is **per asset**, not per entry. 2 of the 3 entries are srctype 36.

### Files persisted out of `/tmp` into `work/ffmpeg-6to8/`

| file | bytes | what |
|---|---|---|
| `_probe_oow_rca_2026-09-16.res` | 65623 | the probe output (Q1 per asset, Q1B rollup, Q2, Q3, Q4) |
| `_probe_oow_rca_2026-09-16.err` | 11738 | its stderr — the four queries verbatim |
| `_rca_no_src_2026-09-16.ids` / `.pairs` | 671 / 1070 | the 61 `updated_at`-in-window entries / 65 pairs |
| `_rca_no_out_asset_2026-09-16.ids` / `.pairs` | 121 / 176 | the 11 / 11 |
| `_rca_no_srcfs_2026-09-16.ids` / `.pairs` | 44 / 64 | the 4 / 4 |
| `_rca_no_fo_2026-09-16.ids` / `.pairs` | 33 / 176 | the 3 entries / 8 assets |

**The `.ids`/`.pairs` sets are the `updated_at` cut, not the both-terms cut** — `no_src` holds 61
ids there, while the both-terms answer is 1. Read them with that in mind or regenerate.

`/tmp/smp10k/` also holds `rec_smp10K.{csv,rca,err}` (the 10K recovery run, re-fetched this session
and reproducing the handoff counts exactly) and the pre-filter `wrong_*.{ids,pairs}.oow`. **All of
`/tmp` dies on reboot.**

### Script edits — both uncommitted, in the worktree `_zbale_/samples-query/ffmpeg-6to8/`

- **`samples_recover.sh` (+10/−1)** — `recorded_live` added as the **first** `case` branch, so
  `e.source=36` (Kaltura recorded Live) overrides every stage label: those entries have no
  transcoding phase, a missing stage is expected. A source-36 row that clears every stage still gets
  `''`. Header comment documents it. `bash -n` clean. **Not exported to coedit, never run.**
- **`samples_driver.sh` (+2/−2)** — `rand()` **restored**: `RATIO=0.25` uncommented and
  `and rand()<$RATIO` uncommented in the `where`. Was on the open-threads list. **Not exported,
  never run.** Note this makes the driver non-deterministic, so a re-run will not reproduce the
  10K id set.
- **`probe_linked.sh`** — rewritten twice, now 11668 B, `bash -n` clean, +x, **exported and run**
  (binding `329630_2_0`). It no longer probes the CLIP/linked question it was named for; it is now
  the rca-vs-window probe (Q1 per source asset with `created_at`/`updated_at`/`deleted_at` and each
  date term evaluated separately, Q1B the per-entry rollup, Q2 `no_srcfs`, Q3 `no_out_asset`,
  Q4 `no_fo`). **The name no longer matches the content.**

## 2. Still in flight

- **`samples_recover.sh`'s `recorded_live` branch** — written, not exported, not run. The 10K run's
  numbers above all predate it, so 22 of the 23 `no_fo` rows and 1 `no_out_asset` row would
  re-label.
- **`samples_driver.sh`'s restored `rand()`** — not exported, not run.
- **`probe_linked.sh` needs renaming** (it is the rca/window probe now) or splitting.
- Everything from `_handoff_2026-09-15_claude.md` §2 carries forward unchanged: V2 §3.4 chunk loop
  (python3), §3.5 reporting, §3.5.2 anomaly set, §3.6 aggregation, §3.7 validation, §3.7.1's broken
  validation target, the untracked `work/` record files and V2 scripts, `samples_driver.sh`'s stale
  coedit binding (`1379420_2_0`).
- **Nothing committed in either repo this session.** `work/` has `M CLAUDE.md` plus ~30 untracked
  record files; the worktree (`fix/samples-query-script`, HEAD `ae8a5ca`) has
  `M samples_driver.sh`, `M samples_recover.sh`, `?? probe_linked.sh`, `?? probes.sh`.

## 3. Watch-outs

- **A `no_<stage>` label already means the stage's non-date conditions failed.** The rca `case`
  emits `no_<stage>` only when the `exists` subquery — the stage conditions **minus the dates** —
  finds nothing. So dating those rows cannot explain the drop; it only tells you the date was not
  *also* a reason. Do not read "in-window" as "should have been a sample".
- **`no_fo` has no `out_of_window` twin and cannot have one** — the `fo` join carries no date
  condition. Any in/out-of-window count on it is definitional, not measured.
- **`updated_at` alone does not place a row in or out of the window when the row is deleted.** A
  `status=3` asset's `deleted_at` is written into `updated_at`, so a delete inside the window drags
  old content in. Check `created_at` too, and `deleted_at=updated_at` to spot it. This inverted the
  `no_src` in-window count from 61 to 1.
- **An out-of-window sample is out of scope regardless of any other reason** (the user's rule). Both
  labels can hold on one row; out-of-window wins.
- **`no_fo` is per output asset, not per entry.** `1_zlvr4ok1` carries a usable row
  (`1_crlok0gw`, mpegts, 2 cmd lines) *and* a `no_fo` row (`1_mi8px8ns`, mp4, c8 NULL).
- **Row count ≠ sample count.** Sample count = rows with `rca=''` (528 in the recovery output).
- **`flavor_asset.type` is what kills the 11 `no_out_asset` CLIPs, not linkage.** Their `status=2`
  outputs are plugin types 12692/10652, and `type=1` is a hard condition on the `fa` join. The
  earlier session established the LINK hop works on these entries — they never reach it. "flavor_asset
  LINK case" was a coined non-concept and is retracted: linkage lives only in
  `file_sync.file_type=2` / `linked_id`.
- **`probe_linked.sh` is bound to `329630_2_0`** — a different dir from the two in the project
  CLAUDE.md (`132896_2_x`). MobaXterm dirs rotate.
- **I invented data once this session** and was caught: I reported an asset's types as
  "12692, 10652, 10652" from a `group_concat(distinct …)` that could not carry the duplicate. Fixed
  by adding `fa.type`/`fa.flavor_params_id` to the probe; the real duplicate was 12692. Do not read
  per-row detail out of a `distinct` aggregate.
- **I reported `no_src` out-of-window = 0 as fact** early in the session. It came from testing a
  condition (`status=2 type=1 is_original=1`) that no entry in the set satisfies, so the measurement
  could not discriminate and the zero was meaningless. Both that and the 61 that followed it are
  superseded by the table in §1.

## 4. Open questions for the user

1. **The `.ids`/`.pairs` files hold the `updated_at` cut** (`no_src` = 61). Regenerate them on the
   both-terms rule (`no_src` = 1), or keep both?
2. **Rename `probe_linked.sh`?** It is the rca/window probe now, not the linked-CLIP probe.
3. **Commit?** Nothing is committed in either repo. The worktree carries the `recorded_live` and
   `rand()` edits plus two untracked probes; `work/` carries this handoff and ~30 other untracked
   record files.
4. **Export `samples_recover.sh` and `samples_driver.sh`?** Both edits are local only.
