# Handoff 2026-12-15 — restart prep (merge, records, DB/pod/S3 access)

Resume from `PROJECT_SUMMARY.md` §7. This file covers only this session.

## What shipped this session

- `fix/samples-query-script` merged into `main` (`a443f3b`, 15 files, all `ffmpeg-6to8/`; `CLAUDE.md`
  conflict resolved to main's) + `f1b6427` (09-08 handoff walkthrough summary restored); branch
  fast-forwarded to `main`; both pushed — level at `f1b6427` (fetched, verified).
- `2e52da2` on the branch (pushed, verified): `PROJECT_SUMMARY.md` added; `CLAUDE.md` Status 2026-12-15
  (pointer to the summary); V2 R4 reworded (ids file = reproducibility root/scope); Appendix A resynced.
- `results.csv`, `report_ff6.csv`, `findings.md` extracted from
  `Downloads/Lenovo-downloads-selected-2026-11-24.zip` back into `Downloads/`. The pre2 files stay in the
  zip (user: extract when needed); server source already at `_zbale_/kaltura-server/` (West-23.6.0).
- `tools/kaltura-access/kaltura.env`: `KALTURA_POD` → `nvp1-backend-anatol-grav4-57dd6dd9d7-27lkp`
  (git-ignored).
- Memory `remind-rand-before-1m-run`: settle the driver's live `rand()` clause before the 1M run, not
  during calibration (user decision).

## Still in flight — uncommitted (user commits/pushes 2026-12-16)

- Branch: `samples_{driver,chunk,recover}.sh` two-route DB switch — SDM (`-h127.0.0.1
  -P$KALTURA_DB_PORT`) when `KALTURA_DB_PORT` is set, else `--defaults-extra-file=$SCRIPTS_FOLDER/
  kaltura_read_<region>.cnf -h$DB_SRV` (as `query_jobs.dev.sh`; defaults `DB_SRV`/`KALTURA_REGION`/
  `SCRIPTS_FOLDER` from `my.dev.sh`). Short runs (window 2026-12-10…12, limit 20) pass on WSL (SDM)
  and on the pod (cnf route). Appendices A–C resynced byte-for-byte; `PROJECT_SUMMARY.md` updated
  (§3.5, §5); this file.
- `tools` repo: `kaltura-access/README.md` §3 — S3 from the pod.
- Next: step 6 = implement V2 Appendix E (+ the WxH decision, user handles with App. E); step 3 rest
  (coedit bindings, `TestBench.11` served) deferred by the user. Step 4 closed: user passes a window
  inside `batch_job_sep` retention when generating the new test set.

## Watch-outs

- DB via SDM is read-only: `data_team@%`, `GRANT SELECT ON kaltura.*` only. `@@read_only=0` is the
  server flag, not our privilege.
- An unindexed aggregate over `batch_job_sep` (`min(created_at)`) timed out at 30 s — use index-friendly
  queries when re-measuring retention.
- Pod `ff8tests/` copies of the samples scripts are the Sep-17 versions (no route switch); updating them
  needs `coedit export` (ask first). Test leftovers: pod `/tmp/ff6to8_samples_test_20261215{,b}/`.
- `KALTURA_POD` changes on redeploy.
- S3 in a `kubectl exec` shell: `export PATH=/root/.local/bin:$PATH; source
  /web/content/shared/bin/scripts/s3tools.sh` first (`aws` is not on PATH; the functions exist only
  after sourcing).
- Retracted this session: "s40 is CC2 vs CC4" (it is both, in both docs); "09-19 handoff contradicts the
  driver on `rand()`" (it records the question, it does not contradict); "s3tools.sh defects" (user: it
  works there).

## Open questions for the user

None.
