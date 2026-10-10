# Handoff 2026-09-13 — the V2 sample-extract pipeline designed

Supersedes `_handoff_2026-09-12d_claude.md` as the resume entry point. That file stays as the
**evidence base** (the 133 dropped entries per entry, the young-21 table, the LINK/`linked_id` root
cause) — but **its §8 is superseded**, see §2 below.

## 1. What this session produced

`docs/sample-extract-design-v2.md` — the design for the V2 sample-extract pipeline. Nothing was
built; no query was run this session. The doc is the deliverable.

Structure:

- **§1 Requirements** — Purpose, Functional R1–R10, Reporting R11–R14, Out of scope.
- **§2 Design** — 2.1 Stages, 2.2 Driver generation, 2.3 Chunked samples generation, 2.4 Drop
  detection and recovery, 2.5 Reporting, 2.6 Aggregation, 2.7 Post-processing (TBD).
- **§3 Implementation actions** — 3.1 Driver, 3.2 Template, 3.3 Recovery query, 3.4 Chunk loop,
  3.5 Reporting, 3.6 Aggregation, 3.7 Validation, 3.8 Open.
- **Appendix A** driver query, **B** chunk processing query template, **C** drops processing query
  template — all three **placeholders (TBD)**.

**§1 and §2 are the user's own text, written verbatim on instruction. Do not rewrite them.**
§3's format is fixed: `N.N.N` numbering, two-space indent, **no** bullet markers, **no** blank line
between items within a subsection.

File is **untracked**.

## 2. The design — and what it retires

The flow is the user's. The driver select runs **standalone, once**, `rand()` restored, and writes
entry ids to a **file**, one per line. A script loops that file in 1K/10K chunks; each chunk's ids are
injected as a literal id list into the driver position of a v1-derived template, executed to a
per-chunk CSV. Drops are detected and recovered **inside the same chunk**. Chunk CSVs and chunk
reports append into joint files as the run proceeds.

**Consequence that matters:** because the driver is evaluated exactly once and frozen in a file,
`rand()` cannot re-roll. This **retires the single-query `faAlt` route** that
`_handoff_2026-09-12d_claude.md` §8 named as the only survivor, and it needs no temp table (which the
user had ruled out). Do not resurrect either.

**Drops reduce to a set difference:** chunk input ids minus entry ids present in the chunk CSV. The
input set is known, so drops are exact — no inference.

**Recovery = the fa/fs (original `qqq`) route**, no `batch_job_sep`, plus LINK resolution via
`linked_id`. That route is the one that produced CC1 (it returns the promoted asset's path on
promotion cases — 10 of 20 in the 12c check), so recovered rows cannot be read as a claim about what
prod encoded. Hence **every row carries `route = bj | asset` plus RCA flags** (R9, R10, §2.4).

## 3. State — files and repos

**`docs/sample-extract-design-v2.md`** — new, untracked.

**`work/ffmpeg-6to8/CLAUDE.md`** — rewritten this session. Status dated **2026-09-13**. Added: the V2
design paragraph, the anchor's stripped state, the coedit dir rotation, the `bjc.job_sub_type<100`
engine-filter trap, the two new working rules (all CLAUDE.md edits in one write; don't rewrite
V2 §1/§2), and a reworked Open threads list. Modified, **not committed**.

**Anchor `_zbale_/samples-query/ffmpeg-6to8/qqq_ffm8.sh` — 5465 B**, stripped to v1 + the frozen
`original`. All probes (CC1 detector, stage probe, sync-shape probe, drop-reason probe) and the live
`DROPPED` list are **gone from the working tree**; they survive in commit `c2b807a`. Working-tree
diff vs `c2b807a`: **+1/−84**, uncommitted.

v1's current shape: `limit 1000`, `rand()` still **commented** (`#and rand()<\$RATIO`),
`START='2026-09-06'` / `FINISH='2026-09-11'`, `EXCL_PARTNERS="203422,2464251,1578831"`,
`bjc.job_sub_type<100` in the `where`, 24 output columns.

**coedit** — exported this session; pair in sync at 5465 B both sides. **The MobaXterm session dir
rotated: `67910_2_0` → `920634_2_0`.** Older handoffs cite the stale one. The export **overwrote the
remote's `limit 10000` with the anchor's `limit 1000`** — stated at the time, not an accident.

**`_zbale_/samples-query` commits:** `c2b807a` (the 133 + LINK resolution) on top of `3a69a1d`.
Neither pushed.

**`work/` git:** `M ffmpeg-6to8/CLAUDE.md`; every `_handoff_*`, `_findings_*`, `_rootcause_*`,
`_probe_*`, `_dropped133_*` and now `docs/sample-extract-design-v2.md` **untracked**. Nothing
committed in `work/` this session.

## 4. Next actions

1. Fill Appendices A / B / C from §3.1–§3.3.
2. Define the anomaly set (§3.5.2) and post-processing (§2.7 / §3.8.1).
3. Build the driver script (§3.1), the template (§3.2), the recovery query (§3.3), the loop (§3.4).
4. Validate per §3.7: a 1000-id file over the current window, joint CSV's `route=bj` rows compared
   against `_probe_v1_verscond_2026-09-12.res`; and yielded + still-dropped = ids in, per chunk.

## 5. Watch-outs

- **`_handoff_2026-09-12d_claude.md` §8 is superseded** (see §2). The file itself still reads the old
  way; don't act on it.
- **The `/tmp/kaltura-fetch/` evidence is still only in `/tmp`** and dies on reboot: `qqq.res` (the
  10000-entry run, 36534752 B / 14362 lines), `qqq.lj.res` (25-col left-join, 4778897 B),
  `qqq.rev.res` (24-col reverted, 4724807 B). **Not persisted this session** — the standing rule says
  it should have been.
- **The doubled drop rate is unexplained and was never raised with the user**: 13.3% at `limit 1000`
  (133/1000) vs 25.7% at `limit 10000`. Now an Open thread in `CLAUDE.md`.
- **V2's recovery carries ONE `linked_id` hop.** `kFileSyncUtils::resolve()` recurses; one hop does
  not. Depth-≥2 chains still read pathless. Not observed in the measured data (all 19 resolved on
  hop 1), but the gap is real.
- **`_mynotes_*.md` are the user's** — skip entirely.
- Process, unchanged: `coedit` needs the **`bash ` prefix** and the binding **name**, not a path;
  **never `coedit export` without asking**; **targeted edits only** on `qqq_ffm8.sh`;
  `instruction-refresh-counter.sh` must be called with **one** `--instruction-file` flag carrying a
  **comma-separated** list (a repeated flag overwrites — `instruction_file=$2` at line 83);
  use `git -C <path>`, never `cd … && git`; **no AI attribution in commits**; push scope is
  `prom-resp-handoff` only — the user pushes.
- Everything in `CLAUDE.md` §Traps still applies.

## 6. Open — carried forward

- V2 Appendices A/B/C; §2.7 post-processing; §3.5.2 anomaly set.
- **Restore `rand()`** — the route is V2 §3.1.2. Not written.
- **`1_du3bzgf4`** (`n_fo=0`, srctype 1) — the single asset-route drop among the 133, uninvestigated.
- v1 has no LINK resolution and no dc1 coverage (original-query defects a and b).
- The doubled drop rate (13.3% vs 25.7%).
- Persist the `/tmp/kaltura-fetch/` evidence; commit the untracked `work/` record files; commit the
  anchor's `+1/−84` strip.
- The 310 `_import` + 2 CC2 rows disposition; where the driver-selection reasoning gets promoted in
  `docs/`.
