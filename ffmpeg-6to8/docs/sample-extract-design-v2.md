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
- R4  The run must be reproducible.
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

## 3. Implementation actions

### 3.1 Driver

  3.1.1 Extract v1's inner select (`qqq_ffm8.sh` L36–44) into a standalone script.  
  3.1.2 Restore `and rand()<$RATIO`; drop `limit 1000`; keep the window, `e.type=1`,  
  `e.media_type in (1,5)`, `e.status=2`, `EXCL_PARTNERS`.  
  3.1.3 Select `e.id` only; write one id per line to the ids file.  
  3.1.4 Run it once, keep the file.  

### 3.2 Samples chunk generation

  3.2.1 Copy v1 (L22–61) into a template file.  
  3.2.2 Replace the driver derived table body (`where … limit 1000`) with a placeholder for  
  the id list; keep `join kaltura.entry e on e.id=e_inner.id` and everything below unchanged.  
  3.2.3 Add the `route` column (constant `bj`) and the RCA flag columns to the select list.  
  3.2.4 Run test: one chunk over the ids file, header on; confirm 26 columns, `route=bj`,  
  and that cols 1–24 match `_probe_v1_verscond_2026-09-12.res` for the same ids.  

### 3.3 Recovery query

  3.3.1 Write the fa/fs query: original `qqq` join chain (`flavor_asset` src → `file_sync` →  
  `flavor_asset` out → `file_sync` → `flavor_params_output`), no `batch_job_sep`.  
  3.3.2 Add `left join file_sync fsl on fsl.id=fs.linked_id` and `coalesce` on `file_root` +  
  `file_path`, both sides (src and out).  
  3.3.3 Same column contract as the template, `route` = `asset`, RCA flags set.  
  3.3.4 Same placeholder for the id list.  
  3.3.5 Run test: the §3.2.4 chunk's drops (driver ids minus the entry ids in the chunk CSV),  
  header on; confirm 26 columns, `route=asset`, `engine` and `b_src_path` empty, and count  
  yielded vs still-dropped.  

### 3.4 Chunk loop

  3.4.1 Read the ids file in slices of N (N=1000 default).  
  3.4.2 Format the slice as a quoted comma list; substitute into the template placeholder.  
  3.4.3 Execute; write `chunk_<i>.csv`.  
  3.4.4 Parse the chunk CSV's entry column into a set; subtract from the slice → dropped ids.  
  3.4.5 If dropped is non-empty: substitute those ids into the recovery query, execute, append  
  its rows to `chunk_<i>.csv`.  
  3.4.6 Recompute dropped after recovery → still-dropped.  

### 3.5 Reporting

  3.5.1 Write `chunk_<i>.rep`: ids in, yielded entries, recovered entries, still-dropped  
  count, still-dropped ids, mysql errors, anomaly counts.  
  3.5.2 Define the anomaly set to detect.  

### 3.6 Aggregation

  3.6.1 Append `chunk_<i>.csv` to the joint CSV (header once) and `chunk_<i>.rep` to the joint  
  report, after each chunk.  

### 3.7 Validation

  3.7.1 Build a 1000-id file from the current driver window; run the loop; compare the joint  
  CSV against `_probe_v1_verscond_2026-09-12.res` — the `route=bj` rows must match.  
  3.7.2 Confirm yielded + still-dropped = ids in, on every chunk.  

### 3.8 Post-processing

  3.8.1 Delimiter: tab → `~` (the harness `test_ffmpeg8.php` splits on `~`).  
  3.8.2 Remove the doubled `//` in paths.  
  3.8.3 c23 `root_raw` — extract the value out of the truncated `custom_data` slice, or drop the column.  
  3.8.4 c24 `repl_raw` — same.  
  3.8.5 Manage duplicates: duplicate rows on the same asset id → collapse to a single row;  
  multiple assets per entry → keep up to N random assets per entry (e.g. 2).  

## Appendix A — Driver query

`samples_driver.sh` — verbatim. The file is canonical; this appendix is the record.

```bash
# /bin/bash
#######################################################
# V2 stage 1 -- driver generation
#   docs/sample-extract-design-v2.md  §2.2, §3.1
#
# v1's inner select (qqq_ffm8.sh L36-44) standalone. Selects e.id only.
# Evaluated ONCE; the ids file freezes the sample so rand() cannot re-roll.
#
# stdout = entry ids, one per line, NOTHING else -> redirect to the ids file
# stderr = settings + the query + timing
#
#   bash samples_driver.sh > entries.ids
#   bash samples_driver.sh 2026-09-06 2026-09-11 1000 > entries.ids
#
# rand() is remarked; LIMIT is the active cap. To sample: uncomment RATIO and
# the rand() line in the query, and set LIMIT high or remove it.
#######################################################
START="'${1:-2026-09-06}'";FINISH="'${2:-2026-09-11}'";
LIMIT="${3:-1000}"
#RATIO=0.25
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
  #and rand()<\$RATIO
limit $LIMIT
"
{
  echo "== samples_driver.sh -- V2 driver generation"
  TZ=America/New_York date
  echo "START=$START  FINISH=$FINISH  LIMIT=$LIMIT  RATIO=${RATIO:-<remarked>}"
  echo "EXCL_PARTNERS=$EXCL_PARTNERS"
  echo "DB_SRV=${DB_SRV}  DB_USR=${DB_USR}"
  echo "== query"
  echo "$Q"
  echo "== run"
} >&2
time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "$Q"
```

## Appendix B — Chunk processing query template

`samples_chunk.sh` — verbatim. The file is canonical; this appendix is the record.

```bash
# /bin/bash
#######################################################
# V2 stage 2 -- chunked samples generation (bj route)
#   docs/sample-extract-design-v2.md  §2.3, §3.2, Appendix B
#
# v1 (qqq_ffm8.sh L22-61) with the driver derived table's `where ... limit N`
# body replaced by a literal id list, sliced out of the ids file. The driver is
# frozen upstream in that file, so rand() cannot re-roll here.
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
# output = v1's 24 columns, unchanged, + route (const 'bj') + rca (empty here;
#          filled by inquiry post-processing) = 26. Cols 1-24 stay byte-identical
#          to _probe_v1_verscond_2026-09-12.res for the §3.7.1 comparison.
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
{
  echo "== samples_chunk.sh -- V2 chunk processing (route=bj)"
  TZ=America/New_York date
  echo "IDSFILE=$IDSFILE  FROM=$FROM  COUNT=$COUNT  TO=$TO  ids_in=$N_IN  header=${HDR:-no}"
  echo "DB_SRV=${DB_SRV}  DB_USR=${DB_USR}"
  echo "== query"
  echo "$Q"
  echo "== run"
} >&2
time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "$Q"
```

## Appendix C — Drops processing query template

TBD.
