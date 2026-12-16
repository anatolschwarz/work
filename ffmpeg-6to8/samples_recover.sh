# /bin/bash
#######################################################
# V2 stage 2b -- drops recovery (asset route)
#   docs/sample-extract-design-v2.md  §2.4, §3.3, Appendix C
#
# The original qqq join chain (flavor_asset src -> file_sync -> flavor_asset out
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
# The original's five date conditions are kept verbatim, moved from `where` into
# the `on` of their own table: src.updated_at, srcfs.updated_at, fa.updated_at,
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
