# Sample-extract pipeline V2

## 1. Requirements

## Purpose
Produce a large sample set of prod conversions for the ff6→8 verification phase, with a
much lower unusable-sample rate than setX, and with every sample traceable to how it
was obtained.

## Functional
- R1  The sample set must be a random sample of the window, not a deterministic prefix.
- R2  The sampling must not re-draw during the run.
- R3  No DB temp table.
- R4  The ids file is the run's reproducibility root and scope: generated once, and every
      later stage reads only it. Later stages must cope with DB changes between runs.
- R5  Scale: up to 1M candidate entries.
- R6  Every candidate entry must be accounted for — yielded, or reported as dropped.
- R7  Entries yielding nothing on the provenance (bj) route must be retried on the
      fa/fs route before being declared dropped.
- R8  Sources reachable only through a LINK file_sync must be resolvable.
- R9  Every emitted row must state which route produced it.
- R10 An fa/fs-route row must not be usable as a claim about what prod encoded.

## Reporting
- R11 Report errors, drops, and anomalies per chunk.
- R12 Persist per chunk: ids in, yielded, recovered, still-dropped.
- R13 Reports readable by humans and LLMs.
- R14 Joint CSV + joint report at completion.

## Out of scope
- `batch_job_sep` retention.
- Disposition of samples no route recovers.
- Post-processing action set.

## 2. Design

### 2.1 Stages

1. **Driver generation** — entries ids
2. **Chunked samples generation** — a script generates samples by loop chunking through the entry ids file.
3. **Aggregation** — chunk CSVs and chunk reports append into joint files as the run
   proceeds.

### 2.2 Driver generation

v1's inner select runs standalone, `rand()` restored, writes
entry ids to a file, one per line.The driver is evaluated once and frozen in a file.

### 2.3 Chunked samples generation

The chunk id list replaces the driver derived table's `where` + `limit` body. 
Chunk sizes 1K / 10K.
A script loops the id file in chunks. Each chunk's ids are injected
as a literal id list into the driver position of the v1 template,
executed, written to a per-chunk CSV. Drops detected and recovered 
inside the same chunk.

### 2.4 Drop detection and recovery

Drops = chunk input ids minus entry ids present in the chunk CSV.

Recovery runs inside the chunk: the original/adjusted `qqq` logic (`flavor_asset` / `file_sync`,
no `batch_job_sep`), plus LINK `file_sync` resolution via `linked_id`.

Every row carries `route = bj | asset` plus RCA flags.

### 2.5 Reporting

Per chunk: errors, drops, anomalies, and counts — ids in, yielded, recovered,
still-dropped.

### 2.6 Aggregation

Joint CSV + joint report appended per chunk.

### 2.7 Post-processing

The joint CSV is reshaped for the harness: delimiter, path cleanup, the two raw `custom_data`
columns, and duplicate management (one row per asset id; up to N random assets per entry).

## 3. Implementation

### 3.1 Driver

  3.1.1 The driver is a standalone select of entry ids over the window (`samples_driver.sh`).  
  3.1.2 `$4 MODE` sets the sampling: `ratio` (default) = `and rand()<$RATIO` (RATIO=0.25) +  
  `limit $LIMIT`; `full` = `order by rand()` + `limit $LIMIT`, random over the whole window.  
  `$LIMIT` defaults to 1000. Kept: the window, `e.type=1`, `e.media_type in (1,5)`,  
  `e.status=2`, `EXCL_PARTNERS`.  
  3.1.3 Select `e.id` only; write one id per line to the ids file.  
  3.1.4 Run once per test set; the ids file is the run's root (R4).  
  3.1.5 Require a ready source asset updated in the window: `exists()` on `flavor_asset`  
  (`entry_id=e.id`, `status=2`, `type=1`, `is_original=1`, `updated_at` in START..FINISH);  
  `exists()` keeps one id per entry.  
  3.1.6 The driver is checked by hand: ids-file lines minus the `#START…` header vs the  
  printed LIMIT; mysql ERRORs on stderr.  

### 3.2 Samples chunk generation

  3.2.1 The chunk query is the provenance route: `entry` → `batch_job_sep` (parent and  
  convert jobs) → source and output `flavor_asset` → `file_sync` → `flavor_params_output`.  
  3.2.2 Its driver derived table holds the chunk's literal id list (`where e.id in (…)`),  
  sliced out of the ids file; `join kaltura.entry e on e.id=e_inner.id` follows.  
  3.2.3 The select list carries the `route` (c25, `bj`) and `rca` (c26, empty) columns.  

