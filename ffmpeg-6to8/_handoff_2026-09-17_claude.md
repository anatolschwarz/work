# Handoff 2026-09-17 — §4 reordered: reporting moved last, aggregation folded into post-processing

Continues `_handoff_2026-09-16b_claude.md`. That file stays the record for `samples_generate.py` and
the first §4 restructure. This one carries a correction to it, the §4 reorder, and the
"chunk" wording pass. **No prod runs, no analysis, no commits this session.**

## 1. Correction to `_handoff_2026-09-16b_claude.md`

**§4.1.7 — the end-to-end prod test — is DONE.** Stated by the user, 2026-09-17. 16b §2 recorded it
as on the user's hold, and 16b §1 recorded `samples_generate.py` as verified by `py_compile` +
synthetic unit tests only, "nothing has run against prod". Both are superseded. **No run output,
counters, or date were supplied** — only the fact. Work resumed at reporting.

Also stale in 16b: its §2 lists the doc restructure, the two cross-ref lines and
`samples_generate.py` as uncommitted, and its open question 1 asks whether to commit them. They were
committed as **`70639a1`** ("V2: samples_generate.py chunk loop; design doc section 4 restructure"),
already pushed. Verified: local HEAD = `origin/fix/samples-query-script`, 0 ahead / 0 behind.

Recorded in memory as `v2-4-1-7-e2e-done.md` (session key `-home-anatolschwartz-CodeRoot-work`),
indexed in that dir's `MEMORY.md`.

## 2. What changed — all UNCOMMITTED in the worktree

`_zbale_/samples-query`, branch `fix/samples-query-script`, HEAD `70639a1`.
`M docs/sample-extract-design-v2.md` (+? −?, net 47 lines touched), `M samples_chunk.sh` (1 line),
`M samples_generate.py`. Diffstat: 3 files, +38/−40.

### 2.1 §4 reordered — reporting last, aggregation absorbed

Was: 4.1 Chunk loop / 4.2 Reporting / 4.3 Aggregation / 4.4 Post-processing / 4.5 Validation.

**Now:**

| § | title | items |
|---|---|---|
| 4.1 | Chunk loop | 4.1.1–4.1.7, unchanged |
| 4.2 | Post-processing | **4.2.1 = the joint-CSV append** (was 4.3.1), then 4.2.2–4.2.6 = the old 4.4.1–4.4.5 reshape items |
| 4.3 | Reporting | 4.3.1 `chunk_<i>.rep` fields, 4.3.2 anomaly set, **4.3.3 append `.rep` to the joint report (R14)** — new item, split out of the old 4.3.1 |
| 4.4 | Validation | was 4.5; items renumbered 4.4.1/4.4.2 |

