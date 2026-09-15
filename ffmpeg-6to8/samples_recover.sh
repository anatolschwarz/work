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
# stdout = the result rows, NOTHING else -> append to chunk_<i>.csv
# stderr = settings + the query + timing
#
#   bash samples_recover.sh "1_abc12345,1_def67890" > rec_0.csv
#   bash samples_recover.sh "1_abc12345,1_def67890" 2026-09-06 2026-09-11 hdr > rec_0.csv
#
# $1 = comma-separated entry ids, unquoted (the loop holds the dropped set in
#      memory per §3.4.4 -- no per-chunk dropped-ids file)
# $2 = START  (default 2026-09-06, as samples_driver.sh)
# $3 = FINISH (default 2026-09-11, as samples_driver.sh)
# $4 = 'hdr' to emit the header row; omit otherwise
#
# The original's five date conditions are kept verbatim: src.updated_at,
# srcfs.updated_at, fa.updated_at, fs.updated_at (all START..FINISH) and
# src.created_at>START (open-ended, no FINISH).
#
# output = the same 26-column contract as samples_chunk.sh.
#   c20 engine    = '' -- batch_job_sep is not joined
#   c21 b_src_path= '' -- batch_job_sep is not joined
#   c22-c24 come from `entry`, so they are populated as on the bj route
#   c25 route     = 'asset'
#   c26 rca       = '' (filled by inquiry post-processing)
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
  fo.command_lines, round(fa.size*8*1.024/fa.bitrate),
  '|||',
  src.container_format, src.video_codec_id, fa.flavor_params_id, fo.format, fo.video_codec, fo.audio_codec, fo.width, fo.height, src.created_at,
  '', '',
  e.source,
  substring(e.custom_data,locate('rootEntryId\";',e.custom_data),40),
  substring(e.custom_data,locate('replacementStatus\";',e.custom_data),30),
  'asset', ''
  from (
  select e.id
  from kaltura.entry e
  where e.id in ($IDS)
) e_inner
  join kaltura.entry e on e.id=e_inner.id
  join kaltura.flavor_asset src on src.entry_id=e.id
  join kaltura.file_sync srcfs on srcfs.object_id=src.id and srcfs.partner_id=src.partner_id
  left join kaltura.file_sync srcfsl on srcfsl.id=srcfs.linked_id
  join kaltura.flavor_asset fa on fa.entry_id=e.id
  join kaltura.file_sync fs on fs.object_id=fa.id and fs.partner_id=fa.partner_id
  left join kaltura.file_sync fsl on fsl.id=fs.linked_id
  join kaltura.flavor_params_output fo on fo.flavor_asset_id=fa.id
where (src.updated_at>$START and src.updated_at<$FINISH)
  and src.status=2 and src.type=1 and src.is_original=1
  and (srcfs.updated_at>$START and srcfs.updated_at<$FINISH)
  and srcfs.original=1 and srcfs.status=2 and srcfs.object_type=4 and srcfs.object_sub_type=1
  and src.created_at>$START
  and fa.status=2 and fa.type=1 and fa.is_original=0 and (fa.updated_at>$START and fa.updated_at<$FINISH)
  and (fs.updated_at>$START and fs.updated_at<$FINISH)
  and fs.status=2 and fs.dc=2 and fs.object_type=4 and fs.object_sub_type=1
  and !isnull(coalesce(fs.file_path,fsl.file_path))
"
{
  echo "== samples_recover.sh -- V2 drops recovery (route=asset)"
  TZ=America/New_York date
  echo "ids_in=$N_IN  START=$START  FINISH=$FINISH  header=${HDR:-no}"
  echo "DB_SRV=${DB_SRV}  DB_USR=${DB_USR}"
  echo "== query"
  echo "$Q"
  echo "== run"
} >&2
time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "$Q"
