# Handoff 2026-09-18 — sample-processing (convert) designed, implemented, run on prod

Continues `_handoff_2026-09-17b_claude.md`. New track: the **python replacement for
`run_test_ffmpeg8.sh`**. V2 sample-extract work was untouched this session apart from the tail of
§4.3.1 (already committed as `474ce77` in the previous session).

## 1. What shipped

**Nothing committed.** All of it is untracked in the branch worktree
`_zbale_/samples-query/ffmpeg-6to8` on `fix/samples-query-script` (HEAD still `474ce77`).

| file | state |
|---|---|
| `docs/sample-processing-design.md` | untracked, §1 + §2.1 + §3.1 written |
| `sample_processing.py` | untracked, 8487 B, `+x`, `py_compile` clean, **ran on prod** |

### 1.1 The design doc — `docs/sample-processing-design.md`

Structured like `sample-extract-design-v2.md`: §1 Requirements / §2 Design / §3 Implementation
actions, §2.x and §3.x in the `N.N.N` two-space-indent form with two trailing spaces per line.

**§1 requirements, as the user settled them** (they wrote or dictated all of it; three rewrites were
forced by bullshit reviews that stripped invented requirements):

- Purpose: replace `run_test_ffmpeg8.sh` with a python driver over `test_ffmpeg8.php`.
- Staging: **R11** convert is the first part for design/impl/running, the rest follow; **R12** doc and
  code written so adding a part is convenient.
- Functional: **R1** actions convert / compare / extract media data, more may be added; **R2** row
  selection by index range; **R3** compare supports both modes; **R4** rows run concurrently;
  **R5** parameters named in one convention.
- Reporting: **R7** per-row run metrics (time, cpu, etc.); **R8** on a row error, gather data for a
  later inquiry into that row; **R9** brief per-session aggregate; **R10** the full per-row report is
  reachable from the session report via the work tree and the row's sample CSV line.
- Out of scope: `test_ffmpeg8.php` itself; analysis of convert or compare output.

**R6 ("no interactive prompt") was removed by the user** when 2.1.7 (present params, require
approval) was added — the two contradicted. **R7–R12 kept their numbers, so §1 has no R6.**

**§2 opens with a TEMP NOTE** of 7 items still to be worked out (per-row report contents, error
data-gathering contents, work-tree layout, `-line` byte-identity, the compare/extract path rewrites,
per-row log naming per action, one construction site per action). 4 of those were requirements I had
invented and the user rejected as implementation detail — they live in the note, not in §1.

§2.1 Convert = 2.1.1–2.1.12 (2.1.12 is the run test). §3.1 Convert = 3.1.1–3.1.8.

### 1.2 `sample_processing.py`

Written in one pass to §3.1.1–3.1.7 (3.1.8 = the run test, done separately, see §2). Positional
`action` (`choices=["convert"]`) + `csv_file`; `--from/--to` (1-based, inclusive, header row
excluded), `--output-folder`, `--prefix`, `--ffmpeg-bin`, `--ffprobe-bin`, `--tmp-folder`,
`--concurrency` (default **1**), `--session-report` (default `sample_processing.rep`).

- `convert_cmd()` is the single construction site; `CONVERT_FIXED` holds `-kdl 2 -vmaf 0
  -concurrent 90 -minConcurrent 90 -shared 1`. `-line` is the CSV row verbatim, no rewrite.
- `approve()` prints the params to stderr and reads one line from stdin; anything but `y` exits
  `not approved`.
- `pool()` = `queue.Queue` + N `threading.Thread`s, each `get_nowait` until empty.
- `run_row()` uses **`os.wait4`** to collect the child's rusage — that is how "time, cpu" is
  obtained. **My decision, not in the doc.**
- Per-row report path = the log path with `.conv.log` → **`.conv.rep`**; the CSV row is written into
  it **only when `rc != 0`**. **Also my decision, not in the doc.**
- `php` is resolved by **cwd**, as `run_test_ffmpeg8.sh` does — run from the folder holding
  `test_ffmpeg8.php`.

### 1.3 The prod run — the user ran it, 2026-09-17 17:01 EDT

`cwd=/web/content/shared/tmp/qualityTest/TestBench.11`, CSV
`ff8tests/data/samples_final_pre2_rand_10K.csv`, rows 1..10, `--concurrency 10`,
`--output-folder ff8tests/convert/setY`, `--prefix ff8`, ff8 wrappers, `--tmp-folder /web/tmp/anatol`.

**Result: session elapsed 78.6 s, 10 rows run, 2 failed.** Concurrency verified from the report
itself: sum of the 10 row elapsed values = 330.2 s vs session 78.6 s = the longest single row
(row 10). Serial would have been 330.2 s.

**The 2 failures are both entry `1_07qi48go`** (assets `1_i7uletlf`, `1_11c4807q`), `rc=65280`
(= waitpid status; **exit code 255**), 0.3 s each, cpu 0.1/0.0 — i.e. php died immediately, before
any encode. **Not investigated.** Their `.conv.log` and `.conv.rep` are on the remote under
`ff8tests/convert/setY/`.

The 8 successes ran 18.9–78.6 s with cpu 0.4–2.1 user — the driver's own cpu, not ffmpeg's (php
forks ffmpeg, so rusage of the direct child undercounts; **unverified reading of the numbers,
Confidence: Med**).

