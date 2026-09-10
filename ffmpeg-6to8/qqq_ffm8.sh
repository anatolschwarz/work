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

#ENTRY="'1_lm9tt3i1'"; ASSET="'1_ydfppz93'"   # the CC1 case, created 2026-05-01
#ENTRY="'1_ti41hx62'"                         # single-original entry, provenance proof
# Q8 CC1 candidate: n_orig=2, deleted 1_v9a5dvvw (webm) vs ready 1_3a7hf72g (isom)
ENTRY="'1_0088qffp'"
ASSET="'1_mdr8quz5'"

TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "

-- Q0: EVERY flavor asset on the entry, any status, original or not. Orientation:
--     tells us how many is_original assets there are and what the outputs are,
--     before any of the narrower queries below.
-- select '--Q0','asset','is_orig','params','status','ver','frmt','vcodec','wxh','size','created';
-- select '', fa.id, fa.is_original, fa.flavor_params_id, fa.status, fa.version,
--   fa.container_format, fa.video_codec_id, concat(fa.width,'x',fa.height), fa.size, fa.created_at
-- from kaltura.flavor_asset fa
-- where fa.entry_id=$ENTRY and fa.type=1
-- order by fa.is_original desc, fa.created_at, fa.id;

-- Q1: every is_original=1 asset on the entry, ANY status. Expect 1_fu52lvnk (webm)
--     alongside 1_r6n6ghih (mp4).
-- select '--Q1','asset','status','deleted_at','is_orig','ver','frmt','vcodec','wxh','size','created','updated';
-- select '', fa.id, fa.status, fa.deleted_at, fa.is_original, fa.version,
--   fa.container_format, fa.video_codec_id, concat(fa.width,'x',fa.height), fa.size,
--   fa.created_at, fa.updated_at
-- from kaltura.flavor_asset fa
-- where fa.entry_id=$ENTRY and fa.type=1 and fa.is_original=1
-- order by fa.created_at;

-- Q2: every file_sync for those source assets, ANY status/original/dc.
--     Shows which paths still resolve and at which version.
-- select '--Q2','asset','fs_id','ver','orig','status','dc','sub','linked_id','lnk','path','updated';
-- select '', fs.object_id, fs.id, fs.version, fs.original, fs.status, fs.dc, fs.object_sub_type,
--   fs.linked_id, fs.link_count, concat(fs.file_root, fs.file_path), fs.updated_at
-- from kaltura.file_sync fs, kaltura.flavor_asset fa
-- where fa.entry_id=$ENTRY and fa.type=1 and fa.is_original=1
--   and fs.object_id=fa.id and fs.object_type=4
-- order by fs.object_id, fs.version, fs.dc;

-- Q3: the tested output flavor + its stored command line. The '-i' path in
--     command_lines is the only in-DB record of what actually fed the encode.
--     Check its form: resolved path, token, or NULL (NULL => CC2).
-- select '--Q3','asset','flavor_params','status','ver','fo_entry','fo_asset_ver','cmd_lines';
-- select '', fa.id, fa.flavor_params_id, fa.status, fa.version,
--   fo.entry_id, fo.flavor_asset_version, fo.command_lines
-- from kaltura.flavor_asset fa left join kaltura.flavor_params_output fo
--   on fo.flavor_asset_id=fa.id
-- where fa.entry_id=$ENTRY and fa.id=$ASSET;

-- Q4: candidate corrected pairing - bind the source by PROVENANCE instead of
--     entry_id, matching the source file_sync path inside the output's command line.
--     PROVISIONAL: only valid if Q3 shows a resolved path in command_lines.
-- select '--Q4','entry','src_asset','src_status','src_path','out_asset','matched';
-- select '', fa.entry_id, src.id, src.status, concat(srcfs.file_root, srcfs.file_path),
--   fa.id, 'by-cmdline'
-- from kaltura.flavor_asset src, kaltura.file_sync srcfs,
--      kaltura.flavor_asset fa, kaltura.flavor_params_output fo
-- where fa.entry_id=$ENTRY and fa.id=$ASSET and fa.type=1
--   and fo.flavor_asset_id=fa.id
--   and src.entry_id=fa.entry_id and src.type=1 and src.is_original=1
--   and srcfs.object_id=src.id and srcfs.object_type=4 and srcfs.object_sub_type=1
--   and srcfs.file_path is not null
--   and fo.command_lines like concat('%', srcfs.file_path, '%');

