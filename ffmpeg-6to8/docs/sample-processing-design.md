# Sample-processing pipeline

## 1. Requirements

## Purpose
Replace `run_test_ffmpeg8.sh` with a python driver over `test_ffmpeg8.php`.

## Staging
- R11 Convert is the first part, for design, implementation and running. The rest follow.
- R12 Doc and code are written so that adding a part is convenient.

## Functional
- R1  Actions: convert, compare, extract media data. More may be added.
- R2  Row selection by index range over the input CSV.
- R3  Compare supports both modes: rendition vs rendition, and prod asset vs rendition.
- R4  Rows run concurrently.
- R5  Parameters are named, in one convention.

## Reporting
- R7  Per-row report: run metrics — time, cpu, etc.
- R8  On a row error, gather data for a later inquiry into that row.
- R9  Per-session brief aggregate report.
- R10 The full per-row report is reachable from the session report, via the work tree and
      the row's sample CSV line.

## Out of scope
- `test_ffmpeg8.php` itself.
- Analysis of convert or compare output.

## 2. Design

TEMP NOTE — to be worked out:
  what the per-row report holds (time, cpu, etc.)
  what the error data-gathering collects
  the work-tree layout the session report points into
  the `-line` argument reaches `test_ffmpeg8.php` byte-identical to the CSV row
  compare and extract-media apply the path rewrites `//`→`/` and
  `/web`→`/nvp1-kalt-ovp-content`; convert does not
  per-row log naming, per action
  the php command line is constructed in one place per action

### 2.1 Convert

  2.1.1 Input is the sample CSV — `~`-delimited, as produced by `samples_generate.py --final`.  
  2.1.2 Rows are selected by a 1-based index range over that file (R2).  
  2.1.3 One `test_ffmpeg8.php -action convert` process per row.  
  2.1.4 `-line` carries the CSV row byte-identical. Convert applies no path rewrite.  
  2.1.5 Per-invocation values: CSV file, index range, output folder, session prefix, ffmpeg  
  binary, ffprobe binary, tmp folder, concurrency. All named (R5).  
  2.1.6 Values fixed for the action: `-kdl 2`, `-vmaf 0`, `-concurrent 90`, `-minConcurrent 90`,  
  `-shared 1`.  
  2.1.7 Before execution starts, all session parameters — 2.1.5 and 2.1.6 — are presented and  
  approval is required to proceed.  
  2.1.8 Concurrency is a worker pool of N over the selected range; each worker takes the next  
  unclaimed row (R4). N is the concurrency parameter of 2.1.5.  
  2.1.9 The php command line for convert is built in one place.  
  2.1.10 The output is `<output folder>/<prefix>_<c1>_<c6><ext>`, where `<ext>` is the extension of prod's  
  output (c7): the media parser tells webm from matroska by it. Per-row log: `<output>.conv.log`.  
  2.1.11 Per-row report, error data gathering and the session report are per the TEMP NOTE above.  
  2.1.12 Run test: a small index range over a real sample CSV; confirm one process and one  
  `.conv.log` per row, the `-line` byte-identical to the CSV row, the pool honouring N, and the  
  per-row and session reports produced.  

### 2.2 Compare

  2.2.1 Input and row selection are as in convert (2.1.1, 2.1.2).  
  2.2.2 The mode follows the prefix (R3): one prefix compares the prod asset with that rendition;  
  two comma-separated prefixes compare the two renditions with each other.  
  2.2.3 One `test_ffmpeg8.php -action compareRenditions` process per row, in both modes. Only  
  `-file` and `-file2` differ.  
  2.2.4 `-source` is c5. The prod asset is c7. The path rewrites `//`→`/` and leading  
  `/web/`→`/nvp1-kalt-ovp-content/` are applied to both.  
  2.2.5 A rendition is `<renditions folder>/<prefix>_<c1>_<c6><ext>`, named as in 2.1.10.  
  2.2.6 Values fixed for the action, as in setX: `-vmaf 1`, `-samplesCount 15`.  
  2.2.7 Per-invocation values: those of 2.1.5, plus the renditions folder (default: the output  
  folder).  
  2.2.8 Approval and the worker pool are as in convert (2.1.7, 2.1.8).  
  2.2.9 Per-row log: `<output folder>/compare_<label>_<c1>_<c6>.log`. The label is `<prefix>` or  
  `<prefix1>_vs_<prefix2>`.  
  2.2.10 Per-row report: the convert metrics plus the harness's final `RESULT:` line.  
  2.2.11 A row is in error when the process exits non-zero or logs no final `RESULT:` line. The  
  report then carries the CSV row. `RESULT:Failure` is a compare result, not an error.  
  2.2.12 The reports carry our own verdict and its reasons, next to the harness's `RESULT:` line.  
  The verdict is `Failure` when the harness says so, or when a VMAF score is graded `ERR`, also  
  if both scores are equally bad. In rendition vs rendition it is also  
  `Failure` when the 2nd used over 10% more CPU than the 1st, both above 30 s (`CPU:1st+`).  
  Against prod, CPU stays informational.  
  2.2.13 A fragmented MP4 source is copied to the tmp folder before the row's compare and deleted after it.  
  From S3, ffmpeg goes through all the fragments at every open, and a row can take hours. It is found by  
  its boxes (`mvex` in `moov`, or `moof`) in the first 1 MB. The per-row report has a `source_copied`  
  line. If the check or the copy fails, the row is in error and the run goes on.  

### 2.3 Order of work per set

  2.3.1 Convert with ff6 and with ff8, in parallel sessions.  
  2.3.2 Prod vs ff6, end to end: compare, then investigate and explain every difference. None is  
  expected. Nothing further starts until the result is clean or explained.  
  2.3.3 ff6 vs ff8, and prod vs ff8.  
  2.3.4 Final report: regressions and advantages of ff8 against ff6.  

## 3. Implementation actions

### 3.1 Convert

  3.1.1 New `samples_processing.py`, action dispatch on the action name, `convert` first.  
  3.1.2 CLI: CSV file, index range, output folder, session prefix, ffmpeg binary, ffprobe  
  binary, tmp folder, concurrency.  
  3.1.3 Read the CSV; take the rows of the index range, 1-based, header row excluded.  
  3.1.4 Build the convert php command line in one function: `-action convert`, the 2.1.6 fixed  
  values, the 2.1.5 named values, `-line` = the CSV row verbatim.  
  3.1.5 Present the session parameters and require approval before any row runs (2.1.7).  
  3.1.6 Worker pool of N over the selected rows; one php process per row, stdout+stderr to the  
  2.1.10 log path.  
  3.1.7 Per-row report and error data gathering (TEMP NOTE), session report at the end.  
  3.1.8 Run test per 2.1.12.  

### 3.2 Compare

  3.2.1 Add `compare` to the action dispatch of `samples_processing.py`; convert is unchanged.  
  3.2.2 New option `--renditions-folder`; `--prefix` takes one or two prefixes.  
  3.2.3 Build the compare php command line in one function (2.2.3-2.2.6).  
  3.2.4 Take the final `RESULT:` line from the row's log into the per-row and session reports.  
  3.2.5 Run test: one row, then the three compares over the setZ rows.  
