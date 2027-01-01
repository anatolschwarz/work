# Samples processing — what was done, found and decided

Covers the samples-processing phase of the FFmpeg 6.0 → 8.1.1 upgrade, 2026-12-18 to 2026-12-24. Written as source
material for a later skill or package for FFmpeg upgrades.

It does not repeat the details kept elsewhere:

- Results: `_report_setZ_2026-12-24.md`
- Causes with evidence: `_findings_2026-12-23.md`, Findings 1-4
- Design of the scripts: `docs/sample-processing-design.md`
- How the samples were selected: `docs/sample-extract-design-v2.md`

## 1. The process

This is the order the work ended up with. The user set it after seeing that the first compare could not be trusted before
prod vs ff6 was clean.

| Step | What | Moves on when |
|---|---|---|
| 1. Samples | Real production converts, one CSV row each: source, prod's output, prod's command | One row runs end to end |
| 2. Calibration set | A small set, 100 rows, before any large run | — |
| 3. Convert | The same rows with the old and the new version, in parallel sessions, same commands | All rows converted |
| 4. **Prod vs old version** | The control. Our old-version output must equal prod's | Every difference explained |
| 5. Old vs new version | The answer to "what does the new version change?" | Every failure and regression investigated |
| 6. Prod vs new version | Confirms step 5 against real prod files | Same |
| 7. Report | Formal verdicts, notes, recommendations | — |

**Why step 4 comes first:** a wrong source, a wrong command or a harness bug shows up there. Found later, it costs hours of
compare time and looks like a problem of the new version.