**Aggregation no longer exists as a section.** The old §4.3 was one action ("append `chunk_<i>.csv`
to the joint CSV") — the user's call: *"to allocate a whole TASK for that is a bit overshitting."*
The CSV half became §4.2.1; the `.rep` half became §4.3.3, because a report cannot be appended before
it is defined.

**Why reporting moved last.** The user asked for a practical reason to report before the run
finishes. Every reason I gave failed:

- *abort early* — `samples_generate.py` already prints the counters per chunk to stderr and already
  exits on `rc!=0`. Writing `.rep` files adds nothing.
- *crash survival* / *unrecoverable data* — the artifacts persist on abort or crash, so the scan can
  run afterwards. Deletion is only on success, and **no code in `samples_generate.py` deletes
  anything** — it is not implemented.

Conclusion accepted: **no practical reason.** Reporting runs after the system finishes.

Text edits, no renumbering: the §4 lead-in now reads "implements §4.1–§4.3" and "§4.4 is a one-off
check". `samples_generate.py`'s header §-map line updated. `samples_chunk.sh:23` and its Appendix B
copy: `§4.5.1 comparison` → `§4.4.1 comparison`.

### 2.2 "slice" → "chunk"

The user: *"don't invent new wording. use 'chunk'."* In `samples_generate.py`: `slices()` →
`chunks_of()`, `slice_ids` → `chunk_ids`, and the stderr counter **`yielded_not_in_slice` →
`yielded_not_in_chunk`** (a name any downstream parser would key on). Header comments too. In the
doc: §4.1.1, §4.1.2, §4.1.4.

**Deliberately left as "slice"** — different concepts: doc §4.2.4 `custom_data` slice (a substring);
`samples_chunk.sh` L7 "sliced out of the ids file" and L33 `empty slice ${FROM}..${TO}`, plus their
verbatim copies in Appendix B. Changing those means editing a committed, prod-run script and
re-syncing the appendix.

`py_compile` clean after every python edit; `bash -n` clean after the `samples_chunk.sh` edit.

## 3. Watch-outs

- **§2.6 Aggregation still exists** as a design subsection (the user's own text) and still says
  "Joint CSV + joint report appended per chunk." §2.1 stage 3 likewise still names Aggregation. §1/§2
  are the user's — **not to be rewritten.** So §2 and §4 now disagree on whether aggregation is its
  own stage. Flagged, not resolved.
- **The §4 lead-in still says the `chunk_<i>.csv`/`.err` files are removed on successful
  completion.** Reporting now runs *after* post-processing and §4.3.1 needs the mysql errors, which
  live in the `.err` files. The deletion point conflicts with the new order. **Unresolved — the
  user's call.** (Moot in practice today: the deletion is not implemented.)
- **`work/CLAUDE.md` was NOT updated** — the user's explicit instruction this session ("no CLAUDE
  upd. into file"). Its Status is still dated 2026-09-14, and its §3.4–§3.8 references were already
  stale before this session; the §4 numbering changed again here, so anything it says about §4.2–§4.5
  is wrong. **The registry table in `CodeRoot/CLAUDE.md` and this project's `CLAUDE.md` both need a
  pass.**
- `M ffmpeg-6to8/CLAUDE.md` in `work/` is a **pre-existing** uncommitted edit, not from this session.

## 4. Still in flight

- **Unwritten:** §4.2 post-processing (all six items), §4.3 reporting (4.3.1 field list, **4.3.2 the
  anomaly set — still undefined**, 4.3.3 the joint-report append), §4.4 validation.
- **§4.4.1's validation target is broken** for two independent reasons (see *Traps* in the project
  `CLAUDE.md`). Carried forward untouched.
- **Nothing committed this session, in either repo.** Worktree: the 3 modified files above plus
  pre-existing `?? probe_linked.sh`, `?? probes.sh`, `?? samples_driver.sh.bak`. `work/`: nothing
  committed since 2026-09-12 — `M ffmpeg-6to8/CLAUDE.md`, this file, and ~35 other untracked record
  files, plus `?? CLI-RULES.md`/`.bak` at the repo root.
- Carried forward from 16b, all untouched: **Appendix C is stale** (holds `samples_recover.sh` from
  before `607bab8`, so no `recorded_live` branch); rename `probe_linked.sh`; `samples_driver.sh`'s
  coedit binding is stale/external-missing; the unexplained 13.3% / 25.7% / 30.9% drop rates; the 2
  drop-set differences; the 4 `no_srcfs` rows; the 16b-vs-16 contradiction on srctype-36 counts.

## 5. Open questions for the user

1. **Commit the 3 worktree files?** (§4 reorder + the chunk wording.) Not committed — no instruction
   given.
2. **§2.6 / §2.1 vs §4** — aggregation is gone from §4 but still a stage in §2. Reconcile, or leave
   §2 as the requirements-level view?
3. **The `.err` deletion point** — reporting now reads them after post-processing. Keep them, or move
   the mysql errors into the `.rep` before deleting?
4. **§4.3.1's exact field list** and **§4.3.2's anomaly set** — both still undefined.
5. **Fix Appendix C** to match the committed `samples_recover.sh`?
