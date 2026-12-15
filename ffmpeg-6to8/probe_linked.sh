# /bin/bash
#######################################################
# PROBE -- how many of each rca label's entries are out-of-window
#
# Input: the four non-out-of-window rca sets from the 10K recovery run
# (rec_smp10K.rca), entry ids only:
#   no_src        262 entries / 266 rows
#   no_fo           3 entries /  23 rows
#   no_out_asset   17 entries /  17 rows
#   no_srcfs        4 entries /   4 rows
#
# `no_<stage>` was emitted because the stage's `exists` subquery -- the stage
# conditions MINUS the dates -- found nothing. This probe re-runs each stage
# UNFILTERED BY DATE and reports the date spread of the rows that exist, so
# each entry can be placed in one of:
#   no rows at all, at any date        -> genuinely missing
#   rows exist, all outside the window -> out-of-window under a wider filter
#   rows exist inside the window       -> the label needs re-examination
#
# One query per label, each self-contained.
#
#   bash probe_linked.sh 2> probe_linked.err | tee probe_linked.res
#
# stdout = the result rows; stderr = the queries + timing
#######################################################
NO_SRC="'0_0pswx5p1','0_3463vu2w','0_6uixjd6q','0_izg8aph1','0_l9j1wqgx','1_07nu0zk0','1_0tlvsqly','1_15rs5unh','1_1h9bvbcs','1_1k0q9ocy','1_1kjc9f7n','1_1onx5rzb','1_1tm0p1ld','1_21b3bbek','1_24unpedj','1_2hvyvw83','1_2i7ok76d','1_2ixv8crc','1_2ly4dgay','1_2vb7pilh','1_2zi7v4b7','1_3dz5ak14','1_3fuhhw8k','1_3kpniy3i','1_3o6i4u9p','1_3rtpyros','1_3yn5u6b8','1_3ysicxqc','1_41hcutbf','1_49mi3ggg','1_4fq2lxs9','1_4fs6qpjt','1_52fotw76','1_542tvqch','1_563cepqi','1_593rwf09','1_5aavelpt','1_5beoigc2','1_5m0s23gf','1_5pocklqv','1_5tuup3pj','1_61h8xlxl','1_62hxq7eb','1_683846vl','1_6dc3r3l2','1_6m5nkse7','1_6ojav3n4','1_6qa60ez4','1_6su8mmoh','1_721061s9','1_7q4ad62j','1_7rxuzq45','1_7s2lsep5','1_7tuiby4z','1_81yx2nfr','1_82c329eq','1_8k7wfkyl','1_8mrghg0q','1_8pno5tcl','1_8pywf8ro','1_9340ifv9','1_948x3d7w','1_95bevzje','1_98205p0z','1_9d8ccyyg','1_9eyiszwb','1_9fcbqudu','1_9fy43j89','1_9gkfug9h','1_9jttfveu','1_9jy89j58','1_9mep4674','1_9q4jg0c8','1_a2h0mq50','1_a7rq6jar','1_acla0pk1','1_an5wa2oo','1_arh5dwki','1_awbewzer','1_axd1z4mg','1_ayy1u8rw','1_b60fu03p','1_bc9v6ng0','1_bh41epll','1_bw88i5gl','1_c22m83l8','1_c4on1ho8','1_c4ro63xp','1_cge4a9kw','1_cjuu66tn','1_ck473o2h','1_ckyjs7w5','1_clwh7h2y','1_conxynjb','1_cumw79pn','1_cw79hzbk','1_cwoqlzs9','1_cx73avff','1_d2k0uzw2','1_d5scld9r','1_d7lchdaj','1_div7e287','1_dj5hwc77','1_dk57rpmu','1_dl7peay7','1_dmm0iyz6','1_dr77ar20','1_dvws936r','1_dzvunrca','1_e6ktq4px','1_e77y461e','1_e9m8hb27','1_ebhy7576','1_ek81doda','1_elmh58ex','1_epymw4t3','1_eqklwugi','1_er2w0m6s','1_esafb1lp','1_ezl2tnuv','1_f0i28tzo','1_f3tksdcv','1_f5rjcab9','1_f8aop1o9','1_fc2r1vcr','1_fn4mfss9','1_gblnqrxu','1_gdwdlllp','1_gf3nsg2q','1_ghkhl1c2','1_gk77ww95','1_gkq7gh6y','1_gnpbp7cm','1_gzuyirhd','1_h11aoomh','1_h8sgvwxq','1_hfylb717','1_hgesedv0','1_hx2rv0t3','1_hz0a6w42','1_i2wy8qzr','1_i9a1t2ij','1_ibj8hvbe','1_ihpy8vhr','1_ivh9bca2','1_iwsez9n2','1_j2l2sufm','1_jgbq2obm','1_jgh1upn3','1_jgwsarep','1_jpzmd7d2','1_jqsd4hok','1_jscq03hj','1_jy7775iq','1_k090ky4k','1_k7ui6ecl','1_k9wywdeo','1_kgbl399q','1_kjhm248e','1_kmox3p10','1_kqpezfh5','1_kwqdrtu8','1_l0ezj94f','1_l7wkryts','1_lb7jbnz2','1_ldlkfozi','1_lm8hglq6','1_lnxndfh2','1_lt1pa97u','1_m14m9i0r','1_m489ztdl','1_m9xihk13','1_mftmn17p','1_myqq59w2','1_n2p8p81k','1_n83jpqay','1_noevfr5o','1_nx436gqs','1_o87odi66','1_ob7ykyzs','1_of5w5vwy','1_og8zsw1d','1_ohavoy5q','1_oigyb4wh','1_p2w7jhug','1_p9gkdys7','1_peoqnjlc','1_po6ex7p0','1_pplrwaw4','1_pqryiw78','1_q0s0nbm3','1_q50fuj8l','1_qb2ybgsx','1_qff6vv9m','1_qihazeqg','1_qkftyjhv','1_qmojnrjk','1_qply4gga','1_qu6muaj9','1_qv4384zl','1_qv5kiix6','1_r2wpfdi8','1_rb15objo','1_rb40a7lq','1_rkvan3ub','1_rnv3q8m7','1_rt5u1asn','1_ruf0bh2l','1_rxg4i8p8','1_s35h16d6','1_sj8687gc','1_skp4zz8j','1_spjr27dx','1_syshus3x','1_t3xie4zq','1_tgo7xwxp','1_ts9gqvr4','1_tsyej0qx','1_u3xm21we','1_u4lwfk3i','1_u95lqzv7','1_ua36ppgw','1_udtwde8u','1_ufcbbyzd','1_uir3oe4e','1_v6poq3vg','1_v93akghl','1_vbnay2v7','1_vby2a2i8','1_vivztvno','1_vlsirzp5','1_vurmenre','1_vzx8va2z','1_w1sygous','1_w2z07gsm','1_w65mk68e','1_w69odw90','1_w7fufp5q','1_wa0wkrf0','1_wo4a7b4v','1_x7z09vnh','1_xd9ilr81','1_xi1haejt','1_xojmhs9y','1_xotxvsdu','1_y415j8jk','1_y5bl5h0g','1_y6tmpsk2','1_yab8mqfw','1_yd3ejz57','1_ygs3cahn','1_ynrzc2bi','1_yo1ztlgd','1_yqgo4xfg','1_z09nbx57','1_zb0fj45e','1_zf2dfjsx','1_zhskzetg','1_zlr9k7th','1_zn03fjew','1_zy82gro7','1_zyr64ik6'"
NO_FO="'1_9xrt7hqw','1_lqd2fdf0','1_zlvr4ok1'"
NO_OUT="'1_07xtmqh2','1_0g4ef1pu','1_3smde643','1_86r5et6n','1_8rew6rg9','1_94wc8w1j','1_djyywha6','1_hcnykxvq','1_hx566fpu','1_lkoaplw5','1_mg4p0jt7','1_n1fru2dm','1_oliegepq','1_pxcg49bz','1_szf9wm3t','1_vai813r4','1_yojtt3vx'"
NO_SRCFS="'1_7ai44c0i','1_anklp4az','1_t3tuvndc','1_usbwhl2g'"
START="'2026-09-06'";FINISH="'2026-09-11'"
########################################################
# Q1 -- no_src (262 entries). The src stage is
#   status=2 type=1 is_original=1 + updated_at in window + created_at>START.
#   The rca `exists` dropped ALL THREE date terms, so no_src means no row
#   satisfies status=2/type=1/is_original=1 at any date. Relax further, one
#   condition at a time, and report the dates of what is there.
#     n_any   -- flavor_asset rows on the entry, no condition at all
#     n_orig  -- is_original=1, any status, any type
#     n_o_t1  -- is_original=1 type=1, any status
#     n_o_st2 -- is_original=1 status=2, any type
#
#   Q1 is PER SOURCE ASSET, not per entry: the asset id is what identifies the
#   sample, and `updated_at` alone was not enough to place a row in or out of the
#   window. 1_1k0q9ocy / 1_y148jdr9 is the case that forced this: status=3,
#   created_at 2026-02-18 (OUT), updated_at 2026-09-06 13:20:40 (IN), and
#   deleted_at equal to that updated_at -- the asset is old content DELETED
#   inside the window, so `updated_at in window` reads it as in-window while
#   `created_at>START` reads it as out. Both terms are in the src stage.
#     ast, ast_st, ast_t, cre, upd, del -- the row itself
#     upd_in / cre_in -- each date term of the src stage, separately
#     del_eq_upd      -- deleted_at = updated_at, i.e. the last write WAS the delete
Q1="
select 'Q1_no_src' tag, e.id entry, e.source srctype, e.status e_st, e.updated_at e_upd,
  fa.id ast, fa.status ast_st, fa.type ast_t, fa.is_original ast_orig,
  fa.created_at cre, fa.updated_at upd, fa.deleted_at del,
  (fa.updated_at>$START and fa.updated_at<$FINISH) upd_in,
  (fa.created_at>$START) cre_in,
  (fa.deleted_at is not null and fa.deleted_at=fa.updated_at) del_eq_upd,
  (fa.deleted_at>$START and fa.deleted_at<$FINISH) del_in
