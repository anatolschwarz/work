# /bin/bash
#######################################################
# v1 -- entry-driven, provenance-paired (batch_job_sep)
# driver      = entry (one row per entry; see _handoff_2026-09-11_claude.md §2)
# provenance  = CONVERT_PROFILE (job_type=10) names the source
#               CONVERT         (job_type=0)  names the output
# joins       = inner (comma) joins, all conditions in WHERE -- an entry with no match
#               at any stage is dropped (867 of 1000 survive; the 133 all fail at
#               bjp/job_type=10). LEFT JOIN variant reverted 2026-09-12.
# output      = the original's 19 columns, same order, same expressions
#               + engine (last operational col) | b_src_path, srctype,
#                 root_raw, repl_raw (inquiry-only, 24 total)
# root_raw/repl_raw = custom_data slices, locate()-anchored so an absent key
#               yields '' (locate=0 -> substring returns empty). Extract the
#               value in post-processing, not in SQL.
START="'2026-09-06'";FINISH="'2026-09-11'";
#RATIO=0.25
# Kaltura internal test/QA partner accounts. Their content is synthetic and not
# representative of customer media, so it is excluded from the ff6->8 verification set.
EXCL_PARTNERS="203422,2464251,1578831"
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
# stage probe -- ALL 133 entries the driver yields but v1 drops (1000 - 867).
# One row per entry; each column counts the rows surviving that stage of v1's chain,
# as an independent correlated subquery (no join fanout). The FIRST ZERO
# left-to-right names the stage that drops the entry.
# n_bjp10  = CONVERT_PROFILE rows exist at all       n_bjpk = ... and carry both blob keys
# n_faSrc  = extracted source asset id resolves      n_bjc  = CONVERT status=5 rows
# n_faAst  = output asset READY                      n_fs   = file_sync with a path
# n_fo     = flavor_params_output row
# s_e_upd vs s_ast_created tests: entry touched recently, assets (and jobs) much older.
#DROPPED="'0_6gz2ck5u','0_6m7hslp9','0_7muuljph','0_d2xyrrtw','0_fpgtguej','0_p7yi2myn','0_vdtwck57','1_0o7vsuhy','1_100pmdlv','1_15r4675p','1_162shqd6','1_2dhlo7jy','1_40c8bhlo','1_40exabsb','1_479nibhg','1_479vhrpw','1_4eg959fe','1_4uthrjpy','1_4y42d4uo','1_4y4v1nh0','1_5evw1rnh','1_6dz2f1lb','1_6ihed9ou','1_6kvwkt1l','1_74klm8h4','1_78e5rv8b','1_7onqs4s4','1_7wery8kn','1_7zftegx3','1_8bkkhe46','1_8c4qhlg2','1_8l0h3zxn','1_963fvh5o','1_ba7yftxq','1_bbme2948','1_bogxva0n','1_c62crlod','1_c8p7lkbt','1_chw5zju1','1_d5xb7wkl','1_du3bzgf4','1_du8qwpts','1_dvz4zusg','1_e8m7gv2f','1_e9s6lyoj','1_eb29mosp','1_fev43pi1','1_fq4cof26','1_g5rztltu','1_g9wpahpt','1_ggqxt8qd','1_gomc9d6j','1_hie3xu9y','1_hmllvkxc','1_ijg2txik','1_iti5c74u','1_iuyzo7l6','1_ixduizvo','1_iygmsmmd','1_jbd9pcj9','1_jcuit59r','1_k3oekbnm','1_k89e2c4t','1_k8eyatxk','1_kjzg9qwr','1_l7cukfz8','1_ls7iib4r','1_lu6qusoh','1_lvjniclw','1_m3d9054i','1_m89ieapn','1_mmh8323v','1_mqjc9khm','1_mtcszfhi','1_myow8dr5','1_myuw68c1','1_mzbr9kne','1_n1r691ig','1_nduzf8nv','1_ngtc2ew3','1_nmneeb3r','1_nss3eu83','1_nu97v3l0','1_oapw0hs1','1_pamcvo95','1_pmrd4lx6','1_q55zzemr','1_qj5xu49x','1_qn4k4yv2','1_qrsas0hs','1_qza9l34x','1_r7firysk','1_re3ljbli','1_rskfk3x9','1_rx8s4qz8','1_rybuvf9v','1_sdh18ajs','1_siq0wpzg','1_sl03vgah','1_srcfq7p2','1_szf9wm3t','1_umkp27cv','1_usm79fop','1_uuvvd28r','1_uycilgfo','1_uzux3isr','1_v2soxxzk','1_v4yvawmo','1_vfvyuz9n','1_vpw9upoi','1_vt5k2gy8','1_w0m8dp3k','1_w0t8gl53','1_war7t1ee','1_whlmsfxm','1_whmknu7q','1_wrgr9xd4','1_x0va8pd4','1_x6xy0zih','1_x9qbop4u','1_xcees9sb','1_xisqupn5','1_xj982u5y','1_xvxmmw6p','1_xxm2wyev','1_yh72q00w','1_z2qnm7uo','1_z7pby5ae','1_z8qjf95o','1_z9m11d1l','1_zmdw7364','1_zqfat4az','1_zrbxnq65'"
#TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
#select 's_entry','s_srctype','s_e_upd','s_ast_created','n_bjp10','n_bjpk','n_faSrc','n_bjc','n_faAst','n_fs','n_fo';
#select e.id, e.source, e.updated_at,
#  (select max(fa.created_at) from kaltura.flavor_asset fa where fa.entry_id=e.id and fa.type=1),
#  (select count(*) from kaltura.batch_job_sep b
#     where b.entry_id=e.id and b.job_type=10),
#  (select count(*) from kaltura.batch_job_sep b
#     where b.entry_id=e.id and b.job_type=10
#       and b.data like '%flavorAssetId\";s:%' and b.data like '%inputFileSyncLocalPath\";s:%'),
#  (select count(*) from kaltura.batch_job_sep b, kaltura.flavor_asset fa
#     where b.entry_id=e.id and b.job_type=10
#       and b.data like '%flavorAssetId\";s:%' and b.data like '%inputFileSyncLocalPath\";s:%'
#       and fa.id=substring_index(substring_index(substring_index(b.data,'flavorAssetId\";s:',-1),'\"',2),'\"',-1)
#       and fa.type=1),
#  (select count(*) from kaltura.batch_job_sep b
#     where b.entry_id=e.id and b.job_type=0 and b.status=5 and b.object_type=4),
#  (select count(*) from kaltura.batch_job_sep b, kaltura.flavor_asset fa
#     where b.entry_id=e.id and b.job_type=0 and b.status=5 and b.object_type=4
#       and fa.id=b.object_id and fa.status=2 and fa.type=1),
#  (select count(*) from kaltura.batch_job_sep b, kaltura.flavor_asset fa, kaltura.file_sync fs
#     where b.entry_id=e.id and b.job_type=0 and b.status=5 and b.object_type=4
#       and fa.id=b.object_id and fa.status=2 and fa.type=1
#       and fa.id=fs.object_id and fa.partner_id=fs.partner_id and fa.version=fs.version
#       and fs.status=2 and fs.dc=2 and !isnull(fs.file_path)
#       and fs.object_type=4 and fs.object_sub_type=1),
#  (select count(*) from kaltura.batch_job_sep b, kaltura.flavor_asset fa, kaltura.file_sync fs, kaltura.flavor_params_output fo
#     where b.entry_id=e.id and b.job_type=0 and b.status=5 and b.object_type=4
#       and fa.id=b.object_id and fa.status=2 and fa.type=1
#       and fa.id=fs.object_id and fa.partner_id=fs.partner_id and fa.version=fs.version
#       and fs.status=2 and fs.dc=2 and !isnull(fs.file_path)
#       and fs.object_type=4 and fs.object_sub_type=1
#       and fo.flavor_asset_id=fa.id)
#  from kaltura.entry e
#  where e.id in ($DROPPED)
#"
#######################################################
# sync-shape probe -- all 1000 driver entries, one row each.
# Cross-reference against v1's 867 survivors to isolate the 133 dropped.
# q_n_path=0 with q_n_fs>0 => every sync is pathless (the 1_e9s6lyoj shape).
#TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
#select 'q_entry', 'q_srctype', 'q_n_ast', 'q_n_fs', 'q_n_path', 'q_n_link';
#select e.id, e.source, count(distinct fa.id), count(fs.id),
#  sum(!isnull(fs.file_path)), sum(fs.file_type=2)
#  from (
#  select e.id
#  from kaltura.entry e
#  where (e.updated_at>$START and e.updated_at<$FINISH)
#    and e.type=1 and e.media_type in (1,5) and e.status=2
#    and e.partner_id not in ($EXCL_PARTNERS)
#  limit 1000
#) e_inner
#  join kaltura.entry e on e.id=e_inner.id
#  left join kaltura.flavor_asset fa
#    on fa.entry_id=e.id and fa.type=1 and fa.status=2
#  left join kaltura.file_sync fs
#    on fs.object_id=fa.id and fs.object_type=4 and fs.object_sub_type=1
#   and fs.dc=2 and fs.status=2
#  group by e.id, e.source
#"
#exit
########################################################
TZ=America/New_York date;time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -NB -e "
select 'entry', 'source', 'partner', 'updated', 'src_path', 'asset', 'ast_path', 'cmd_lines', 'dur',
  '|||', 'src_frmt', 'src_vid', 'flavor', 'ast_frmt', 'ast_vid', 'ast_audio', 'ast_wid', 'ast_hgt','created',
  'engine', 'b_src_path', 'srctype', 'root_raw', 'repl_raw';
select e.id, faSrc.id, faSrc.partner_id, faSrc.updated_at,
  substring_index(substring_index(substring_index(bjp.data,'inputFileSyncLocalPath\";s:',-1),'\"',2),'\"',-1),
  faAst.id, concat(fs.file_root,fs.file_path), fo.command_lines, round(faAst.size*8*1.024/faAst.bitrate),
  '|||',
  faSrc.container_format, faSrc.video_codec_id, faAst.flavor_params_id, fo.format, fo.video_codec, fo.audio_codec, fo.width, fo.height, faSrc.created_at,
  bjc.job_sub_type,
  substring_index(substring_index(substring_index(bjc.data,'actualFileSyncLocalPath\";s:',-1),'\"',2),'\"',-1),
  e.source,
  substring(e.custom_data,locate('rootEntryId\";',e.custom_data),40),
  substring(e.custom_data,locate('replacementStatus\";',e.custom_data),30)
  from (
  select e.id
  from kaltura.entry e
  where (e.updated_at>$START and e.updated_at<$FINISH)
    and e.type=1 and e.media_type in (1,5) and e.status=2
    and e.partner_id not in ($EXCL_PARTNERS)
    #and rand()<\$RATIO
  limit 1000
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
  and faAst.id=bjc.object_id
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
