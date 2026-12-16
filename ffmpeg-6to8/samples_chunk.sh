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
#          to _probe_v1_verscond_2026-09-12.res for the §4.4.1 comparison.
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