from kaltura.entry e
left join kaltura.flavor_asset fa on fa.entry_id=e.id and fa.is_original=1
where e.id in ($NO_SRC)
order by e.id, fa.id;
"
# Q1B -- the same 262 entries rolled up per entry, so the counts stay available.
Q1B="
select 'Q1B_no_src' tag, e.id entry, e.source srctype,
  count(fa.id) n_any,
  sum(fa.is_original=1) n_orig,
  sum(fa.is_original=1 and fa.type=1) n_o_t1,
  sum(fa.is_original=1 and fa.status=2) n_o_st2,
  sum(fa.is_original=1 and fa.status=3) n_o_st3,
  max(case when fa.is_original=1 then fa.updated_at end) upd_max,
  max(case when fa.is_original=1 then fa.created_at end) cre_max,
  max(case when fa.is_original=1 then fa.deleted_at end) del_max,
  sum(fa.is_original=1 and fa.updated_at>$START and fa.updated_at<$FINISH) n_upd_in,
  sum(fa.is_original=1 and fa.created_at>$START) n_cre_in,
  group_concat(distinct case when fa.is_original=1
                        then concat(fa.status,':',fa.type) end order by fa.id) st_shape
from kaltura.entry e
left join kaltura.flavor_asset fa on fa.entry_id=e.id
where e.id in ($NO_SRC)
group by e.id
order by e.id;
"
# Q2 -- no_srcfs (4 entries). The stage is the src asset's own file_sync:
#   original=1 status=2 object_type=4 object_sub_type=1 + updated_at in window.
#   Report the src asset that DID match, then its syncs with no date filter.
Q2="
select 'Q2_no_srcfs' tag, e.id entry, e.source srctype, src.id src_asset,
  count(fs.id) n_fs,
  sum(fs.original=1) n_orig1,
  sum(fs.status=2) n_st2,
  sum(fs.object_type=4 and fs.object_sub_type=1) n_ot4,
  sum(fs.original=1 and fs.status=2 and fs.object_type=4 and fs.object_sub_type=1) n_stage,
  max(fs.updated_at) upd_max, min(fs.updated_at) upd_min,
  sum(fs.original=1 and fs.status=2 and fs.object_type=4 and fs.object_sub_type=1
      and fs.updated_at>$START and fs.updated_at<$FINISH) in_win,
  group_concat(distinct concat(fs.original,':',fs.status,':',fs.object_type,':',fs.object_sub_type,':',fs.file_type,':',fs.dc) order by fs.id) shape
