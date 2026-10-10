# Inquiry test plan — no-bj entries on the recovery route

Date: 2026-09-15. Subject entry: `1_100pmdlv` / asset `1_z424sdpg` (recovery row, `route=asset`).

## Goal

Recovery cannot lean on `batch_job_sep` — those rows are gone (retention), **or they never existed
for that entry**. Known no-bj shapes:

- **Placeholder entry** — the user creates an entry shell with no content; the entry later comes
  alive when a source asset is added, and that invokes full content generation.
- **Replacement** — content is generated in a temp entry and the assets are linked from temp to
  target; the target carries no bj's of its own.
- Possibly other shapes.

`1_100pmdlv` is a recovery-processed entry exhibiting that behaviour. Establish which shape it is
and where its conversion evidence actually lives, then make `samples_recover.sh` handle it — and
determine why 117 of the 133 drops yield nothing on recovery either.

## Steps

1. Read `rec_0.csv` row for `1_100pmdlv` / asset `1_z424sdpg` — all 26 columns. Note c5/c7 both
   carry `1_yj846n1j` in the path, c8 NULL, c22=35, c23 root slice.
2. Read `samples_recover.sh` — the `fo` join and the `is_original` filters that produced that row.
3. `baseEntry.get 1_100pmdlv` — `sourceType`, `rootEntryId`, `conversionProfileId`,
   `flavorParamsIds`, `replacementStatus`.
4. `baseEntry.get 1_yj846n1j` — the same fields on the root, to classify the pair.
5. `flavorAsset.getByEntryId 1_100pmdlv` (admin KS) — every asset: id, `flavorParamsId`,
   `isOriginal`, status, size, bitrate.
6. `flavorAsset.getByEntryId 1_yj846n1j` — the same, to pair clip assets against root assets.
7. `flavorParams.get 487041` — the flavor the recovery row emitted at c13.
8. `conversionProfileAssetParams.list` for 4752741 (clip) vs 18180632 (root) — whether the clip's
   profile defines any conversion at all.
9. PROBE 0 — does `entry` carry a `root_entry_id` / `parent_entry_id` column, or is `rootEntryId`
   custom_data only. Decides how every later probe reaches the root.
10. PROBE A — `batch_job_sep` counts on `1_100pmdlv` vs `1_yj846n1j`: any type, `job_type=10`,
    `job_type=0`, `job_type=0 status=5 object_type=4`. Tests "the clip has none, the root has them".
11. PROBE B — asset / `file_sync` shape on both: `n_fa`, `n_fa_rdy`, `n_fs`, `n_fs_lnk`
    (`file_type=2`), `n_fs_pth`, `n_fo`, `n_fo_cmd`.
12. PROBE C — per asset on both entries: `flavor_params_id`, `is_original`,
    `isnull(fo.command_lines)`, `length(fo.command_lines)`. Isolates whether the NULL c8 is
    clip-only.
13. PROBE D — the LINK chain on the clip's syncs: `fs.file_type`/`file_path`, hop 1 (`l1`), hop 2
    (`l2`). Tests whether V2's single `linked_id` hop suffices here.
14. PROBE E — the 5 entries dropped by both routes (`0_6gz2ck5u`, `0_7muuljph`, `0_fpgtguej`,
    `0_p7yi2myn`, `0_vdtwck57`): `srctype`, `status`, root slice, `n_bj`, `n_bj0_ok`, `n_fa`,
    `n_fa_rdy`, `n_fa_orig`, `n_fs`, `n_fs_pth`, `n_fo`. First zero left-to-right names the killing
    stage.
15. `flavorAsset.getUrl` on `1_z424sdpg` + ffprobe in place — confirm the file the recovery row
    named is real and matches c14–c18.