### 3.3 Recovery query

  3.3.1 The fa/fs query: the asset-row join chain (`flavor_asset` src → `file_sync` →  
  `flavor_asset` out → `file_sync` → `flavor_params_output`), no `batch_job_sep`.  
  3.3.2 Add `left join file_sync fsl on fsl.id=fs.linked_id` and `coalesce` on `file_root` +  
  `file_path`, both sides (src and out).  
  3.3.3 Same column contract as the template, `route` = `asset`, c26 `rca` carrying the failing  
  stage — the chain is left-joined so every input id emits a row; see Appendix D.  
  3.3.4 Same placeholder for the id list.  

## 4. Test session samples generation

One python3 program (`samples_generate.py`) implements §4.1–§4.3: they share the per-chunk state
(ids in, yielded, recovered, still-dropped), so splitting them would mean writing that state to
disk only to read it back. It calls the bash scripts of §3.1–§3.3; it never calls `mysql`
directly. §4.4 states the run's invariant.

The per-chunk `chunk_<i>.csv` / `.err` files are **transient** — once the joint CSV and joint
report are final they hold nothing those do not, so `--outdir` defaults to `/tmp`; they are not
cleaned up by the script.

### 4.1 Chunk loop

  4.1.1 Read the ids file in chunks of N (N=1000 default).  
  4.1.2 `samples_chunk.sh` slices and quotes its own chunk from the ids file (FROM/COUNT);  
  `samples_recover.sh` takes the dropped ids as an unquoted comma list.  
  4.1.3 Execute; write `chunk_<i>.csv`.  
  4.1.4 Parse the chunk CSV's entry column into a set; subtract from the chunk → dropped ids.  
  4.1.5 If dropped is non-empty: substitute those ids into the recovery query, execute, append  
  its rows to `chunk_<i>.csv`.  
  4.1.6 Recompute dropped after recovery → still-dropped.  

### 4.2 Post-processing

  4.2.1 Aggregation: append `chunk_<i>.csv` to the joint CSV (header once), after each chunk.  
  A row with fewer than 26 fields is malformed: counted (`malformed_rows`) and written to the  
  joint as-is, without post-processing.  
  4.2.2 Delimiter: tab → `~` (the harness `test_ffmpeg8.php` splits on `~`).  
  4.2.3 Remove the doubled `//` in paths.  
  4.2.4 c23 `root_raw` — extract the value out of the truncated `custom_data` substring.  
  4.2.5 c24 `repl_raw` — same.  
  4.2.6 Remove the non-usable rows: drop every row whose c26 `rca` is non-empty. Runs BEFORE  
  the duplicate management of 4.2.7, so dedup and the per-entry cap operate on usable rows only.  
  Dropped rows stay in the joint CSV, their only source (`awk -F'~' '$26!="" && $26!="NULL"'`).  
  Outputs with a `copy` codec are kept: one stream may be copied while the other is encoded,  
  and the muxing still needs checking.  
  4.2.7 Manage duplicates: duplicate rows on the same asset id → collapse to a single row;  
  multiple assets per entry → keep up to N random assets per entry (`--max-assets`, default 2; 0 = no cap).  
  4.2.8 Correct the source (c5) of the final CSV from prod's convert log, `<c7>.conv.log` on S3. Its `-i`  
  names the file that prod's output was made from. Checked rows: every `route=asset` row, where the DB  
  gives the promoted copy; and every `bj` row whose output is stored under another entry than c1 and the  
  source's, because the entry was trimmed or replaced after the convert. Only c5 changes. A row with no  
  log, not exactly one source in it, or a source missing on S3 is removed from the final CSV; it stays in  
  the joint CSV. The counts and the removed rows are in the joint report. Needs S3 access, so it runs on a  
  pod. `--fix-sources <csv> --final <csv>` runs this step alone on an existing final CSV.  