-- Q5: corrected source pick, no provenance column needed.
--     Rule: among is_original=1 assets of the entry take the EARLIEST created_at
--     (the actual ingest), ANY status; take its dc=2 sub_type=1 file_sync,
--     accepting status 2 READY or 3 DELETED (bytes stay on storage), ignoring
--     file_sync.original (the webm's dc=2 row has original=0).
--     Expect: 1_fu52lvnk_11.webm
-- select '--Q5','entry','out_asset','src_asset','src_status','src_ver','fs_status','fs_dc','src_path';
-- select '', fa.entry_id, fa.id, src.id, src.status, src.version, srcfs.status, srcfs.dc,
--   concat(srcfs.file_root, srcfs.file_path)
-- from kaltura.flavor_asset fa, kaltura.flavor_asset src, kaltura.file_sync srcfs
-- where fa.entry_id=$ENTRY and fa.id=$ASSET and fa.type=1
--   and src.entry_id=fa.entry_id and src.type=1 and src.is_original=1
--   and srcfs.object_id=src.id and srcfs.object_type=4 and srcfs.object_sub_type=1
--   and srcfs.dc=2 and srcfs.status in (2,3) and srcfs.file_path is not null
-- order by src.created_at, srcfs.version desc
-- limit 1;

-- Q6: PROVENANCE probe - batch_job_sep. The CONVERT job that produced the output
--     asset records the source it was actually handed.
--     Verified in kaltura-server 23.6.0:
--       batch_job_sep.object_id  = the OUTPUT flavor asset id   (kJobsManager.php:601)
--       batch_job_sep.object_type= 4 BatchJobObjectType::ASSET  (BatchJobObjectType.php:12)
--       batch_job_sep.job_type   = 0 BatchJobType::CONVERT      (BatchJobType.php:8)
--       batch_job_sep.data       = PHP serialize() of kConvertJobData (BatchJob.php:537)
--     Inside data: kConvartableJobData::srcFileSyncs = array<kSourceFileSyncDescriptor>,
--     each carrying fileSyncLocalPath + actualFileSyncLocalPath + fileSyncRemoteUrl
--     (kFileSyncDescriptor.php) and, decisively, assetId + assetParamsId
--     (kSourceFileSyncDescriptor.php, set at kJobsManager.php:557-559).
--     So the SOURCE ASSET ID itself is recorded - real provenance, not a path guess.
--     Private props serialize with NUL-prefixed keys, so match on the bare name.
--     Two things this settles at once: (a) is a 2026-05 row still retained,
--     (b) does data actually hold a resolved path/assetId rather than a file_sync id.
--     ENTRY-SCOPED (not just one output asset): every job of any type on the entry,
--     so we also see the job types surrounding CONVERT.
-- select '--Q6','job_id','job_type','sub','status','obj_id','obj_type','created','finish','dc','data_len','has_srcFileSyncs';
-- select '', bj.id, bj.job_type, bj.job_sub_type, bj.status, bj.object_id, bj.object_type,
--   bj.created_at, bj.finish_time, bj.dc, length(bj.data),
--   locate('srcFileSyncs', bj.data)
-- from kaltura.batch_job_sep bj
-- where bj.entry_id=$ENTRY
-- order by bj.id;

-- Q6b: the recorded source, cut out of the serialized blob. 200-char windows,
--      read them by eye - no unserialize available in SQL.
-- select '--Q6b','job_id','out_asset','window_assetId','window_fileSyncLocalPath','window_actualPath';
-- select '', bj.id, bj.object_id,
--   substr(bj.data, locate('assetId', bj.data), 200),
--   substr(bj.data, locate('fileSyncLocalPath', bj.data), 200),
--   substr(bj.data, locate('actualFileSyncLocalPath', bj.data), 200)
-- from kaltura.batch_job_sep bj
-- where bj.entry_id=$ENTRY and bj.object_type=4 and bj.job_type=0
-- order by bj.id;

-- Q6d: the WHOLE serialized blob of the entry's first CONVERT job. Only way to see
--      the real structure of srcFileSyncs rather than guess at offsets.
-- select '--Q6d','job_id','out_asset','data';
-- select '', bj.id, bj.object_id, bj.data
-- from kaltura.batch_job_sep bj
-- where bj.entry_id=$ENTRY and bj.object_type=4 and bj.job_type=0
-- order by bj.id limit 1;

-- Q6c: every CONVERT job on the entry, not just the one output asset - shows whether
--      sibling flavors of the same entry were fed DIFFERENT sources (the CC1 signature).
-- select '--Q6c','job_id','sub','status','out_asset','created','data_len','window_assetId';
-- select '', bj.id, bj.job_sub_type, bj.status, bj.object_id, bj.created_at, length(bj.data),
--   substr(bj.data, locate('assetId', bj.data), 120)
-- from kaltura.batch_job_sep bj
-- where bj.entry_id=$ENTRY and bj.object_type=4 and bj.job_type=0
-- order by bj.id;

-- Q7: retention window. PK-ordered single row = oldest batch_job_sep still on the
--     table. If that timestamp is newer than the sample date window, the whole
--     batch_job_sep route is dead for historical samples regardless of Q6.
-- select '--Q7','oldest_job_id','oldest_created';
-- select '', bj.id, bj.created_at from kaltura.batch_job_sep bj order by bj.id limit 1;
-- select '--Q7b','newest_job_id','newest_created';
-- select '', bj.id, bj.created_at from kaltura.batch_job_sep bj order by bj.id desc limit 1;

-- Q8: CC1 DETECTOR - entries with more than one is_original=1 asset. Detection only:
--     n_orig>1 => the entry_id-only src<->fa pairing is ambiguous.
--     n_orig=1 => CC1 impossible on that entry. No retention dependency.
--     Scope: last 2 days, 20 entries.
-- select '--Q8','entry','n_orig','ready','deleted','assets(id:status:frmt)';
-- select '', fa.entry_id, count(*), sum(fa.status=2), sum(fa.status=3),
--   group_concat(concat(fa.id,':',fa.status,':',fa.container_format) order by fa.updated_at)
-- from kaltura.flavor_asset fa
-- where fa.type=1 and fa.is_original=1
--   and fa.updated_at > date_sub(now(), interval 2 hour)
-- group by fa.entry_id
-- having count(*)>1
-- limit 20;

-- ############ CC1 candidate inquiry - entry 1_0088qffp / asset 1_mdr8quz5 ############

-- Q12: every flavor asset on the entry, orientation for reading the job rows below.
--      Also locates 1_mdr8quz5, which Q8 did not list (Q8 shows is_original=1 only).
select '--Q12','asset','is_orig','params','status','ver','frmt','vcodec','wxh','size','created';
select '', fa.id, fa.is_original, fa.flavor_params_id, fa.status, fa.version,
  fa.container_format, fa.video_codec_id, concat(fa.width,'x',fa.height), fa.size, fa.created_at
from kaltura.flavor_asset fa
where fa.entry_id=$ENTRY and fa.type=1
order by fa.is_original desc, fa.created_at, fa.id;

-- Q9: ALL bj rows carrying this entry_id - every job_type, every object_type.
--     object_type=1 rows are entry-scoped jobs; object_type=4 are asset-scoped.
--     The job tree (parent/root/bulk) is the point: it shows what sequence of
--     operations produced the two is_original assets.
select '--Q9','job_id','type','sub','status','obj_id','obj_type','partner','created','updated','finish','dc','parent','root','bulk','lock_id','data_len';
select '', bj.id, bj.job_type, bj.job_sub_type, bj.status, bj.object_id, bj.object_type,
  bj.partner_id, bj.created_at, bj.updated_at, bj.finish_time, bj.dc,
  bj.parent_job_id, bj.root_job_id, bj.bulk_job_id, bj.batch_job_lock_id, length(bj.data)
from kaltura.batch_job_sep bj
where bj.entry_id=$ENTRY
order by bj.id;

-- Q10: ALL bj rows for the asset itself, deliberately NOT constrained by entry_id.
--      If the asset was produced under a different (temp) entry - the CC2 shape -
--      that row shows up here and is absent from Q9.
select '--Q10','job_id','type','sub','status','entry','obj_id','obj_type','partner','created','updated','finish','dc','parent','root','bulk','lock_id','data_len';
select '', bj.id, bj.job_type, bj.job_sub_type, bj.status, bj.entry_id, bj.object_id,
  bj.object_type, bj.partner_id, bj.created_at, bj.updated_at, bj.finish_time, bj.dc,
  bj.parent_job_id, bj.root_job_id, bj.bulk_job_id, bj.batch_job_lock_id, length(bj.data)
from kaltura.batch_job_sep bj
where bj.object_id=$ASSET and bj.object_type=4
order by bj.id;

-- Q11: the provenance windows for every CONVERT job on the entry. With n_orig=2 this
--      is the disambiguation: which of the two is_original assets each output was
--      actually handed. Private props are NUL-delimited, so match bare names.
--      job_sub_type added 2026-09-10: for job_type=0 it carries the conversionEngineType
--      id (2 FFMPEG / 92 CHUNKED_FFMPEG / 99 FFMPEG_AUX), set at kJobsManager.php:588.
--      Source-verified but never observed - this probe records it.
select '--Q11','job_id','out_asset','sub','created','window_assetId','window_srcPath','window_destPath','window_logPath';
select '', bj.id, bj.object_id, bj.job_sub_type, bj.created_at,
  substr(bj.data, locate('assetId', bj.data), 60),
  substr(bj.data, locate('actualFileSyncLocalPath', bj.data), 140),
  substr(bj.data, locate('destFileSyncLocalPath', bj.data), 140),
  substr(bj.data, locate('logFileSyncLocalPath', bj.data), 140)
from kaltura.batch_job_sep bj
where bj.entry_id=$ENTRY and bj.object_type=4 and bj.job_type=0
order by bj.id;

-- Q13: the WHOLE blob of every NON-CONVERT job on the entry - types 10 CONVERT_PROFILE,
--      14 EXTRACT_MEDIA, 11 POSTCONVERT, and whatever 11492 is. Q11 read only job_type=0,
--      so these 5 rows are unexamined. Blobs are 276-1570 B, so print them entire.
select '--Q13','job_id','type','sub','obj_id','obj_type','created','data';
select '', bj.id, bj.job_type, bj.job_sub_type, bj.object_id, bj.object_type,
  bj.created_at, bj.data
from kaltura.batch_job_sep bj
where bj.entry_id=$ENTRY and bj.job_type<>0
order by bj.id;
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
