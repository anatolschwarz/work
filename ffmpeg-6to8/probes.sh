# /bin/bash
#######################################################
# probes.sh -- DB probes for the no-bj recovery inquiry
#   work/ffmpeg-6to8/_inquiry_nobj_entries_2026-09-15.md  steps 9-14
#
# Same shape as qqq_ffm8.sh: settings at the top, one `mysql -NB -e` per probe,
# every probe remarked. Uncomment ONE block, run, post the output.
#
#   bash probes.sh > p0.res 2>&1
#
# E = the recovery-processed clip entry (sourceType 35, rootEntryId 1_yj846n1j)
# R = its root entry
# D0/D1 = 5+5 entries dropped by BOTH the bj route and the recovery route
#######################################################
START="'2026-09-06'";FINISH="'2026-09-11'";
E="'1_100pmdlv'"
R="'1_yj846n1j'"
D0="'0_6gz2ck5u','0_7muuljph','0_fpgtguej','0_p7yi2myn','0_vdtwck57'"
D1="'1_0o7vsuhy','1_15r4675p','1_162shqd6','1_2dhlo7jy','1_40c8bhlo'"
########################################################
# PROBE 0 (step 9) -- is rootEntryId a real column on `entry`, or custom_data only?
# Decides how every later probe and the fixed recovery query reach the root entry.
#TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
#show columns from kaltura.entry like '%root%';
#show columns from kaltura.entry like '%parent%';
#show columns from kaltura.entry like '%replac%';
#describe kaltura.entry
#"
#exit
########################################################
# PROBE A (step 10) -- batch_job_sep presence: clip vs root.
# Tests the hypothesis: the clip has no bj rows of its own; the conversion ran
# on the root entry (or nowhere).
# n_bj     = rows of ANY job_type          n_bj10   = CONVERT_PROFILE (job_type=10)
# n_bj0    = CONVERT (job_type=0)          n_bj0_ok = CONVERT status=5 object_type=4
#TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
#select 'entry','srctype','n_bj','n_bj10','n_bj0','n_bj0_ok';
#select e.id, e.source,
#  (select count(*) from kaltura.batch_job_sep b where b.entry_id=e.id),
#  (select count(*) from kaltura.batch_job_sep b where b.entry_id=e.id and b.job_type=10),
#  (select count(*) from kaltura.batch_job_sep b where b.entry_id=e.id and b.job_type=0),
#  (select count(*) from kaltura.batch_job_sep b where b.entry_id=e.id and b.job_type=0
#     and b.status=5 and b.object_type=4)
#  from kaltura.entry e
#  where e.id in ($E,$R);
#"
#exit
########################################################
# PROBE B (step 11) -- asset / file_sync shape: clip vs root.
# The recovery row's c5/c7 both carry the ROOT's entry id in the path, so the
# clip's syncs are expected to be LINKs into the root's files.
# n_fs_lnk = file_type=2 (LINK)   n_fo_cmd = flavor_params_output with command_lines
#TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
#select 'entry','srctype','n_fa','n_fa_rdy','n_fs','n_fs_lnk','n_fs_pth','n_fo','n_fo_cmd';
#select e.id, e.source,
#  (select count(*) from kaltura.flavor_asset fa where fa.entry_id=e.id),
#  (select count(*) from kaltura.flavor_asset fa where fa.entry_id=e.id and fa.status=2 and fa.type=1),
#  (select count(*) from kaltura.flavor_asset fa, kaltura.file_sync fs
#     where fa.entry_id=e.id and fs.object_id=fa.id and fs.object_type=4 and fs.object_sub_type=1),
#  (select count(*) from kaltura.flavor_asset fa, kaltura.file_sync fs
#     where fa.entry_id=e.id and fs.object_id=fa.id and fs.object_type=4 and fs.object_sub_type=1
#       and fs.file_type=2),
#  (select count(*) from kaltura.flavor_asset fa, kaltura.file_sync fs
#     where fa.entry_id=e.id and fs.object_id=fa.id and fs.object_type=4 and fs.object_sub_type=1
#       and !isnull(fs.file_path)),
#  (select count(*) from kaltura.flavor_asset fa, kaltura.flavor_params_output fo
#     where fa.entry_id=e.id and fo.flavor_asset_id=fa.id),
#  (select count(*) from kaltura.flavor_asset fa, kaltura.flavor_params_output fo
#     where fa.entry_id=e.id and fo.flavor_asset_id=fa.id and !isnull(fo.command_lines))
#  from kaltura.entry e
#  where e.id in ($E,$R);
#"
#exit
########################################################
# PROBE C (step 12) -- c8 cmd_lines came back NULL on all 38 recovery rows.
# Per asset on clip and root: is command_lines NULL on the clip's fo rows while
# the ROOT's carry text? If yes, the recovery route must read fo via the root.
#TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
#select 'entry','asset','flavor','ast_orig','ast_ver','fo_id','cmd_null','cmd_len','fo_created';
#select fa.entry_id, fa.id, fa.flavor_params_id, fa.is_original, fa.version,
#  fo.id, isnull(fo.command_lines), length(fo.command_lines), fo.created_at
#  from kaltura.flavor_asset fa, kaltura.flavor_params_output fo
#  where fa.entry_id in ($E,$R)
#    and fo.flavor_asset_id=fa.id
#  order by fa.entry_id, fa.flavor_params_id;
#"
#exit
########################################################
# PROBE D (step 13) -- the LINK chain on both entries' syncs.
# kFileSyncUtils::resolve() recurses by PK; V2 carries ONE hop. depth tells
# whether one hop is enough here.
# l1_* = the row at fs.linked_id   l2_* = the row at l1.linked_id
#TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
#select 'entry','asset','fs_id','fs_dc','fs_type','fs_orig','fs_path','l1_id','l1_type','l1_path','l2_id','l2_type','l2_path';
#select fa.entry_id, fa.id, fs.id, fs.dc, fs.file_type, fs.original, fs.file_path,
#  l1.id, l1.file_type, l1.file_path,
#  l2.id, l2.file_type, l2.file_path
#  from kaltura.flavor_asset fa
#  join kaltura.file_sync fs on fs.object_id=fa.id and fs.object_type=4 and fs.object_sub_type=1
#  left join kaltura.file_sync l1 on l1.id=fs.linked_id
#  left join kaltura.file_sync l2 on l2.id=l1.linked_id
#  where fa.entry_id in ($E,$R)
#  order by fa.entry_id, fa.id, fs.dc;
#"
#exit
########################################################
# PROBE E (step 14) -- the 10 entries dropped by BOTH routes (5 x 0_, 5 x 1_).
# One row each, stage counters left to right; the FIRST ZERO names the stage
# that kills the entry. root_raw = the rootEntryId slice out of custom_data.
#TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
#select 'entry','srctype','status','e_upd','root_raw','repl_raw','n_bj','n_bj0_ok','n_fa','n_fa_rdy','n_fa_orig','n_fa_out','n_fs','n_fs_pth','n_fo';
#select e.id, e.source, e.status, e.updated_at,
#  substring(e.custom_data,locate('rootEntryId\";',e.custom_data),40),
#  substring(e.custom_data,locate('replacementStatus\";',e.custom_data),30),
#  (select count(*) from kaltura.batch_job_sep b where b.entry_id=e.id),
#  (select count(*) from kaltura.batch_job_sep b where b.entry_id=e.id and b.job_type=0
#     and b.status=5 and b.object_type=4),
#  (select count(*) from kaltura.flavor_asset fa where fa.entry_id=e.id),
#  (select count(*) from kaltura.flavor_asset fa where fa.entry_id=e.id and fa.status=2 and fa.type=1),
#  (select count(*) from kaltura.flavor_asset fa where fa.entry_id=e.id and fa.is_original=1
#     and fa.status=2 and fa.type=1),
#  (select count(*) from kaltura.flavor_asset fa where fa.entry_id=e.id and fa.is_original=0
#     and fa.status=2 and fa.type=1),
#  (select count(*) from kaltura.flavor_asset fa, kaltura.file_sync fs
#     where fa.entry_id=e.id and fs.object_id=fa.id and fs.object_type=4 and fs.object_sub_type=1),
#  (select count(*) from kaltura.flavor_asset fa, kaltura.file_sync fs
#     where fa.entry_id=e.id and fs.object_id=fa.id and fs.object_type=4 and fs.object_sub_type=1
#       and !isnull(coalesce(fs.file_path,(select l.file_path from kaltura.file_sync l where l.id=fs.linked_id)))),
#  (select count(*) from kaltura.flavor_asset fa, kaltura.flavor_params_output fo
#     where fa.entry_id=e.id and fo.flavor_asset_id=fa.id)
#  from kaltura.entry e
#  where e.id in ($D0,$D1);
#"
#exit
########################################################
########################################################
# PROBE F -- which of samples_recover.sh's five date conditions kills the 10.
# PROBE E showed no stage counter is zero, so the drop is a date filter.
# src_* = the ONE is_original=1 asset; the 5 conditions in samples_recover.sh are:
#   src.updated_at in (START,FINISH)     srcfs.updated_at in (START,FINISH)
#   src.created_at > START               fa.updated_at in (START,FINISH)
#   fs.updated_at in (START,FINISH)
# Counters are CUMULATIVE left to right: the first one that hits 0 is the killer.
#TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
#select 'entry','src_id','src_crt','src_upd','srcfs_upd','n_src_win','n_src_crt','n_srcfs_win','n_out','n_out_win','n_fs_win';
#select e.id,
#  (select fa.id from kaltura.flavor_asset fa where fa.entry_id=e.id
#     and fa.is_original=1 and fa.status=2 and fa.type=1 limit 1),
#  (select fa.created_at from kaltura.flavor_asset fa where fa.entry_id=e.id
#     and fa.is_original=1 and fa.status=2 and fa.type=1 limit 1),
#  (select fa.updated_at from kaltura.flavor_asset fa where fa.entry_id=e.id
#     and fa.is_original=1 and fa.status=2 and fa.type=1 limit 1),
#  (select max(fs.updated_at) from kaltura.flavor_asset fa, kaltura.file_sync fs
#     where fa.entry_id=e.id and fa.is_original=1 and fa.status=2 and fa.type=1
#       and fs.object_id=fa.id and fs.partner_id=fa.partner_id
#       and fs.original=1 and fs.status=2 and fs.object_type=4 and fs.object_sub_type=1),
#  (select count(*) from kaltura.flavor_asset fa where fa.entry_id=e.id
#     and fa.is_original=1 and fa.status=2 and fa.type=1
#     and fa.updated_at>$START and fa.updated_at<$FINISH),
#  (select count(*) from kaltura.flavor_asset fa where fa.entry_id=e.id
#     and fa.is_original=1 and fa.status=2 and fa.type=1
#     and fa.updated_at>$START and fa.updated_at<$FINISH and fa.created_at>$START),
#  (select count(*) from kaltura.flavor_asset fa, kaltura.file_sync fs
#     where fa.entry_id=e.id and fa.is_original=1 and fa.status=2 and fa.type=1
#       and fa.updated_at>$START and fa.updated_at<$FINISH and fa.created_at>$START
#       and fs.object_id=fa.id and fs.partner_id=fa.partner_id
#       and fs.original=1 and fs.status=2 and fs.object_type=4 and fs.object_sub_type=1
#       and fs.updated_at>$START and fs.updated_at<$FINISH),
#  (select count(*) from kaltura.flavor_asset fa where fa.entry_id=e.id
#     and fa.is_original=0 and fa.status=2 and fa.type=1),
#  (select count(*) from kaltura.flavor_asset fa where fa.entry_id=e.id
#     and fa.is_original=0 and fa.status=2 and fa.type=1
#     and fa.updated_at>$START and fa.updated_at<$FINISH),
#  (select count(*) from kaltura.flavor_asset fa, kaltura.file_sync fs
#     where fa.entry_id=e.id and fa.is_original=0 and fa.status=2 and fa.type=1
#       and fa.updated_at>$START and fa.updated_at<$FINISH
#       and fs.object_id=fa.id and fs.partner_id=fa.partner_id
#       and fs.status=2 and fs.dc=2 and fs.object_type=4 and fs.object_sub_type=1
#       and fs.updated_at>$START and fs.updated_at<$FINISH)
#  from kaltura.entry e
#  where e.id in ($D0,$D1);
#"
#exit
########################################################
########################################################
# PROBE G -- does the clip's own flavor_params_output row carry c14-c18, or is
# command_lines the only empty field? Decides whether the root-fo fallback must
# cover format/codecs/dimensions too, or c8 alone.
# Left block = the clip's fo, reached as samples_recover.sh reaches it
# (fo.flavor_asset_id = the clip's asset). Right block = the ROOT's fo for the
# same flavor_params_id, reached via fs.linked_id -> the root asset's sync row.
TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
select 'entry','asset','flavor','fo_id','cmd_len','format','vcodec','acodec','wid','hgt','r_asset','r_fo_id','r_cmd_len','r_format','r_vcodec','r_acodec','r_wid','r_hgt';
select fa.entry_id, fa.id, fa.flavor_params_id,
  fo.id, length(fo.command_lines), fo.format, fo.video_codec, fo.audio_codec, fo.width, fo.height,
  rfa.id, rfo.id, length(rfo.command_lines), rfo.format, rfo.video_codec, rfo.audio_codec, rfo.width, rfo.height
  from kaltura.flavor_asset fa
  join kaltura.file_sync fs on fs.object_id=fa.id and fs.partner_id=fa.partner_id
    and fs.status=2 and fs.dc=2 and fs.object_type=4 and fs.object_sub_type=1
  left join kaltura.flavor_params_output fo on fo.flavor_asset_id=fa.id
  left join kaltura.file_sync fsl on fsl.id=fs.linked_id
  left join kaltura.flavor_asset rfa on rfa.id=fsl.object_id and fsl.object_type=4
  left join kaltura.flavor_params_output rfo on rfo.flavor_asset_id=rfa.id
  where fa.entry_id=$E and fa.status=2 and fa.type=1
  order by fa.flavor_params_id;
"
exit
########################################################