from kaltura.entry e
join kaltura.flavor_asset src on src.entry_id=e.id
  and src.status=2 and src.type=1 and src.is_original=1
left join kaltura.file_sync fs on fs.object_id=src.id and fs.partner_id=src.partner_id
where e.id in ($NO_SRCFS)
group by e.id, src.id
order by e.id, src.id;
"
# Q3 -- no_out_asset (17 entries). The stage is
#   status=2 type=1 is_original=0 + updated_at in window.
#   Relax by condition and report the dates of the output rows that exist.
Q3="
select 'Q3_no_out' tag, e.id entry, e.source srctype,
  count(fa.id) n_any,
  sum(fa.is_original=0) n_out,
  sum(fa.is_original=0 and fa.type=1) n_o_t1,
  sum(fa.is_original=0 and fa.status=2) n_o_st2,
  sum(fa.is_original=0 and fa.status=2 and fa.type=1) n_stage,
  max(case when fa.is_original=0 then fa.updated_at end) upd_max,
  min(case when fa.is_original=0 then fa.updated_at end) upd_min,
  sum(fa.is_original=0 and fa.updated_at>$START and fa.updated_at<$FINISH) in_win,
  group_concat(distinct case when fa.is_original=0
                        then concat(fa.status,':',fa.type) end order by fa.id) st_shape
