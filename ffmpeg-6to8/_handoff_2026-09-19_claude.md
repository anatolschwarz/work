# Handoff 2026-09-19 — report brainstorming (no code written)

Scope: the **report design discussion** only. No code, no doc edits, no commits this session.
Continues `_handoff_2026-09-18_claude.md`.

## 1. What shipped

**Nothing.** No file in either repo was created or modified. Two artifacts were fetched from the
remote and copied to Downloads:

| file | size | lines | source |
|---|---|---|---|
| `samples_final_pre2_rand_10K.rep` | 40841 B | 80 | `…/TestBench.11/ff8tests/data/` |
| `samples_joint_pre2_rand_10K.csv` | 43879527 B | 21201 (hdr + 21200 rows) | same dir |

Both in `/tmp/kaltura-fetch/` **and** `/mnt/c/Users/anatol.schwartz/Downloads/` (the `/tmp` copies
die on reboot; the Downloads copies are the persisted ones).

**The `.rep` is the joint / chunk-loop report (§4.3), not a driver report** — written by
`samples_generate.py`'s `append_report()` (L403-409) to `--report`. The `samples_final_…` basename
is the `--final` CSV's name, which misleads. 10 `== chunk_<i>` blocks, 6 fields each: `ids_in`,
`yielded_entries`, `recovered_entries`, `still_dropped`, `still_dropped_ids`, `mysql_errors`.

Commit `548c4ee` (`sample-processing: convert design + sample_processing.py`) is dated
2026-09-18 00:25 — **the previous session**, one minute after the 09-18 handoff was written. That
handoff's "nothing committed" is stale. Branch `fix/samples-query-script` is level with
`origin/`; untracked leftovers `probe_linked.sh`, `probes.sh`, `samples_driver.sh.bak`.

## 2. The report design discussion

### 2.1 The user's approach — two data types, at least

- **Inventory data**: histograms over partners, durations, codecs, src available params, etc. For the
  user's **own** weirdness detection and a **gut-feel** randomness assessment — explicitly *not* a
  statistical test. Wanted for **both** joint (with dropped) and final (cleaned up).
- **Inquiry-assistance data**:
  - the dropped-entry-id list it already holds
  - weirdies-detection data — **to be defined first**
  - any stats or record-focused data available at sample-generation completion that would otherwise
    **vanish forever**, or that is CPU/time-expensive to re-extract
  - **LLM-oriented**, for later results-analysis review and deeper pinpointed inquiries