### 4.3 Reporting

  4.3.1 Write the joint report (R14) as ONE file. Header: run params, REVIEW note (extract  
  the still-dropped entries from the joint CSV — entries whose every row has c26 `rca`  
  non-empty — and check them for edge cases), CONSIDER note (distribution histograms, to be produced from the CSVs once sample-set  
  generation is complete).  
  Written once after the loop, in this order: session totals (ids_in, yielded_entries,  
  recovered_entries, still_dropped, no_row_at_all, malformed_rows, mysql_errors); `rca`  
  breakdown (still_dropped entries per c26 `rca`); lists (no_row_at_all_ids, chunk-prefixed  
  `mysql_error` lines). No per-chunk blocks, no timings, no `rc`. On a mid-run failure, use the  
  chunk `.err` files and the joint CSV.  
  4.3.2 Anomaly and rare-value checks are not in the report; run them on demand from the  
  CSVs (`<CSV>` = final or joint CSV, `~`-delimited, 26 cols):  
  4.3.2.1 Duration: "From `<CSV>`, count rows with c9 `dur` `==0`, `>0 and <3`, and `>43200`  
  (three separate counts); list entry + asset ids for each."  
  4.3.2.2 fps: "From `<CSV>`, extract the fps from `-r` in c8 `cmd_lines`; show its  
  distribution; list rows whose fps is outside {23.976, 24, 25, 29.97, 30, 48, 50, 59.94, 60,  
  119.88, 120}, with entry + asset ids."  
  4.3.2.3 Empty command: "From `<CSV>`, count rows with empty c8 `cmd_lines`; list entry +  
  asset ids."  
  4.3.2.4 Empty output codec: "From `<CSV>`, count rows with empty c15 `ast_vid`, excluding  
  audio-only rows, and rows with empty c16 `ast_audio`, excluding video-only rows; audio-only /  
  video-only is determined from c8 `cmd_lines`. List entry + asset ids."  
  4.3.2.5 Rares (rare = a value in less than 1% of `final` rows): "From the final CSV  
  (`~`-delimited, 26 cols), list c13 `flavor` values occurring in less than 1% of rows, with  
  their counts and entry + asset ids; show the full value spread (value, count, %) for c14  
  `ast_frmt`, c15 `ast_vid` and c16 `ast_audio`."  

### 4.4 Validation

  4.4.1 yielded + recovered + still_dropped = ids_in, per chunk and per session.  

## Appendix A — Driver query

`samples_driver.sh` — verbatim. The file is canonical; this appendix is the record.

```bash
# /bin/bash
#######################################################
# V2 stage 1 -- driver generation
#   docs/sample-extract-design-v2.md  §2.2, §3.1
#
# Selects the window's candidate entry ids (e.id only).
# Evaluated ONCE; the ids file freezes the sample so rand() cannot re-roll.
#
# stdout = a '#START=... FINISH=...' line, then entry ids, one per line
#          -> redirect to the ids file
# stderr = settings + the query + timing
#
#   bash samples_driver.sh > entries.ids
#   bash samples_driver.sh 2026-09-06 2026-09-11 1000 > entries.ids
#   bash samples_driver.sh 2026-09-06 2026-09-11 1000 full > entries.ids
#
# MODE ($4): ratio (default) = 'rand()<RATIO' + 'limit LIMIT' -- stops at LIMIT, so
#            the ids concentrate early in the scan order when LIMIT is reached;
#            full = 'order by rand()' + 'limit LIMIT' -- random over the full window.
#######################################################
START="'${1:-2026-09-06}'";FINISH="'${2:-2026-09-11}'";
LIMIT="${3:-1000}"
MODE="${4:-ratio}"
RATIO=0.25
case "$MODE" in
  ratio) RAND_COND="and rand()<$RATIO"; ORDER_BY="" ;;
  full)  RAND_COND="";                  ORDER_BY="order by rand()" ;;
  *) echo "samples_driver.sh: MODE must be ratio|full, got '$MODE'" >&2; exit 2 ;;
esac
# Kaltura internal test/QA partner accounts. Their content is synthetic and not
# representative of customer media, so it is excluded from the ff6->8 verification set.
EXCL_PARTNERS="203422,2464251,1578831"
########################################################
Q="
select e.id
from kaltura.entry e
where (e.updated_at>$START and e.updated_at<$FINISH)
  and e.type=1 and e.media_type in (1,5) and e.status=2
  and e.partner_id not in ($EXCL_PARTNERS)
  and exists(select 1 from kaltura.flavor_asset src
             where src.entry_id=e.id and src.status=2 and src.type=1
               and src.is_original=1
               and src.updated_at>$START and src.updated_at<$FINISH)
  $RAND_COND
  $ORDER_BY
  limit $LIMIT
"
# DB route (as query_jobs.dev.sh): local (WSL via SDM, after 'source kaltura.env;
# export KALTURA_DB_PORT') when KALTURA_DB_PORT is set; else the read-only defaults file
if [[ -n "$KALTURA_DB_PORT" ]]; then
  MYSQL_CONN=(-h127.0.0.1 -P"$KALTURA_DB_PORT"); DB_ROUTE="SDM 127.0.0.1:${KALTURA_DB_PORT}"
else
  if [[ -z "${DB_SRV}" ]]; then DB_SRV="nvp1-db-operation1b.nvp1.ovp.kaltura.prod"; fi
  if [[ -z "${KALTURA_REGION}" ]]; then KALTURA_REGION=$(hostname | awk -F'-' '{print $1}'); fi
  if [[ -z "${SCRIPTS_FOLDER}" ]]; then SCRIPTS_FOLDER=/web/content/shared/bin/scripts; fi
  MYSQL_CNF="${SCRIPTS_FOLDER}/kaltura_read_${KALTURA_REGION}.cnf"
  MYSQL_CONN=(--defaults-extra-file="${MYSQL_CNF}" -h"${DB_SRV}"); DB_ROUTE="DB_SRV=${DB_SRV}  CNF=${MYSQL_CNF}"
fi
{
  echo "== samples_driver.sh -- V2 driver generation"
  TZ=America/New_York date
  echo "START=$START  FINISH=$FINISH  LIMIT=$LIMIT  MODE=$MODE  RATIO=${RATIO}"
  echo "EXCL_PARTNERS=$EXCL_PARTNERS"
  echo "DB: ${DB_ROUTE}"
  echo "== query"
  echo "$Q"
  echo "== run"
} >&2
echo "#START=${START//\'/} FINISH=${FINISH//\'/}"
time mysql "${MYSQL_CONN[@]}" -NB -e "$Q"
```

