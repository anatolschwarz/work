# /bin/bash
#######################################################
# v1 -- entry-driven, provenance-paired (batch_job_sep)
# driver      = entry (one row per entry; see _handoff_2026-09-11_claude.md §2)
# provenance  = CONVERT_PROFILE (job_type=10) names the source
#               CONVERT         (job_type=0)  names the output
# output      = the original's 19 columns, same order, same expressions
START="'2026-09-06'";FINISH="'2026-09-11'";
#RATIO=0.25
#######################################################
# CC1 probe -- entries with >1 is_original flavor asset (promote-and-drop)
#TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
#select 'cc1_entry', 'cc1_partner', 'n_orig';
#select fa.entry_id, fa.partner_id, count(*)
#  from kaltura.flavor_asset fa
#  where (fa.updated_at>$START and fa.updated_at<$FINISH)
#    and fa.type=1 and fa.is_original=1
#  group by fa.entry_id, fa.partner_id
#  having count(*)>1
#  limit 20;
#"
#exit
#######################################################
TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
select 'entry', 'source', 'partner', 'updated', 'src_path', 'asset', 'ast_path', 'cmd_lines', 'dur',
  '|||', 'src_frmt', 'src_vid', 'flavor', 'ast_frmt', 'ast_vid', 'ast_audio', 'ast_wid', 'ast_hgt','created',
  'b_src_path', 'engine', 'ast_ver', 'fs_ver', 'fo_astver';
select e.id, faSrc.id, faSrc.partner_id, faSrc.updated_at,
  substring_index(substring_index(substring_index(bjp.data,'inputFileSyncLocalPath\";s:',-1),'\"',2),'\"',-1),
  faAst.id, concat(fs.file_root,fs.file_path), fo.command_lines, round(faAst.size*8*1.024/faAst.bitrate),
  '|||',
  faSrc.container_format, faSrc.video_codec_id, faAst.flavor_params_id, fo.format, fo.video_codec, fo.audio_codec, fo.width, fo.height, faSrc.created_at,
  substring_index(substring_index(substring_index(bjc.data,'actualFileSyncLocalPath\";s:',-1),'\"',2),'\"',-1),
  bjc.job_sub_type, faAst.version, fs.version, fo.flavor_asset_version
  from (
  select e.id, e.partner_id
  from kaltura.entry e
  where (e.updated_at>$START and e.updated_at<$FINISH)
    and e.type=1 and e.media_type in (1,5) and e.status=2
    and e.partner_id not in (203422,2464251,1578831)
    #and rand()<\$RATIO
  limit 1000
) e, kaltura.batch_job_sep bjp, kaltura.flavor_asset faSrc,
    kaltura.batch_job_sep bjc, kaltura.flavor_asset faAst, kaltura.file_sync fs, kaltura.flavor_params_output fo
where bjp.entry_id=e.id and bjp.job_type=10
  and bjp.data like '%flavorAssetId\";s:%' and bjp.data like '%inputFileSyncLocalPath\";s:%'
  and faSrc.id=substring_index(substring_index(substring_index(bjp.data,'flavorAssetId\";s:',-1),'\"',2),'\"',-1)
  and faSrc.type=1

  and bjc.entry_id=e.id and bjc.job_type=0 and bjc.status=5
  and faAst.id=bjc.object_id and bjc.object_type=4
  and faAst.status=2 and faAst.type=1

  and faAst.id=fs.object_id and faAst.partner_id=fs.partner_id and faAst.version=fs.version
  and fs.status=2 and fs.dc=2 and !isnull(fs.file_path)
  and fs.object_type=4 and fs.object_sub_type=1
  and fo.flavor_asset_id=faAst.id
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
