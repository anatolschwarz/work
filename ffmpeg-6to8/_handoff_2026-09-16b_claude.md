# Handoff 2026-09-16b — §4 restructured, `samples_generate.py` written through §4.1.6

Continues `_handoff_2026-09-16_claude.md` (the rca/date-window analysis, the `recorded_live` branch,
the restored `rand()`). That file stays the record for the analysis; this one carries the commit that
shipped those two edits, the design-doc restructure, and the new python program.

## 1. What shipped

### Commit `607bab8` — pushed to `origin/fix/samples-query-script`

Verified: local HEAD = `origin/fix/samples-query-script`, 0 ahead / 0 behind. 2 files, +13/−4,
**no attribution**.

- `ffmpeg-6to8/samples_driver.sh` (+2/−2) — `RATIO=0.25` uncommented and `and rand()<$RATIO`
  uncommented. The escaped `\$RATIO` form had reached mysql as a column name → `ERROR 1054`.
- `ffmpeg-6to8/samples_recover.sh` (+10/−1) — the `recorded_live` rca branch, header comment.

`LIMIT` default in the driver is still 1000.

### `recorded_live` verified in prod

`samples_recover.sh` exported via coedit to `67640_2_0` (8650 B) and run by the user on 18 ids;
output fetched from `http://ny-www.kaltura.com/content/shared/tmp/rec_rl_test.csv` (200, 13359 B).

39 rows / 18 entries, 26 columns. **23 rows srctype 36 → `recorded_live`** (every source-36 row got
it), 10 srctype 35 → `no_out_asset`, 4 srctype 1 → `no_srcfs`, 1 srctype 20 → `no_fo`, 1 srctype 20 →
`''`. Non-36 rows kept their stage labels.

**§3.3 Recovery query is done.**

Note: this run contradicts `_handoff_2026-09-16_claude.md` §1, which recorded 2 of 3 `no_fo` entries
and 1 of 11 `no_out_asset` entries as srctype 36. The run showed the `no_fo` entry as srctype 20 and
no srctype-36 `no_out_asset` row. Reported, **not resolved**.

### Design doc restructured — former §3.4–§3.8 → new top-level §4

**Uncommitted** (+63/−27 vs `607bab8`).

`## 4. Test session samples generation`, with `### 4.1 Chunk loop` … `### 4.5 Validation`. Promoting
to a top level keeps three levels max and the `N.N.N` convention; nesting under 3.4 would have forced
`3.4.1.1`. Post-processing (§4.4) deliberately sits **before** validation (§4.5).