- **Report-focused DB work is allowed** if the goal warrants it. (This overrides the "no extra DB
  work" constraint I had assumed.)

### 2.2 What survived assessment

- **`still_dropped_ids` is fully re-derivable and should go.** `csv_usable` defines usability on
  c26 `rca` (empty/NULL = usable). Both inputs persist: the ids file, and the joint CSV which holds
  every row from every chunk (`append_joint` appends all; only `--final` prunes). Per id: no row
  with empty/NULL `rca` ⇒ still dropped; no row at all ⇒ `no_row_at_all`; reverse direction gives
  `yielded_not_in_chunk`. Chunk attribution is positional — chunk *i* = `ids[(i-1)*size : i*size]` —
  and `chunk_size` is already in the report header. That frees ~90% of the current 40 KB.
- **What is genuinely not re-derivable**: `mysql_errors` (they live in the transient `.err` files)
  and the timings. Those meet the vanishing-data criterion; the ids do not.
- **A malformed-row count must be recorded at write time.** A row with <26 fields cannot be judged
  usable, so without that count an entry's status becomes ambiguous later.
- **Three populations, not two**: ids-file (what was asked for), joint (what came back, including
  `rca`-flagged rows), final (what will be tested). Histograms over all three; the joint→final delta
  isolates what §4.2.6's dedup+cap did, which is unrecoverable afterwards because the selection is
  unseeded.
- **`write_final` does not filter on `rca`** — verified by reading it. It only dedups asset ids and
  caps assets per entry. So `rca`-flagged rows pass straight into `--final`.
- **A histogram of the sample alone shows composition, not randomness.** Separating sample-skew from
  population-skew needs the population's histogram over the same window. Cheap for `entry`-only
  columns (partner, type, media_type, dates — one `group by`, no joins); expensive for
  duration/codec/flavor (needs the asset/file_sync joins, and the figure would then be conditional
  on the join that drops 13–31%). The user's framing is gut-feel, so this is optional, not required.
- **"LLM-oriented" is not yet a specification.** The current `.rep` is 40 KB for 10 chunks; add
  per-population histograms and it becomes something you grep, not something you read. A size
  decision is needed before the phrase constrains anything.

### 2.3 Retractions from this session

- **"Reproducibility" is the wrong frame** for the driver report — `rand()` has no seed, the set can
  never be regenerated. It is provenance only. `script version` / `DB host` as report fields: invented.
- **"Establish the denominator"** (a population count to explain the 13.3% / 25.7% / 30.9% drop
  rates): invented, and the causal claim was unsupported — those rates came from different `limit`
  sizes.
- **Per-day / per-partner skew in the driver report**: invented. The driver selects `e.id` only.
- **The `max(c4)` truncation check is void.** It assumed `limit` binding mid-scan. The user uses
  **`order by rand()`**, so the sort precedes the limit and window coverage is expected. It also
  makes `rand()<$RATIO` and `order by rand()` redundant with each other — the ratio only shrinks
  what gets sorted. **Which of the two is live matters**; in the file as read, `order by rand()`
  (L33) is commented and `rand()<0.25` (L32) is live.
- **Per-chunk `rc` carries nothing.** `samples_generate.py` exits on `rc != 0` (L370, L387), so every
  `rc` in a completed run is 0. By the same argument `mysql_errors` is a count of warnings on a
  **successful** run, not a failure record — it is still the only surviving trace of the `.err`
  files.
- **"Dropped entries have no rows anywhere" — wrong.** All 3602 `still_dropped` ids are present in
  the joint CSV as `route=asset` rows. This is **R6 by design**, already written in
  `_handoff_2026-09-16b_claude.md` ("R6 makes every recovery input id emit at least one row …
  usability lives in c26"). I re-derived a documented property by probe and presented it as news.

## 3. Measured this session — the dropped set

From `samples_joint_pre2_rand_10K.csv` + the `.rep`'s `still_dropped_ids`, 3602 ids, deduped per
entry. **All 3602 are in the joint CSV** (3602/3602 on c1).

`srctype` (c22) **is** populated on dropped rows — 16 of 3602 are NULL:

| srctype | entries |
|---|---|
| 1 FILE | 2119 |
| 5 URL | 662 |
| 37 LECTURE_CAPTURE | 630 |
| 35 CLIP | 161 |
| NULL | 16 |
| 36 (recorded live) | 13 |
| 20 | 1 |

`rca` spread: `src_out_of_window` **3331**, `no_src` 226, `no_srcfs` 15, `recorded_live` 13,
`no_out_asset` 11, `no_fs` 6.

So a **dropped histogram needs no DB probe** for c1/c22/c23/c24 — those are `entry` columns and
survive every left-join failure.

## 4. The option the user wants to check

**Populate the src-side fields on `src_out_of_window` rows in `samples_recover.sh` while keeping the
usable-vs-dropped distinction.**

Why they are NULL now: the chain is left-joined and the five original date conditions sit in the
`on` clauses (L130-131, L134, L138, L141). The first stage whose `on` fails NULLs everything to its
right, so only `entry` columns (c1, c22, c23, c24) survive. 3331 of 3602 are `src_out_of_window` —
the asset **exists** (that is what the `exists()` subquery at L107-109 proves), the date conditions
excluded it. Populating them would give c3 partner, c4 updated, c5 src_path, c11 src_frmt,
c12 src_vid, c19 created. The output side (c6, c7, c13–c18) depends on `fa`/`fs`, each with its own
window condition, and needs the same treatment separately.

**The approach**: remove the date conditions from the `on` clauses and test them inside the `rca`
`case` instead, with the **same strict `>` / `<`** the original uses. `src.id` is then non-NULL, so
the fields populate and the label still reads `src_out_of_window`. The `exists()` subqueries become
unnecessary — the joined row itself says whether it exists.

**The consequence to weigh** — Unverified, Confidence: Med: with the dates out of `on`, all of an
entry's matching assets join rather than only the in-window ones, so rows per entry change, and
`write_final`'s dedup+cap then operates on a different population. Direction is right by
construction (an `on` condition restricts which rows match); the magnitude is unmeasured.

Also unverified: whether the 4-stage `case` cascade is a clean extension. Each of `srcfs`, `fa`, `fs`
has its own fanout, and four date pairs then have to be tested in cascade order.

**Retracted from that thread**: `not between` (the original is strict `>`/`<`, `between` is
inclusive — a different filter); and the "breaks byte-level equivalence with the original `qqq`"
cost I named — §4.4.1's cols-1–24 comparison is against the **chunk** output, not recover, so that
constraint was asserted without checking it applies.

**`samples_chunk.sh` is not the place.** It has no date conditions at all — its window comes only
from the driver's `entry.updated_at`. It drops entries for want of a matching `batch_job_sep` row,
which dates do not affect, and it is inner-joined throughout: every `route=bj` row has all src
fields set, and a dropped entry produces no row at all. The `out_of_window` labels exist **only** in
`samples_recover.sh`.

## 5. Action items — updating the report flow

Settled with the user at the end of the session. The **ids-file population was dropped** (one column,
the entry id — no histogram possible beyond count and `0_`/`1_` prefix), and **per-chunk data is not
needed**, which removes the `== chunk_<i>` block structure and the drops re-derivation reader with it.

**Decide first**
1. §4.3.2 anomaly set — undefined.
2. Report shape/size.
3. Window-population histogram — yes/no (the only item needing new DB work).

**Fill the NULLed dropped fields — `samples_recover.sh`**
4. Move the five date conditions out of the `on` clauses (L130-131, L134, L138, L141) into the `rca`
   `case`, strict `>` / `<`.
5. Drop the now-redundant `exists()` subqueries.
6. Check the `case` cascade order holds with four date pairs across `src`, `srcfs`, `fa`, `fs`.
7. Run on prod against the drop ids; measure rows-per-entry vs now. Unverified, Confidence: Med.
8. Decide from that measurement whether `write_final`'s dedup+cap needs a change.
9. Resync Appendix C.

**Report content**
10. Drop the per-chunk blocks; session-level totals instead (ids in, yielded, recovered, still
    dropped, malformed).
11. Drop `rc`.
12. Keep `mysql_errors`; add timings.
13. Add malformed-row count.

**New content**
14. Histograms over **joint, dropped, final** — c3, c9, c11–c18, c20, c22, c25, c26.
15. Driver report: params, timestamp, id count, count==LIMIT, exit code, stderr errors, elapsed.

**Then**
16. Write §4.3.1–§4.3.3.
17. Implement in `samples_generate.py`.

## 6. Watch-outs

- **`instruction-refresh-counter.sh`: full path, bare, ONE `--instruction-file` = the global
  `~/.claude/CLAUDE.md` only.** A comma-separated multi-file list is **not** allowlisted and raises
  an approval prompt (rejected this session). A `bash ` prefix does the same — it must be the bare
  path.
- **The `.rep`'s name lies.** `samples_final_pre2_rand_10K.rep` is the **joint** report; the
  `samples_final_…` stem comes from `--final`. Do not read it as a report about the final CSV.
- **Review discipline.** Four `REVIEW FOR EXTREME OVERSMARTING AND BULLSHIT` rounds. The recurring
  failures, in order of frequency: answering far more than was asked (a yes/no question drew a probe,
  two tables and an unsolicited retraction); inventing report fields, costs and constraints;
  re-discovering documented behaviour and presenting it as a correction. The user's framing:
  *"i am trying to run a brainstorming talk with u"* — assess, do not enthuse, and do not pad.
- Carried unchanged from 09-18: the 2 `rc=65280` rows on `1_07qi48go`; `rc` in
  `sample_processing.py` is a raw waitpid status; the `Popen`/`os.wait4` reap race; `> ff8tests/data/`
  never; `git commit` needs an explicit instruction.

## 7. Open questions for the user

1. **The §4 recover change** — run a prod probe to measure the row multiplication before deciding?
2. **Drop `still_dropped_ids` from the `.rep`** (it is re-derivable) and spend the space on
   inventory + the vanishing data?
3. **Report size / "LLM-oriented"** — one readable report, or a data file plus a small readable
   summary?
4. **The weirdies set** (= §4.3.2's anomaly set) — still undefined; it blocks the inquiry-assistance
   half.
5. **Which sampling clause is live** — `rand()<$RATIO`, `order by rand()`, or both?
6. **`rca`-flagged rows reach `--final` unfiltered.** Intended?
7. Carried: `work/` record files uncommitted (nothing since 2026-09-12, ~50 untracked including this
   file); `work/ffmpeg-6to8/CLAUDE.md` Status dated 2026-09-14 with stale §3.x refs;
   `CodeRoot/CLAUDE.md` registry row stale.

## 8. The anomaly set — session 2 (same day)

Second sitting, same date. **Anomaly is for reporting only** — the user's ruling. It does not change a
row's fate, so the Appendix D usability contract (`rca=''` = usable) is untouched and needs no second
axis. That closes the question §2/§5 left open.

All counts below are measured on `samples_joint_pre2_rand_10K.csv` (21200 rows, **all NF=26**), usable
subset = **17441** rows (c26 `rca` empty), dropped = 3759. **The `--final` CSV is not on disk** —
neither `Downloads/` nor `/tmp/kaltura-fetch/` has it, only the joint and the `.rep`. So the usable
subset stands in for final's *input*, before §4.2.6's dedup+cap.

### 8.1 Emptiness on usable rows — measured

| col | usable (17441) | dropped (3759) |
|---|---|---|
| c5 `src_path` | **0** | 3707 |
| c8 `cmd_lines` | **47** | 3630 |
| c9 `dur` | **0** | 3553 |

So of the three columns the query lets through ungated, only **c8 `cmd_lines`** actually occurs empty
on a usable row: **47 rows — 45 `route=asset`, 2 `route=bj`.** The `rfo` root fallback fails on those
45; the 2 bj rows have no command line at all. c5 and c9 are empty only where `rca` already labels the
row.

**c17 `ast_wid` / c18 `ast_hgt` are empty on 0 usable rows**, so the "empty dims while c12 `src_vid`
set" test the user asked about has **no cases**. (c12 `src_vid` itself is empty on 328.) Note: there
are no `src_wid`/`src_hgt` columns in the 26 — only the output-side c17/c18.

### 8.2 The four tests the user proposed

**c9 `dur` tails — both real, tiny.** NULL 0, `==0` **6**, `<3` **57**, `>43200` **2**. Keep both
tails; `==0` gets its own line, it is a different failure from 1–2 s.

**Rares.** Cardinality on usable rows: c11 `src_frmt` 25, c12 `src_vid` 21, **c13 `flavor` 143**,
c14 `ast_frmt` 8, c15 `ast_vid` 10, c16 `ast_audio` 5, **c17×c18 767**.

A frequency threshold is worth having on **c13 `flavor`** and **c17 `ast_wid`×c18 `ast_hgt`** only.
c14/c15/c16 are coarse enough that the whole spread fits in three lines and beats any threshold:

- c14 `ast_frmt`: mp4 16132, 3gp 613, webm 302, mp3 300, flv 50, mov 41, ogg 2, mpegts 1
- c15 `ast_vid`: h264b 6466, h264h 5404, h264m 3703, *empty* 911, mpeg4 610, vp8 292, vp6 50,
  theora 2, **h264 2**, **copy 1**
- c16 `ast_audio`: aac 16375, *NULL* 412, mp3 348, vorbis 303, **copy 3**

Genuine rares there: `copy`, `theora` ×2, bare `h264` ×2 (distinct from the h264b/h264h/h264m triple),
`mpegts` ×1, `ogg` ×2.

**The user's aud/vid relevance caveat is cleanly separable** — empty c15 only **911**, empty c16 only
**412**, **both empty 0**. The 911 are audio-only (all c17×c18 `0x0`: mp4/aac 598, mp3/mp3 298,
webm/vorbis 10, 3gp/aac 3, mp3/copy 2); the 412 are video-only. So skip c15 `ast_vid` on audio-only
rows and c16 `ast_audio` on video-only rows.

**ast fps out of c8 `cmd_lines` — works, unambiguous.** `-r <n>` present on **16483 of 17441**, absent
on **911** = exactly the audio-only set (so the absence is correct, not a parse failure); 47 rows have
no c8 at all. 3 occurrences per row on 15377 rows but **exactly one distinct value per row** on all
16483 — extraction is safe. Spread: 30 ×7917, 25 ×3574, 29.97 ×1400, 23.976 ×471, 15 ×445, 24 ×372,
20 ×336, 14.985 ×327, 16 ×189, then a **fractional tail** (22.167, 29.833, 14.917, 22.083, 22.667,
22.25, 22.583, 15.083, 19.917, …). **That tail is the find** — invisible without the extraction.

**"Non-standard" c17/c18 — the proposed test is empty.** Among the 16530 video rows: **0 odd
dimensions, 0 zero dimensions.** 767 distinct WxH; 640x360 ×3929, 1280x720 ×3261, 1920x1080 ×2320,
854x480 ×1328, 960x540 ×1252, then 320x176 403, 960x720 247, 640x480 207, 480x360 206, 1152x720 153,
320x240 141, 720x540 138, 720x1280 114, 576x360 111, 864x540 104, 1728x1080 92, 480x854 80,
480x272 77, 360x640 69, 1080x720 66. The tail is **off-aspect, not off-grid** — so the workable test
is either a frequency threshold or an aspect-ratio deviation, and those are different questions.
**Undefined — the user's call, and it blocks this item.**

### 8.3 The `copy` rows — the user's note, all three named

Filter out `copy` assets:

| c1 `entry` | c6 `asset` | c14 `ast_frmt` | c15 `ast_vid` | c16 `ast_audio` | c17×c18 | c9 `dur` |
|---|---|---|---|---|---|---|
| `1_wldeqic1` | `1_h5zk1r72` | mp4 | copy | copy | 1920x1080 | 134 |
| `1_afhzw0qh` | `1_8re0435r` | mp3 | *(empty)* | copy | 0x0 | 963 |
| `1_221vt5t5` | `1_jeve71ut` | mp3 | *(empty)* | copy | 0x0 | 3240 |

`1_wldeqic1`/`1_h5zk1r72` is copy on both axes — a pure remux, nothing transcoded. The other two are
audio-only with copy audio. **None is a usable ff6→8 encode comparison**, and "reporting only" leaves
them in `--final`, where they will burn convert time and produce a meaningless result. Unresolved.

### 8.4 Settled

Anomaly tests:
- c9 `dur`: `==0`, `<3`, `>43200` (three separate counts).
- fps from c8 `cmd_lines` `-r`; flag the fractional tail.
- c8 `cmd_lines` empty.
- Skip c15 `ast_vid` on audio-only rows, c16 `ast_audio` on video-only rows.

Histograms, over **joint / dropped / final** (§5 item 14), full spread and no threshold:
- c14 `ast_frmt`, c15 `ast_vid`, c16 `ast_audio`
- c3 `partner`, c9 `dur` (bucketed), c11 `src_frmt`, c12 `src_vid`, c13 `flavor`,
  c17 `ast_wid`×c18 `ast_hgt`, c20 `engine`, c22 `srctype`, c25 `route`, c26 `rca`
- fps (derived from c8 `cmd_lines`)

Threshold-based rares: **c13 `flavor`** and **c17×c18** only.

### 8.5 Open — anomaly set

1. **"Non-standard" c17 `ast_wid`/c18 `ast_hgt`** — frequency threshold or aspect-ratio deviation?
   Blocking; odd/zero is an empty test.
2. **The rarity threshold** for c13 `flavor` and c17×c18.
3. **Where the `copy` filter lives** — anomaly report only, or also §4.2.6's `--final` pruning?
4. Where the list gets written (§4.3.2) and implemented (`samples_generate.py`).
5. **Window-population histogram** — yes/no. Carried from §5 item 3; the only item needing new DB work.

### 8.6 Retractions from this sitting

- **c17 `ast_wid` / c18 `ast_hgt` as Tier-A blockers** — the harness reads cols 1–9 + 13, not 17/18;
  and they are empty on 0 usable rows either way.
- **c5 `src_path` vs c21 `b_src_path` disagreement as an anomaly** — post-swap they are two different
  blob fields by design (1548 differ / 312 agree is the normal state, per 09-14).
- **`c2 == c6`** and **c6 `asset` on multiple entries** — no basis; §4.2.6 already dedups asset ids.
- **A two-tier "can't be tested / confounded" scheme with a fate decision attached** — the user's
  reporting-only ruling makes the fate half moot.
- **The original is 19 columns, not 18** (`qqq_ffm8.sh` L68-69), counting c10 `|||`; 18 without it.

### 8.7 Watch-outs

- The joint CSV's delimiter is **`~`**, not tab — post-processing §4.2.2 has already run on it. Use
  `awk -F'~'`, and NF==26 holds on all 21200 rows.
- **The `--final` CSV was never fetched.** Any claim about final's own composition (post dedup+cap) is
  currently unmeasurable locally.
- `instruction-refresh-counter.sh` fired a **refresh** mid-session at the 50K token threshold; the
  reload is expected, not an error.
