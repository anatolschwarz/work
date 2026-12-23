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
  2.1.10 Per-row log: `<output folder>/<prefix>_<c1>_<c6>.conv.log`.  
  2.1.11 Per-row report, error data gathering and the session report are per the TEMP NOTE above.  
  2.1.12 Run test: a small index range over a real sample CSV; confirm one process and one  
  `.conv.log` per row, the `-line` byte-identical to the CSV row, the pool honouring N, and the  
  per-row and session reports produced.  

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