## Appendix B — Chunk processing query template

`samples_chunk.sh` — verbatim. The file is canonical; this appendix is the record.

```bash
# /bin/bash
#######################################################
# V2 stage 2 -- chunked samples generation (bj route)
#   docs/sample-extract-design-v2.md  §2.3, §3.2, Appendix B
#
# The provenance (batch_job_sep) query over a literal id list, sliced out of
# the ids file. The driver is frozen upstream in that file, so rand() cannot
# re-roll here.
#
# stdout = the result rows, NOTHING else -> redirect to chunk_<i>.csv
# stderr = settings + the query + timing
#
#   bash samples_chunk.sh entries.ids 1 1000 hdr > chunk_0.csv
#   bash samples_chunk.sh entries.ids 1001 1000 > chunk_1.csv
#
# $1 = ids file (one entry id per line)
# $2 = from  -- 1-based line number of the first id in the chunk
# $3 = count -- ids in the chunk
# $4 = 'hdr' to emit the header row (first chunk only); omit otherwise
#
# output = 26 columns: cols 1-24 + route (c25, const 'bj') + rca (c26, empty on
#          every bj row).
#######################################################
if [ $# -lt 3 ]; then
  echo "usage: bash samples_chunk.sh <ids_file> <from> <count> [hdr]" >&2
  exit 2
fi
IDSFILE="$1"; FROM="$2"; COUNT="$3"; HDR="${4:-}"
if [ ! -f "$IDSFILE" ]; then echo "samples_chunk.sh: no such ids file: $IDSFILE" >&2; exit 2; fi
TO=$((FROM+COUNT-1))
IDS=$(sed -n "${FROM},${TO}p" "$IDSFILE" | sed "s/^/'/;s/\$/'/" | paste -sd,)
if [ -z "$IDS" ]; then echo "samples_chunk.sh: empty slice ${FROM}..${TO} of $IDSFILE" >&2; exit 2; fi
N_IN=$(sed -n "${FROM},${TO}p" "$IDSFILE" | wc -l)
########################################################
H="
select 'entry', 'source', 'partner', 'updated', 'src_path', 'asset', 'ast_path', 'cmd_lines', 'dur',
  '|||', 'src_frmt', 'src_vid', 'flavor', 'ast_frmt', 'ast_vid', 'ast_audio', 'ast_wid', 'ast_hgt','created',
  'engine', 'b_src_path', 'srctype', 'root_raw', 'repl_raw', 'route', 'rca';
"
[ "$HDR" = "hdr" ] || H=""
Q="$H
select e.id, faSrc.id, faSrc.partner_id, faSrc.updated_at,
  substring_index(substring_index(substring_index(bjc.data,'actualFileSyncLocalPath\";s:',-1),'\"',2),'\"',-1),
  faAst.id, concat(fs.file_root,fs.file_path), fo.command_lines, round(faAst.size*8*1.024/faAst.bitrate),
  '|||',
  faSrc.container_format, faSrc.video_codec_id, faAst.flavor_params_id, fo.format, fo.video_codec, fo.audio_codec, fo.width, fo.height, faSrc.created_at,
  bjc.job_sub_type,
  substring_index(substring_index(substring_index(bjp.data,'inputFileSyncLocalPath\";s:',-1),'\"',2),'\"',-1),
  e.source,
  substring(e.custom_data,locate('rootEntryId\";',e.custom_data),40),
  substring(e.custom_data,locate('replacementStatus\";',e.custom_data),30),
  'bj', ''
  from (
  select e.id
  from kaltura.entry e
  where e.id in ($IDS)
) e_inner
  join kaltura.entry e on e.id=e_inner.id,
  kaltura.batch_job_sep bjp, kaltura.flavor_asset faSrc,
  kaltura.batch_job_sep bjc, kaltura.flavor_asset faAst,
  kaltura.file_sync fs, kaltura.flavor_params_output fo
where bjp.entry_id=e.id and bjp.job_type=10
  and bjp.data like '%flavorAssetId\";s:%' and bjp.data like '%inputFileSyncLocalPath\";s:%'
  and faSrc.id=substring_index(substring_index(substring_index(bjp.data,'flavorAssetId\";s:',-1),'\"',2),'\"',-1)
  and faSrc.type=1
  and bjc.entry_id=e.id and bjc.job_type=0 and bjc.status=5 and bjc.object_type=4
  and bjc.job_sub_type<100
  and faAst.id=bjc.object_id
  and faAst.status=2 and faAst.type=1
  and faAst.id=fs.object_id and faAst.partner_id=fs.partner_id and faAst.version=fs.version
  and fs.status=2 and fs.dc=2 and !isnull(fs.file_path)
  and fs.object_type=4 and fs.object_sub_type=1
  and fo.flavor_asset_id=faAst.id
"
# DB route (as query_jobs.dev.sh): local (WSL via SDM, after 'source kaltura.env;
# export KALTURA_DB_PORT') when KALTURA_DB_PORT is set; else the read-only defaults file
if [[ -n "$KALTURA_DB_PORT" ]]; then
  MYSQL_CONN=(-h127.0.0.1 -P"$KALTURA_DB_PORT"); DB_ROUTE="SDM 127.0.0.1:${KALTURA_DB_PORT}"
else
  if [[ -z "${DB_SRV}" ]]; then DB_SRV="nvp1-db-operation1b.nvp1.ovp.kaltura.prod"; fi
  if [[ -z "${KALTURA_REGION}" ]]; then KALTURA_REGION=$(hostname | awk -F'-' '{print $1}'); fi
  if [[ -z "${SCRIPTS_FOLDER}" ]]; then SCRIPTS_FOLDER=/web/content/shared/bin/scripts; fi
  MYSQL_CNF="${SCRIPTS_FOLDER}/kaltura_read_${KALTURA_REGION}.cnf"
  MYSQL_CONN=(--defaults-extra-file="${MYSQL_CNF}" -h"${DB_SRV}"); DB_ROUTE="DB_SRV=${DB_SRV}  CNF=${MYSQL_CNF}"
fi
{
  echo "== samples_chunk.sh -- V2 chunk processing (route=bj)"
  TZ=America/New_York date
  echo "IDSFILE=$IDSFILE  FROM=$FROM  COUNT=$COUNT  TO=$TO  ids_in=$N_IN  header=${HDR:-no}"
  echo "DB: ${DB_ROUTE}"
  echo "== query"
  echo "$Q"
  echo "== run"
} >&2
time mysql "${MYSQL_CONN[@]}" -NB -e "$Q"
```

