# /bin/bash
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