**Two kinds of results, never mixed (user's rule):**

- **Formal verdict:** only from the original setup, meaning the samples CSV, Kaltura's code and the harness as they are.
- **Inquiry results:** our own tests, reruns and fixes. They go into notes and recommendations and never change a verdict.

**The reference is what production does today,** not what is technically correct. A more correct output that differs from
today's is a behaviour change that might lead to a regression.

## 2. Setup

- **Harness:** `test_ffmpeg8.php` and `test_kdl_compare.php` in `TestBench.11`. One convert or one compare per call.
- **Driver:** `samples_processing.py`, replacing `run_test_ffmpeg8.sh`. Row range, concurrency, reports, verdicts. Both
  scripts were run on the same 100 rows and give the same results.
- **Pods:** grav4, grav3 (ARM) and amd (x86), 7 cores each. They share the `TestBench.11` folder; each has its own `/tmp`.
- **Convert:** chunked converts are encoded on shared machines, not on the pod.
- **Compare settings:** VMAF at 15 points per file, 2 s each. Verdict by thresholds: VMAF difference 6, video bitrate 5%,
  file size and other bitrates 20%, durations 500 ms, dimensions and codec no tolerance.

**Times for 100 rows:** convert about 8 minutes at 50 in parallel. Each comparison 3.5-5 hours at 5 in parallel on one pod,
without the slow row.
One compare uses about 3.4 cores, so 5 in parallel already fill 7 cores.

## 3. Issues found

### In the new version

| Issue | How it showed | Cause | State |
|---|---|---|---|
| **Color range** | 9 rows with up to 13% more bitrate | FFmpeg 7.1 negotiates range separately from pixel format. `-pix_fmt yuv420p` alone no longer means limited range | Fix tested: add `-color_range tv`. Not applied |
| **First frame** | VMAF gaps of 7 to 37 points, new version always better | CE merges with a fixed offset of -1.48 s, which is right only at 25 fps. At 30 fps the old version cuts the first frame, the new one keeps it | Accepted as a behaviour change that might lead to possible regression |
| **ffprobe field removed** | A convert failed | `pkt_duration_time` is gone in 8.1.1, `duration_time` replaces it | Fixed in the pod's `TestBench.11` parser, line 1172. Line 1012 and the production parser have the same gap |

The color range change was already listed as a risk in `ffmpeg_6.0_to_8.1_risk_matrix.md` before any test. The matrix
said "verify"; the calibration set did.

### In the harness

| Issue | Effect | State |
|---|---|---|
| Shift detection looked only for a late output | 10 VMAF failures; the old version was scored against the wrong frames | Fixed: -0.1 to +0.4 s, 0 tried first |
| Rotated sources were rotated twice | VMAF of about 2 for every version | Fixed: ffmpeg rotates by itself since 2.7 |
| Two equally bad scores counted as `Success` | A broken measurement passed | `ERR` is now a `Failure` in our reports |
| CPU was reported but not judged | — | Judged in old vs new only |
| Deleted assets were not found | Some converts failed | Fixed in `test_ffmpeg8.php`, `doKdl` |

### In the samples

| Issue | Effect |
|---|---|
| **Trimmed or replaced entries** | The asset points to a later version than the one the convert job made. Prod's file has other content, or another length. Fixed: the source is taken from the convert log of prod's current output |
| **Promoted source** (`route=asset`) | Prod encoded the original upload, the CSV has the promoted copy. Fixed: the source is taken from prod's convert log |
| **Regenerated command** (`-kdl 2`) | About a quarter of the commands differed from prod's, mostly in `-b:v`. Cause: the media info was taken from the entry's current original, not from the file prod encoded. Fixed, and the customer's conversion profile is applied too. All 200 commands of setZ and setZ1 are now equal to prod's |
| **Fragmented MP4 over S3** | ffmpeg opens one connection per fragment, about 100 s per open. The compare opens the source about 14 times per VMAF point: 13 hours for one row. Fixed: the compare copies such a source to the pod first, 8 minutes |

## 4. Insights

1. **A large quality gap in favour of the new version is suspicious.** All of them came from time alignment, not from the
   picture. Check alignment before discussing quality.
2. **Prod, old and new must be compared as a triangle.** "Prod drops the frame in the same 25 rows as our old version" is
   what proved that the setup reproduces prod.
3. **Find which step makes the difference.** Encoding with one version and merging with the other showed that the merge
   was responsible, not the encoder.
4. **A single CPU measurement proves nothing.** The same convert varied by about 10%. Two CPU "regressions" disappeared when
   repeated 3 times.
5. **Low bitrate growth can hide a cause.** 4 of the 9 color range rows are below the bitrate limit. They were found by
   comparing the stream properties, not the verdicts.
6. **"It always worked this way" can be checked.** The dropped first frame was assumed to be 10 years old. Dating old
   production files showed that it started on 2022-07-10, with one commit.
7. **One slow row blocks a whole session.** Rows need a time limit, or a way to be set apart.
   Fragmented sources are handled in `samples_processing.py`, by a local copy. A run can still hang, die or fill the disk.
   **Watcher:** `samples_watch.py` gives a general view of a run over all the pods. For each pod: rows done, failed, running
   and waiting; the time of each running row, marked when over a limit; whether the process is alive; free space in `/tmp`.
   It only reports and does not kill: in setZ1 good compares took up to 5.4 hours.
8. **Changing shared harness code during a run mixes two versions in one result set.** Change it between comparisons, and
   write down which version each comparison used.
9. **The old behaviour may be a workaround.** Kaltura uses `-noautorotate` for thumbnails, because its own rotation code is
   older than ffmpeg's. An upgrade has to look for such places.

10. **A second set finds other things than the first.** setZ1 had VP8, a 4K HEVC source and an unusual last frame, and each showed a
    change in ff8 that setZ could not. Sets should cover every codec in the CSV, not only follow each other by row number.
11. **Do not lock rows with `mkdir` on the shared network drive.** Five workers on one pod all took the same row. Give each pod
    a fixed list of rows. A pod that is finished takes rows from the end of the slowest pod's list, until they meet. Then stop
    the slowest pod's session, because the driver does not skip finished rows, and rerun the rows that were cut off.
12. **Prod's convert log is the truth for the source and the command.** The DB shows the asset as it is now, not as it was when
    prod converted it. Samples-gen takes the source from the log for `asset` rows and trimmed entries. The harness builds the
    command itself, so check it against the log before a run.
13. **Compare CPU per codec and per architecture.** VP8/VP9 takes twice the CPU in ff8 only on ARM. x86 is not affected.
    Our guess is an ARM build of libvpx without NEON; not confirmed.
14. **Pick the entry ids once and save them to a file** (samples-gen). `rand()` gives a different sample each time the query
    runs.

**Samples driver**

15. **"Updated in the window" does not mean "converted in the window".** Edits and deletions change the date too. Also require
    a source asset updated in the window.
16. **`rand()` with a `limit` is not random over the whole window.** The ids bunch at the start. Use the `full` mode of
    `samples_driver.sh`.

**Samples-gen**

17. **Never pair source and output by entry id alone.** The "original" flag moves to the promoted copy. Start from the convert
    job.
18. **"Deleted" in the DB does not mean the file is gone.** Prod's real source is often marked deleted but is still on S3.
19. **Every input id should return a row with a reason.** Inner joins drop entries silently.
20. **Check the final file itself for unusable rows before using it.**
21. **Linked entries have no path of their own.** Follow the link (`linked_id` in `file_sync`).

**Processing**

22. **Count the affected rows in the full CSV before calling a fix complete.** A test set only shows that the fix works for the
    kinds of rows in it. Example: H12 and H13 in `docs/ff6to8-issues-and-actions.md`.
23. **"Not completed" can be a crash, not a slow row.** Read the end of the log.
24. **`rc=0` does not mean the convert worked.** Check `RESULT:` in its log too.
25. **Average VMAF can hide a short defect.** Only the mean is used for the verdict.
26. **Missing CPU data passes silently.** No CPU value means no CPU verdict.

## 5. Discussions and decisions

| Question | Decision |
|---|---|
| Replace `-pix_fmt yuv420p` with `-color_range tv`? | No, both are needed. Alone, `-color_range tv` has no effect on a full-range source |
| Can it be added always, as a fixed option? | Tests show no change for limited and RGB sources, and none expected in ff6. H.265 and AV1 take `-pix_fmt` from the DB, so they need it separately |
| Should CPU decide `Success` / `Failure`? | Yes, like bitrate or dimensions, but only in old vs new. Prod's CPU was measured at another time, on other machines |
| Separate verdicts per metric? | No. One verdict with a list of reasons |
| Fix the harness during the run, or after? | Between comparisons, after testing on a copy (`.dev.php`) and committing both the old and the fixed version |
| Rerun everything after the shift fix? | No, only the rows with VMAF gaps |
| Does a passed rerun change the verdict? | No. The row stays `Failure`, with the note "solved" |
| Is keeping the first frame an advantage of the new version? | No. It changes what production does today |
| Change the final CSV for the slow row? | No. The compare reads the source from a local copy |
| Where do results go? | Directly into the set's folder, next to the renditions |
| When is something DONE? | Only when the solution is in place. Until then OPEN |

## 6. Investigation methods

**Is the first frame dropped?** A `D` in the flags means that it is not shown:

```bash
ffprobe -v error -select_streams v:0 -show_entries packet=pts_time,flags -read_intervals "%+#1" -of csv=p=0 FILE
```

**Are two outputs shifted against each other?** Compare the same frames at offsets of -3 to +3. A clear peak at another
offset than 0 is a shift; `inf` means identical pictures:

```bash
ffmpeg -ss T -t 5 -i A -ss T -t 5 -i B -lavfi "[0:v]trim=start_frame=K:end_frame=K+60,setpts=N/25/TB[a];
  [1:v]trim=start_frame=0:end_frame=60,setpts=N/25/TB[b];[a][b]psnr" -f null -
```

**Color range:** compare `pix_fmt` and `color_range` of source, old and new output with ffprobe.

**Which step?** Repeat the steps by hand: plain convert, one chunk, merge. Then mix the versions between steps.

**Is it the source?** Read `-i` in prod's own convert log on S3, next to the output file, and compare it with the CSV.

**Was the entry trimmed or replaced?** The prod path contains another entry id than the row. In the DB, that entry has
`replacedEntryId` and, for a trim, `tempTrimEntry` in `custom_data`. Prod's original output may still be on S3 as version 1.

**Since when?** Take production files by date, read the property from the file and the command from its convert log, and
bisect. The convert logs from 2021 are still there; the job records go back only about 5 months.

**Which upstream change?** Changelog first, then the source of both versions at the exact tags.

**Does the option exist in the DB?** `flavor_params` (extra params, `operators`, `custom_data`) and `OverloadParams` in
`flavor_params_conversion_profile`.

## 7. Technical traps

- The production DB is MySQL 5.5. It ignores query time limits, and stopping the client does not stop the query. Scan by
  small id ranges. One full-table query ran for about 5 minutes on production because of this.
- When a script is piped to a pod, every `ffmpeg`, `ffprobe`, `php` and `aws` call needs `</dev/null`, or it reads the rest
  of the script.
- `/tmp` on a pod is lost on restart. A laptop that sleeps stops the controlling session, not the jobs on the pods.
- The old and the new compare script use the same file names. In one folder they overwrite each other.
- Presigned S3 links in convert logs contain access tokens. Remove the query string before showing them.
- Copies of harness files on the local machine can differ from the pod's. Compare checksums first.
- VMAF differs by up to 0.23 between x86 and ARM. This is noise.

## 8. Result of the calibration set

setZ, 100 rows. Calibration only, no ship verdict.

| Comparison | `Success` | `Failure` | Not completed |
|---|---|---|---|
| Prod vs ff6 | 95 | 4 | 1 |
| ff6 vs ff8 | 84 | 15 | 1 |
| Prod vs ff8 | 92 | 7 | 1 |

- **Prod vs ff6:** 3 failures come from the samples, 1 from the harness. None from ffmpeg.
- **ff6 vs ff8:** 9 rows only by the frame shift, 2 only by color range, 1 by both, 1 by color range and the rotation bug,
  2 by CPU that did not repeat.
- **Prod vs ff8:** the same 3 sample problems, and 4 rows with color range.

## 9. Working with Claude: rules that came out of the session

For a skill that runs this process, these matter as much as the commands.

1. "What do you think?" means answer, not act. Act only on an explicit go.
2. After the go, finish without asking again. List the approvals needed beforehand.
3. Answer only what was asked, briefly. No side findings mixed in.
4. If something was not done, say so first. Never give another reason for it.
5. Do not state a conclusion as a fact. Say what was checked, on how many samples, and what was not.
6. Report a wrong earlier statement as soon as it is known.
7. Do not touch the user's script, the final CSV or production code. Test on copies.
8. Claude commits when asked, the user pushes.

**What went wrong on Claude's side, to prevent next time:**

- The report first mixed formal verdicts with results of Claude's own reruns.
- It listed 1.8% less CPU, from one run, as an advantage.
- Output went to `/tmp` after it was agreed to use the set's folder, and the first explanation for it was false.
- Time estimates were often wrong, mostly because one slow row was not expected.

## 10. Open

- Apply `-color_range tv`, and decide how to cover H.265 and AV1.
- Production parser: `pkt_duration_time` (lines 1012 and 1172 of `KFFMpegMediaParser.php`).
- Decide whether the first-frame change needs action.
- The watcher (section 4, point 7).
- The action "extract media data" is not written.
- The full test run on a larger set has not been done.

## 11. For the skill

**Reusable for any FFmpeg upgrade:**

- the process and its order (section 1), and the split between verdicts and notes
- the risk matrix from the changelogs, used as a list of things to verify
- the investigation methods (section 6) and the insights (section 4)
- the driver: row range, worker pool, reports, verdict with reasons

**Specific to Kaltura:**

- sample selection from the DB, `-kdl` command generation, the chunked encoder and its merge offset
- the harness thresholds and the pod, DB and S3 access

**Needed as input for a new upgrade:** the two ffmpeg builds, a sample CSV, the harness, access to prod's files and logs, and
the changelogs between the two versions.

**Worth automating, done by hand here:**

- check for dropped frames, shifts and stream property changes on every row, not only on failures
- compare the CSV's source and command with prod's convert log before converting
- repeat CPU failures automatically
- set apart rows that exceed a time limit