from kaltura.entry e
left join kaltura.flavor_asset fa on fa.entry_id=e.id
where e.id in ($NO_OUT)
group by e.id
order by e.id;
"
# Q4 -- no_fo (3 entries, 23 rows). no_fo has NO out_of_window twin in the rca
#   contract: flavor_params_output is joined on flavor_asset_id ONLY, with no
#   date condition, so a date can never exclude it. Reported per OUTPUT ASSET
#   (the label is per asset, not per entry -- 1_zlvr4ok1 carries both a usable
#   row and a no_fo row). n_fo=0 = no fo row exists for that asset at all.
Q4="
select 'Q4_no_fo' tag, e.id entry, e.source srctype, fa.id asset, fa.status ast_st,
  fa.type ast_type, fa.flavor_params_id fpid, fa.updated_at ast_upd,
  (fa.updated_at>$START and fa.updated_at<$FINISH) ast_in_win,
  count(fo.id) n_fo,
  sum(!isnull(fo.command_lines)) n_fo_cmd
from kaltura.entry e
join kaltura.flavor_asset fa on fa.entry_id=e.id
  and fa.status=2 and fa.type=1 and fa.is_original=0
left join kaltura.flavor_params_output fo on fo.flavor_asset_id=fa.id
where e.id in ($NO_FO)
group by e.id, fa.id
order by e.id, fa.id;
"
{
  echo "== probe_linked.sh -- rca labels vs the date window"
  TZ=America/New_York date
  echo "DB_SRV=${DB_SRV}  DB_USR=${DB_USR}"
  echo "START=$START FINISH=$FINISH"
  echo "== Q1 no_src";       echo "$Q1"
  echo "== Q1B no_src rollup"; echo "$Q1B"
  echo "== Q2 no_srcfs";     echo "$Q2"
  echo "== Q3 no_out_asset"; echo "$Q3"
  echo "== Q4 no_fo";        echo "$Q4"
  echo "== run"
} >&2
time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -B -e "$Q1"
time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -B -e "$Q1B"
time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -B -e "$Q2"
time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -B -e "$Q3"
time mysql -h"${DB_SRV}" --user="${DB_USR}" --password="${DB_PSW}" -B -e "$Q4"