## Appendix C — Drops processing query template

`samples_recover.sh` — verbatim. The file is canonical; this appendix is the record.

```bash
# /bin/bash
#######################################################
# V2 stage 2b -- drops recovery (asset route)
#   docs/sample-extract-design-v2.md  §2.4, §3.3, Appendix C
#
# The asset-row join chain (flavor_asset src -> file_sync -> flavor_asset out
# -> file_sync -> flavor_params_output). NO batch_job_sep -- these entries were
# dropped by the bj route, in most cases for want of a bj row of any kind.
#
# Consequence (R10): src_path here is the ASSET ROW's path, i.e. the promoted
# asset on promotion entries -- that is CC1. route='asset' marks every such row;
# it must not be read as a claim about what prod encoded.
#
# EVERY input id emits at least one row (R6). The chain is left-joined and all
# stage conditions sit in their `on` clauses, so a stage that fails produces a
# row with NULLs from there rightward and c26 rca naming the stage. `where`
# carries the id list ONLY -- any stage condition left in `where` would
# re-filter after the join and cancel it.
#
#   usable row  = rca ''         (this is the sample count, NOT the row count)
#   dropped row = rca non-empty
#
# rca values, left to right along the chain. Each pair is
# <stage>_out_of_window (the row exists, the date window excluded it -- a LEGIT
# filter-out) vs no_<stage> (the row does not exist at all -- something went
# wrong):
#   no_src / src_out_of_window        no output asset ready in window
#   no_srcfs / srcfs_out_of_window    no_out_asset / out_out_of_window
#   no_fs / fs_out_of_window          no_path (LINK unresolved after one hop)
#   no_fo                             ('' = usable)
# src.created_at and src.updated_at share `src_out_of_window` -- not split.
#
# `recorded_live` (e.source=36, Kaltura recorded Live) takes precedence over every
# stage label: these entries have no transcoding phase, so a missing stage is
# expected, not a defect. A source-36 row that clears every stage still gets ''.
#
# stdout = the result rows, NOTHING else -> append to chunk_<i>.csv
# stderr = settings + the query + timing
#
#   bash samples_recover.sh "1_abc12345,1_def67890" > rec_0.csv
#   bash samples_recover.sh "1_abc12345,1_def67890" 2026-09-06 2026-09-11 hdr > rec_0.csv
#
# $1 = comma-separated entry ids, unquoted (the loop holds the dropped set in
#      memory per §4.1.4 -- no per-chunk dropped-ids file)
# $2 = START  (default 2026-09-06, as samples_driver.sh)
# $3 = FINISH (default 2026-09-11, as samples_driver.sh)
# $4 = 'hdr' to emit the header row; omit otherwise
#
# The five date conditions sit in the `on` of their own table, not in `where`:
# src.updated_at, srcfs.updated_at, fa.updated_at,
# fs.updated_at (all START..FINISH) and src.created_at>START (open-ended, no
# FINISH). They are NOT redundant with the driver's window -- the driver selects
# on entry.updated_at, and a new entry can be linked to old assets.
#
# c8 cmd_lines falls back to the ROOT entry's asset. On a clip/derived entry the
# encode ran on the root, so the clip's own flavor_params_output row is created
# with command_lines EMPTY (verified on 1_100pmdlv: the clip's fo rows are 51 s
# younger than the root's and carry NULL command_lines, while c14-c18 -- format,
# codecs, dimensions -- ARE populated and identical to the root's, so only c8
# needs the fallback). The root asset is reached WITHOUT parsing custom_data:
# the clip's file_sync is a LINK (file_type=2), and fs.linked_id points at the
# ROOT asset's own sync row, whose object_id IS the root asset (rfa) -- its fo
# row (rfo) carries the command line. One hop, same as the path resolution.
#
# output = the same 26-column contract as samples_chunk.sh.
#   c20 engine    = '' -- batch_job_sep is not joined
#   c21 b_src_path= '' -- batch_job_sep is not joined
#   c22-c24 come from `entry`, so they are populated on every row
#   c25 route     = 'asset' (provenance, not usability -- see rca for that)
#   c26 rca       = '' on a usable row, the failing stage on a dropped one
#######################################################
if [ $# -lt 1 ]; then
  echo "usage: bash samples_recover.sh \"<id,id,...>\" [start] [finish] [hdr]" >&2
  exit 2
fi
IDLIST="$1"
START="'${2:-2026-09-06}'";FINISH="'${3:-2026-09-11}'";
HDR="${4:-}"
IDS=$(echo "$IDLIST" | tr ',' '\n' | sed '/^$/d' | sed "s/^/'/;s/\$/'/" | paste -sd,)
if [ -z "$IDS" ]; then echo "samples_recover.sh: empty id list" >&2; exit 2; fi
N_IN=$(echo "$IDLIST" | tr ',' '\n' | sed '/^$/d' | wc -l)
########################################################
H="
select 'entry', 'source', 'partner', 'updated', 'src_path', 'asset', 'ast_path', 'cmd_lines', 'dur',
  '|||', 'src_frmt', 'src_vid', 'flavor', 'ast_frmt', 'ast_vid', 'ast_audio', 'ast_wid', 'ast_hgt','created',
  'engine', 'b_src_path', 'srctype', 'root_raw', 'repl_raw', 'route', 'rca';
"
[ "$HDR" = "hdr" ] || H=""
Q="$H
select e.id, src.id, src.partner_id, src.updated_at,
  concat(coalesce(srcfs.file_root,srcfsl.file_root),coalesce(srcfs.file_path,srcfsl.file_path)),
  fa.id, concat(coalesce(fs.file_root,fsl.file_root),coalesce(fs.file_path,fsl.file_path)),
  coalesce(fo.command_lines,rfo.command_lines),
  case when fa.bitrate>0 then round(fa.size*8*1.024/fa.bitrate) end,
  '|||',
  src.container_format, src.video_codec_id, fa.flavor_params_id, fo.format, fo.video_codec, fo.audio_codec, fo.width, fo.height, src.created_at,
  '', '',
  e.source,
  substring(e.custom_data,locate('rootEntryId\";',e.custom_data),40),
  substring(e.custom_data,locate('replacementStatus\";',e.custom_data),30),
  'asset',
  case when e.source=36
         and (src.id is null or srcfs.id is null or fa.id is null or fs.id is null
              or coalesce(fs.file_path,fsl.file_path) is null or fo.id is null)
       then 'recorded_live'
       when src.id is null then
         case when exists(select 1 from kaltura.flavor_asset a where a.entry_id=e.id
                            and a.status=2 and a.type=1 and a.is_original=1)
              then 'src_out_of_window' else 'no_src' end
       when srcfs.id is null then
         case when exists(select 1 from kaltura.file_sync x where x.object_id=src.id
                            and x.partner_id=src.partner_id and x.original=1 and x.status=2
                            and x.object_type=4 and x.object_sub_type=1)
              then 'srcfs_out_of_window' else 'no_srcfs' end
       when fa.id is null then
         case when exists(select 1 from kaltura.flavor_asset a where a.entry_id=e.id
                            and a.status=2 and a.type=1 and a.is_original=0)
              then 'out_out_of_window' else 'no_out_asset' end
       when fs.id is null then
         case when exists(select 1 from kaltura.file_sync x where x.object_id=fa.id
                            and x.partner_id=fa.partner_id and x.status=2 and x.dc=2
                            and x.object_type=4 and x.object_sub_type=1)
              then 'fs_out_of_window' else 'no_fs' end
       when coalesce(fs.file_path,fsl.file_path) is null then 'no_path'
       when fo.id is null then 'no_fo'
       else '' end
  from kaltura.entry e
  left join kaltura.flavor_asset src on src.entry_id=e.id
    and src.status=2 and src.type=1 and src.is_original=1
    and (src.updated_at>$START and src.updated_at<$FINISH)
    and src.created_at>$START
  left join kaltura.file_sync srcfs on srcfs.object_id=src.id and srcfs.partner_id=src.partner_id
    and srcfs.original=1 and srcfs.status=2 and srcfs.object_type=4 and srcfs.object_sub_type=1
    and (srcfs.updated_at>$START and srcfs.updated_at<$FINISH)
  left join kaltura.file_sync srcfsl on srcfsl.id=srcfs.linked_id
  left join kaltura.flavor_asset fa on fa.entry_id=e.id
    and fa.status=2 and fa.type=1 and fa.is_original=0
    and (fa.updated_at>$START and fa.updated_at<$FINISH)
  left join kaltura.file_sync fs on fs.object_id=fa.id and fs.partner_id=fa.partner_id
    and fs.status=2 and fs.dc=2 and fs.object_type=4 and fs.object_sub_type=1
    and (fs.updated_at>$START and fs.updated_at<$FINISH)
  left join kaltura.file_sync fsl on fsl.id=fs.linked_id
  left join kaltura.flavor_params_output fo on fo.flavor_asset_id=fa.id
  left join kaltura.flavor_asset rfa on rfa.id=fsl.object_id and fsl.object_type=4
  left join kaltura.flavor_params_output rfo on rfo.flavor_asset_id=rfa.id
where e.id in ($IDS)
"
# DB route (as query_jobs.dev.sh): local (WSL via SDM, after 'source kaltura.env;
# export KALTURA_DB_PORT') when KALTURA_DB_PORT is set; else the read-only defaults file
if [[ -n "$KALTURA_DB_PORT" ]]; then
  MYSQL_CONN=(-h127.0.0.1 -P"$KALTURA_DB_PORT"); DB_ROUTE="SDM 127.0.0.1:${KALTURA_DB_PORT}"
else
  if [[ -z "${DB_SRV}" ]]; then DB_SRV="nvp1-db-operation1b.nvp1.ovp.kaltura.prod"; fi
  if [[ -z "${KALTURA_REGION}" ]]; then KALTURA_REGION=$(hostname | awk -F'-' '{print $1}'); fi
  if [[ -z "${SCRIPTS_FOLDER}" ]]; then SCRIPTS_FOLDER=/web/content/shared/bin/scripts; fi
  MYSQL_CNF="${SCRIPTS_FOLDER}/kaltura_read_${KALTURA_REGION}.cnf"
  MYSQL_CONN=(--defaults-extra-file="${MYSQL_CNF}" -h"${DB_SRV}"); DB_ROUTE="DB_SRV=${DB_SRV}  CNF=${MYSQL_CNF}"
fi
{
  echo "== samples_recover.sh -- V2 drops recovery (route=asset)"
  TZ=America/New_York date
  echo "ids_in=$N_IN  START=$START  FINISH=$FINISH  header=${HDR:-no}"
  echo "DB: ${DB_ROUTE}"
  echo "== query"
  echo "$Q"
  echo "== run"
} >&2
time mysql "${MYSQL_CONN[@]}" -NB -e "$Q"
```

