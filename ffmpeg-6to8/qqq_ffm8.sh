# /bin/bash
# case - switched source
# testing sample -  entry 1_lm9tt3i1 / asset 1_ydfppz93
# wrong source - entry/flavors/t3/i1/1_lm9tt3i1_1_r6n6ghih_1.mp4
# correct source - entry/flavors/t3/i1/1_lm9tt3i1_1_fu52lvnk_11.webm
#
# PROBE - one entry, no rand, no date windows. Goal: return the webm source.
# flavor_asset.status: -1 ERROR 0 QUEUED 1 CONVERTING 2 READY 3 DELETED 4 N/A
#   5 TEMP 6 WAIT_FOR_CONVERT 7 IMPORTING 8 VALIDATING   (asset.php:16-61)
#   -> the dropped original is status=3, so 'status=2' hides it. 'status!=200' is a no-op.
# The date windows are a second way to lose it: the original's file_sync row is older
#   than the output's, so srcfs.updated_at BETWEEN START/FINISH can exclude it.
# The original query pairs src<->fa on entry_id ALONE - no provenance link. Hence CC1.

ENTRY="'1_lm9tt3i1'"
ASSET="'1_ydfppz93'"

TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "

-- Q1: every is_original=1 asset on the entry, ANY status. Expect 1_fu52lvnk (webm)
--     alongside 1_r6n6ghih (mp4).
select '--Q1','asset','status','deleted_at','is_orig','ver','frmt','vcodec','wxh','size','created','updated';
select '', fa.id, fa.status, fa.deleted_at, fa.is_original, fa.version,
  fa.container_format, fa.video_codec_id, concat(fa.width,'x',fa.height), fa.size,
  fa.created_at, fa.updated_at
from kaltura.flavor_asset fa
where fa.entry_id=$ENTRY and fa.type=1 and fa.is_original=1
order by fa.created_at;

-- Q2: every file_sync for those source assets, ANY status/original/dc.
--     Shows which paths still resolve and at which version.
select '--Q2','asset','fs_id','ver','orig','status','dc','sub','linked_id','lnk','path','updated';
select '', fs.object_id, fs.id, fs.version, fs.original, fs.status, fs.dc, fs.object_sub_type,
  fs.linked_id, fs.link_count, concat(fs.file_root, fs.file_path), fs.updated_at
from kaltura.file_sync fs, kaltura.flavor_asset fa
where fa.entry_id=$ENTRY and fa.type=1 and fa.is_original=1
  and fs.object_id=fa.id and fs.object_type=4
order by fs.object_id, fs.version, fs.dc;

-- Q3: the tested output flavor + its stored command line. The '-i' path in
--     command_lines is the only in-DB record of what actually fed the encode.
--     Check its form: resolved path, token, or NULL (NULL => CC2).
select '--Q3','asset','flavor_params','status','ver','fo_entry','fo_asset_ver','cmd_lines';
select '', fa.id, fa.flavor_params_id, fa.status, fa.version,
  fo.entry_id, fo.flavor_asset_version, fo.command_lines
from kaltura.flavor_asset fa left join kaltura.flavor_params_output fo
  on fo.flavor_asset_id=fa.id
where fa.entry_id=$ENTRY and fa.id=$ASSET;

-- Q4: candidate corrected pairing - bind the source by PROVENANCE instead of
--     entry_id, matching the source file_sync path inside the output's command line.
--     PROVISIONAL: only valid if Q3 shows a resolved path in command_lines.
select '--Q4','entry','src_asset','src_status','src_path','out_asset','matched';
select '', fa.entry_id, src.id, src.status, concat(srcfs.file_root, srcfs.file_path),
  fa.id, 'by-cmdline'
from kaltura.flavor_asset src, kaltura.file_sync srcfs,
     kaltura.flavor_asset fa, kaltura.flavor_params_output fo