## 2. Still in flight

- **§3.1.8 / 2.1.12 run test — partially satisfied, never checked off.** The prod run above proves
  the pool honours N, one log per row, and both reports. **Not checked: `-line` byte-identity against
  the CSV row**, and one-process-per-row was not observed directly.
- **The 2 `rc=65280` rows** — uninvestigated.
- **`rc` is the raw `waitpid` status, not the exit code.** `run_row` stores `status` from
  `os.wait4` and the reports print it. 65280 = `255<<8`. **Known, not fixed** — no user decision.
- **`docs/sample-processing-design.md` and `sample_processing.py` are uncommitted and unpushed.**
- **The TEMP NOTE's 7 items** are still the whole of §2 outside §2.1.
- **§2.2 Compare / §2.3 extract-media, and §3.2/§3.3** — not written.
- V2 carried unchanged: §4.3.2 anomaly set undefined; §4.4 validation (4.4.1's target broken for two
  independent reasons); Appendix A stale (pre-header-echo driver), Appendix C stale (pre-`607bab8`
  recover); §2.6/§2.1-vs-§4 aggregation disagreement; the `.err` deletion point.
- `work/` still has nothing committed since 2026-09-12 — ~45 untracked record files including this
  one; `work/ffmpeg-6to8/CLAUDE.md` Status dated 2026-09-14 with stale §3.4–§3.8 refs;
  `CodeRoot/CLAUDE.md` registry row stale.
- Carried: the 2 drop-set differences; the 4 `no_srcfs` rows; the 13.3%/25.7%/30.9% drop rates; the
  malformed `FINISH=2026-09-5` in the pre2 ids header; `probe_linked.sh` rename.
- **`/tmp/kaltura-fetch/` pre2 evidence still unpersisted** (`entry_samples_pre2_rand_10K.ids`,
  `samples_final_pre2_rand_10K.rep`/`.err`/`.csv`, `samples_joint_pre2_rand_10K.csv`) — dies on reboot.

## 3. Watch-outs

- **`--concurrency` defaults to 1.** Omitting it runs serially. That was the first suspect when the
  user reported "it does not run the jobs concurrently" — the report showed 10, and it was concurrent.
- **A `Popen`/`os.wait4` race exists in `run_row`.** `subprocess.Popen.__init__` runs the module-level
  `_cleanup()`, which polls every live `Popen` object; with N threads one thread can reap another
  thread's child, and that thread's `os.wait4` then raises `ChildProcessError`. **Did not fire in the
  10-row run. Not fixed, no user decision.** Unverified against a large run, Confidence: Med.
- **`rc=65280` is a waitpid status** (see §2). Any comparison of `rc` to a php exit code needs
  `>>8`.
- **coedit staging dirs rotated again to `395180_2_*`**: `samples_generate.py` `_0`,
  `samples_recover.sh` `_1`, `samples_driver.sh` `_2`, `samples_chunk.sh` `_3`,
  **`sample_processing.py` `_4`** (bound and exported this session, in-sync).
  `samples_driver.sh` reads **`[differ]`** though untouched this session — pre-existing, unexplained.
  `probes.sh` / `probe_linked.sh` are `[external-missing]`.
- **CRLF trap unchanged** — any route into the staging dir other than `coedit export` arrives with
  CRLF and bash dies. (`sample_processing.py` is python, so the failure mode there would differ.)
- **`> ff8tests/data/` — never.** Standing user constraint on run output.
- **`git commit` needs an explicit instruction.** Reaffirmed this session: *"don't commit w/out my
  EXPLICIT approval"*.
- **Review discipline:** three `REVIEW FOR EXTREME OVERSMARTING AND BULLSHIT` rounds this session
  stripped ~20 invented items (a whole invented Reporting section, invented column claims, an
  invented `-action convert` before reading anything, an unverified `head -0` claim, a wrong
  "`run_compare_session` is unreachable" claim). Two format corrections followed: prose where the doc
  wants `N.N.N` items, and a rewrite that changed content when only format was asked for. **Write
  only what was asked, in the doc's existing shape.**
- `instruction-refresh-counter.sh`: full path, bare, `--mode tokens --threshold 50000 --show-status`,
  ONE `--instruction-file` — **now only the global `~/.claude/CLAUDE.md`** (the user's change).

## 4. Open questions for me

1. **Commit the two new files** (`docs/sample-processing-design.md`, `sample_processing.py`) to
   `fix/samples-query-script`?
2. **`rc` — raw waitpid status or `>>8` exit code** in both reports?
3. **The `Popen`/`os.wait4` race** — fix it (`p.wait()` + a `resource.getrusage(RUSAGE_CHILDREN)`
   delta, or drop cpu per row), or leave it?
4. **The 2 `rc=65280` rows on `1_07qi48go`** — investigate now or defer?
5. **The TEMP NOTE items** — which get promoted into §2 next?
6. Carried from 09-17b, still unanswered: `work/` record files commit; `work/ffmpeg-6to8/CLAUDE.md`
   + registry refresh; Appendix A/C resync; §4.3.2's anomaly set; §4.4.1's broken target;
   §2.6-vs-§4 aggregation; the `.err` deletion point.