## Appendix D — c26 `rca` and the recovery output contract

### D.1 What the recovery output holds

Every id handed to `samples_recover.sh` emits **at least one row** (R6) — usable rows and dropped
rows in the same CSV. The chain is fully `left join`ed and **every stage condition sits in that
table's `on`**; `where` carries the id list only. A stage that fails therefore yields NULLs from
that point rightward instead of removing the row, and c26 names the stage.

Two consequences:

- **Row count ≠ sample count.** The sample count is the number of rows with `rca=''`. A count of
  lines in the CSV over-counts by the dropped rows.
- Anything left in `where` would re-filter after the join and cancel it; that is why the date
  conditions sit in the `on` clauses.

### D.2 The values

Each stage contributes a **pair**: the row exists but the date window excluded it (a legitimate
filter-out), or the row does not exist at all (something went wrong). The pair is distinguished by
an `exists` subquery repeating that stage's conditions **minus the dates**.

| c26 `rca` | stage | meaning |
|---|---|---|
| `''` | — | usable row. **Count these for the sample count.** |
| `src_out_of_window` | `src` (`is_original=1`) | a ready source asset exists, its `updated_at`/`created_at` fall outside the window. Legit filter-out. |
| `no_src` | `src` | no ready source asset of any date. Something went wrong. |
| `srcfs_out_of_window` | `srcfs` | the source's original `file_sync` exists, `updated_at` outside the window. Legit. |
| `no_srcfs` | `srcfs` | no original `file_sync` on the source asset at all. Wrong. |
| `out_out_of_window` | `fa` (`is_original=0`) | output assets exist, `updated_at` outside the window. Legit. |
| `no_out_asset` | `fa` | the entry has no ready output asset at all. Wrong. |
| `fs_out_of_window` | `fs` | the output asset's dc2 `file_sync` exists, `updated_at` outside the window. Legit. |
| `no_fs` | `fs` | no dc2 `file_sync` on the output asset. Wrong. |
| `no_path` | `fs`/`fsl` | the sync carries no `file_path` and the LINK is still unresolved after **one** `linked_id` hop. Wrong (LINK chains deeper than one hop also land here). |
| `no_fo` | `fo` | no `flavor_params_output` row for the output asset. Wrong. |