where fa.entry_id=$ENTRY and fa.id=$ASSET and fa.type=1
  and fo.flavor_asset_id=fa.id
  and src.entry_id=fa.entry_id and src.type=1 and src.is_original=1
  and srcfs.object_id=src.id and srcfs.object_type=4 and srcfs.object_sub_type=1
  and srcfs.file_path is not null
  and fo.command_lines like concat('%', srcfs.file_path, '%');

-- Q5: corrected source pick, no provenance column needed.
--     Rule: among is_original=1 assets of the entry take the EARLIEST created_at
--     (the actual ingest), ANY status; take its dc=2 sub_type=1 file_sync,
--     accepting status 2 READY or 3 DELETED (bytes stay on storage), ignoring
--     file_sync.original (the webm's dc=2 row has original=0).
--     Expect: 1_fu52lvnk_11.webm
select '--Q5','entry','out_asset','src_asset','src_status','src_ver','fs_status','fs_dc','src_path';
select '', fa.entry_id, fa.id, src.id, src.status, src.version, srcfs.status, srcfs.dc,
  concat(srcfs.file_root, srcfs.file_path)
from kaltura.flavor_asset fa, kaltura.flavor_asset src, kaltura.file_sync srcfs
where fa.entry_id=$ENTRY and fa.id=$ASSET and fa.type=1
  and src.entry_id=fa.entry_id and src.type=1 and src.is_original=1
  and srcfs.object_id=src.id and srcfs.object_type=4 and srcfs.object_sub_type=1
  and srcfs.dc=2 and srcfs.status in (2,3) and srcfs.file_path is not null
order by src.created_at, srcfs.version desc
limit 1;
"
exit

#######################################################
# original
START="'2026-01-01'";FINISH="'2026-06-01'";
RATIO=0.25
TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
select 'entry', 'source', 'partner', 'updated', 'src_path', 'asset', 'ast_path', 'cmd_lines', 'dur', 
  '|||', 'src_frmt', 'src_vid', 'flavor', 'ast_frmt', 'ast_vid', 'ast_audio', 'ast_wid', 'ast_hgt','created';
select src.entry_id, src.id, src.partner_id, src.updated_at, concat(srcfs.file_root, srcfs.file_path),
  fa.id, concat(fs.file_root,fs.file_path), fo.command_lines, round(fa.size*8*1.024/fa.bitrate),
  '|||',
  src.container_format,src.video_codec_id, fa.flavor_params_id, fo.format,fo.video_codec, fo.audio_codec, fo.width, fo.height,src.created_at
  from (
  select fa.entry_id, fa.id, fa.partner_id, fa.updated_at,fa.container_format,fa.video_codec_id,fa.created_at
  from kaltura.flavor_asset fa
  where (fa.updated_at>$START and fa.updated_at<$FINISH) 
    and fa.status=2 and fa.type=1 and fa.is_original=1
	and fa.partner_id not in (203422,2464251,1578831)
    and rand()<$RATIO
) src, kaltura.file_sync srcfs, kaltura.flavor_asset fa, kaltura.file_sync fs, kaltura.flavor_params_output fo
where src.id=srcfs.object_id and src.partner_id=srcfs.partner_id
  and (srcfs.updated_at>$START and srcfs.updated_at<$FINISH)
  and srcfs.original=1 and srcfs.status=2 and srcfs.object_type=4 and srcfs.object_sub_type=1
 
  and src.entry_id=fa.entry_id and src.partner_id=srcfs.partner_id and src.created_at>$START
  and fa.status=2 and fa.is_original=0 and fa.type=1 and (fa.updated_at>$START and fa.updated_at<$FINISH)
  and fa.id=fs.object_id and (fs.updated_at>$START and fs.updated_at<$FINISH) #and fs.original=0
  and fs.status=2 and fs.dc=2 and !isnull(fs.file_path)
  and fs.object_type=4 and fs.object_sub_type=1
  and fo.flavor_asset_id=fa.id
#and fa.width<fa.height
"