Every item's text is byte-identical to the old numbering apart from the number. New: two lead-in
paragraphs under `## 4`, and **§4.1.7** (end-to-end test step, added at the user's request):

```
  4.1.7 Test the loop end to end against prod: run it on a driver ids file, confirm the
  per-chunk counters, and that the chunk CSVs reproduce a direct run of the two bash scripts.
```

§3 keeps 3.1 Driver / 3.2 Samples chunk generation / 3.3 Recovery query. §1/§2 untouched (the
user's). §2.7 untouched for the same reason.

Two cross-reference lines fixed in the scripts, **uncommitted**, no logic change:
`samples_chunk.sh` `§3.7.1`→`§4.5.1`, `samples_recover.sh` `§3.4.4`→`§4.1.4`.

### `samples_generate.py` — new, untracked, 8354 B, `+x`, `py_compile` clean

One python3 program for §4.1–§4.4 (the user's call: one file, not five — the stages share the
per-chunk state, so splitting them would mean writing it to disk only to read it back). It calls the
bash scripts; **never `mysql` directly**. §4.5 stays a one-off check.

Named `samples_loop.py` when created; renamed this session. No `samples_loop` reference remains.

Implemented, §4.1.1–§4.1.6:

| function | what |
|---|---|
| `read_ids` | one id per line, blanks dropped, order preserved |
| `slices(n, size)` | `(index, from, count)`; `from` is **1-based**, as `samples_chunk.sh` wants |
| `id_list(ids)` | comma list for `samples_recover.sh` `$1`, **unquoted** — the script quotes it |
| `run_chunk` | `bash samples_chunk.sh <ids_file> <from> <count> [hdr]`; stdout→`chunk_<i>.csv`, stderr→`chunk_<i>.err`; `hdr` on chunk 0 only; returns `(rc, secs)` |
| `run_recover` | `bash samples_recover.sh <comma-list> [START FINISH]`, no `hdr`; stdout/stderr **appended** to the same two files |
| `csv_entries` | c1 set; header `entry` and blank lines skipped |
| `dropped` | slice ids absent from that set, slice order |
| `csv_usable` | entry ids with ≥1 row whose **c26 `rca`** is `''` or `NULL`; a line with <26 fields cannot be judged and is skipped |

CLI: `ids_file`, `--chunk-size` (default 1000), `--outdir` (default `/tmp`), `--start`, `--finish`,
`--dry-run`. Per chunk to stderr: rows/rc/secs, then
`yielded`/`dropped`/`yielded_not_in_slice`, then `recovered`/`still_dropped`/`no_row_at_all`.

**§4.1.6 is not a presence test.** R6 makes every recovery input id emit at least one row, so
re-subtracting c1 would always give the empty set. Usability lives in c26, so an entry counts as
recovered only when it has an `rca=''` row; still-dropped = dropped ids without one. `no_row_at_all`
is reported separately as the R6-violation check.

**Chunk files are transient** (the user's decision): `--outdir` defaults to `/tmp`; once the joint CSV
and joint report are final the per-chunk files carry nothing those do not, so they are removed on
successful completion and kept on failure. The joint report must therefore absorb what the `.err`
files carry.

### Verification actually performed

`python3 -m py_compile` plus **synthetic-input unit tests only** — a stub `samples_recover.sh` that
echoes its argv, and hand-built CSVs. Confirmed: the dry-run plan (3087 ids / `--chunk-size 2000` → 2
chunks, `from=1 count=2000`, `from=2001 count=1087`); `csv_entries` deduping and skipping the header;
`dropped` order; `run_recover` argv (`argc=1` without dates, `argc=3` with) and that both stdout and
stderr **append** after existing content; `csv_usable` on a mixed CSV (two-non-empty-rca entry → still
dropped; out-of-window + usable → recovered; `NULL` rca → recovered; absent id → `no_row_at_all`).

**Nothing in `samples_generate.py` has run against prod.** This WSL session has no `DB_SRV`/`DB_USR`/
`DB_PSW` and no prod DB access.

## 2. Still in flight

- **§4.1.7 — the end-to-end prod test. On the user's hold** ("i'll tell u when we'll continue").
  Needs `samples_generate.py` exported via coedit and run on the remote.
- **§4.2 Reporting** (4.2.1 `chunk_<i>.rep` contents, 4.2.2 the anomaly set — still undefined),
  **§4.3 Aggregation**, **§4.4 Post-processing**, **§4.5 Validation** — not written.
- **Uncommitted in the worktree** (`fix/samples-query-script`, HEAD `607bab8`):
  `M docs/sample-extract-design-v2.md`, `M samples_chunk.sh`, `M samples_recover.sh`,
  `?? samples_generate.py`, plus the pre-existing `?? probe_linked.sh`, `?? probes.sh`,
  `?? samples_driver.sh.bak`.
- **`work/` uncommitted:** `M CLAUDE.md` (Status still dated 2026-09-14, and its §3.4–§3.8 references
  are now stale — they are §4.x), this file, and ~30 other untracked record files. Nothing committed
  in `work/` since 2026-09-12.
- **Appendix C** holds `samples_recover.sh` verbatim from before `607bab8` — it lacks the
  `recorded_live` branch.
- Carried forward from `_handoff_2026-09-16_claude.md`: rename `probe_linked.sh`; regenerate or keep
  the `updated_at`-cut `.ids`/`.pairs`; export `samples_driver.sh` (still bound to the stale
  `1379420_2_0`/`265120_2_4`, external-missing); §4.5.1's broken validation target; the unexplained
  13.3%/25.7%/30.9% drop rates; the 2 drop-set differences; the 4 `no_srcfs` rows.

## 3. Watch-outs

- **`ff8tests/data/` is READ-ONLY for Claude.** Read from it; **never** write or export into it. The
  10K driver set now lives there as **`ff8tests/data/entry_samples_pre1_10K.ids`** — `pre` =
  preliminary, and there will be more `pre<N>`.
- **Run `instruction-refresh-counter.sh` bare**: full path, **no `bash` prefix**, no pipe, no
  redirect, no compound command — otherwise it needs per-turn approval. The status line must be
  displayed on **every** turn. (Both were violated this session and caught.)
- **`run_recover` opens the chunk files in `"ab"`.** Re-running a chunk without deleting
  `chunk_<i>.csv` duplicates rows.
- **`run_recover` hardcodes `2026-09-06`/`2026-09-11`** as the pair to send when only one of
  `--start`/`--finish` is given. Those duplicate `samples_recover.sh`'s own defaults; if the bash
  defaults change, this drifts.
- `samples_recover.sh` takes a **comma list**, not a file. `samples_chunk.sh` takes the ids **file**
  and slices it itself with `sed -n FROM,TOp`.
- **`csv_usable` skips any line with <26 fields.** A truncated line therefore never counts as
  usable *or* as an anomaly — §4.2.2 has to decide what to do with it.
- Two-space indent, no bullet markers, no blank line between items, **two trailing spaces per line**
  in the doc's numbered lists. The restructure preserved this.

## 4. Open questions for the user

1. **Commit the four worktree files?** (`samples_generate.py`, the doc restructure, the two
   cross-ref lines.)
2. **§4.2.1 `chunk_<i>.rep` contents** — the exact field list. Proposed: the counters already
   computed, an rca histogram, runtimes, and whatever the transient `.err` files carry.
3. **§4.2.2 the anomaly set** — still undefined.
4. **Fix Appendix C** to match the committed `samples_recover.sh`?