The order in the `case` is the chain order, so the value names the **first** stage that failed;
later stages are not evaluated.

`src.updated_at` and `src.created_at` **share** `src_out_of_window` — deliberately not split.

### D.3 Why the date conditions stay

The five conditions (`src.updated_at`, `srcfs.updated_at`, `fa.updated_at`, `fs.updated_at` in
START..FINISH, plus `src.created_at>START`) are **not** redundant with the driver's
`entry.updated_at` window: a new entry can be linked to **old** assets. The asset-level windows are
what make a row a sample *of the window*, so they stay — and that is precisely what makes the two
`*_out_of_window` labels meaningful rather than noise.

Moving the five conditions out of the `on` clauses into the `rca` `case` was tested: the per-entry
`rca` labels came out identical, at ~4× the `rca` rows and ~2.8× the recovery time. They stay in
the `on` clauses.

### D.4 c8 `cmd_lines` — the root fallback

c8 is `coalesce(fo.command_lines, rfo.command_lines)`.

On a clip / derived entry the encode ran on the **root**. The clip gets its own
`flavor_params_output` rows — format, codecs, dimensions (c14–c18) all populated and identical to
the root's — but `command_lines` is **empty**. Observed on `1_100pmdlv`: the clip's `fo` rows carry
NULL `command_lines`, while c14–c18 match the root's. So **only c8 needs the fallback**, not c14–c18.

The root asset is reached **without parsing `custom_data`**. The clip's output `file_sync` is a LINK
(`file_type=2`, NULL `file_path`) and `fs.linked_id` points at the **root asset's own sync row**,
whose `object_id` *is* the root asset:

```
fs.linked_id -> fsl  ->  rfa (fsl.object_id, fsl.object_type=4)  ->  rfo (rfo.flavor_asset_id=rfa.id)
```

One hop — the same hop the path resolution already does. `rootEntryId` is `custom_data`-only
(`entry` has no `root_entry_id` column), so this route avoids the blob
entirely.
