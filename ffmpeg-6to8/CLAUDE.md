# ffmpeg-6to8

FFmpeg **6.0 → 8.1.1** upgrade for the media-encoding pipeline (Kaltura-based, AWS Graviton).

This folder is the project's **continuity layer** — curated docs + the root-cause record + status,
so the work can be resumed cold. The **test harness itself lives on the remote server**; its
sources are also fetchable over plain HTTP (see *Instruments*). Local copies are read-only.

Separate from the **BUILD track** (`build-ffmpeg.sh` + `dependencies8.json`, remote-only) — do not
conflate. The Jun-28 `magicyuv.c` work belongs to `_zbale_/ffmpeg6-cve-fix`, not here.

## Status — 2026-09-02

FFmpeg 8.1.1 built for **both arches** (x86_64 + aarch64 / Graviton 3+4). setX analysis complete.

**Verdict (2026-07-31, reproduced twice — unchanged): no FF8 quality regression → ship FF8.**

- setX: 50 planned / 46 executed. prod-vs-ff8 **28 PASS / 18 FAIL / 4 INCOMPLETE**. 15 of the 18
  fails mirror prod-vs-ff6, i.e. pre-existing.
- Sole ff8-only divergence: s13/s14/s15 (`1_hv3fszcl` ≥540p) — ff8 VMAF ~**+6.3–6.7 higher** than
  prod/ff6, tripping the ≥6 diff gate. An improvement, not a regression (the gate is undirected —
  see *Traps*).
- Methodology frozen 2026-07-30 in `docs/ff8tests-analysis-plan.md`.

**Aug–Sep work = hardening the record, not reopening the verdict.** Of the 19 failing rows
(15 gate FAIL + 4 INCOMPLETE), **16 carry a cause**; s48/s49/s50 (`1_m35j8fvw`) carry none — they
were closed as *not an ff8 question*, a scope decision. Causes, two-axis scheme (CS = symptom,
CC = cause) defined in `docs/ff8tests_inquiry_method.md` §0:

| CC | abbr | cause | rows |
|---|---|---|---|
| CC1 | `DRSRC` | prod encoded the original ingest file (flagged deleted, still on storage); setX encoded the promoted source asset | s7, s9, s24, s26, s29, s31, s35, s37, s39 |
| CC2 | `REPL` | entry was replaced; assets are links to a temp entry's files | s32, s33, s34, s40 |
| CC3 | `DLTAS` | prod's asset row unretrievable → harness falls back to hardcoded flavor 487061, then PHP fatal | s10 |
| CC4 | `PRMOL` | conversion-profile `overloadParams` never merged; command uses bare flavorParams | s40, s41, s42 |

Retired ids `V1`–`V7` are cited in older text — see the `V→CC` map in the inquiry method §0.

## How to resume

1. **Read `_handoff_2026-09-01.md` first** — it is the resume entry point ("Next action",
   "What I need from you", File-state).
2. Then `docs/ff8tests_inquiry_method.md` for method, `docs/ff8tests-analysis-plan.md` for the
   frozen scoring model.
3. Re-fetch working evidence if `/tmp` was wiped (see *Instruments*).
4. Update this Status + the handoff before stopping.

## The record — root-level files

- `_handoff_2026-09-01.md` — resume entry point. Per-row closure table, access map, gotchas.
- `_findings_2026-08-30.md` — Findings 1–4 + the s48–50 section. CC-relabelled 2026-09-02.
- `_rootcause_ff6_baseline_2026-08-28.md` — the §A–§E baseline, **corrected in place** 2026-09-02
  (several original hypotheses retracted; read the header map first).
- `_rereview_findings_2026-07-28.md` — G1–G3 re-review of the plan.
- `_notes_*.md` — **the user's. Skip entirely.** Do not read, edit, or take an agenda from them.

## Curated docs — `docs/`

- `ff8tests-analysis-plan.md` — frozen methodology + acceptance/scoring model (§4), per-set E2E
  runbook (§6)
- `ff8tests_inquiry_method.md` — the per-sample failure-walk method; destined to become a skill
- `ffmpeg_upgrade_research_plan.md`, `ffmpeg-4to6-migration-guide.md`
- `ffmpeg_6.0_to_8.1_risk_matrix.md` (the 6→8 matrix), `ffmpeg_4.4_to_6.0_risk_matrix.md`
- `kaltura-ffmpeg-inventory.md`
- `ffmpeg_stats_output.md` — **frozen snapshot** (live original regenerates in Downloads)

LLM-generated; newer versions tend to land in Downloads → **promote the keeper here**, replacing.

## Instruments — what actually works from here

| need | route |
|---|---|
| setX convert/compare logs | plain HTTP: `http://ny-www.kaltura.com/content/shared/tmp/qualityTest/TestBench.11/ff8tests/convert/setX/convert_ff6_<entry>_<asset>.conv.log` |
| harness + PHP sources | same server root, `TestBench.11/` |
| entry + asset rows | **widget KS, no credentials**: `session.startWidgetSession?widgetId=_<partnerId>&format=1` → `baseEntry.get`, `flavorAsset.getByEntryId` |
| `flavorParams.get`, `conversionProfileAssetParams.list`, `flavorAsset.get` | **admin KS** — user must supply |
| prod's `.conv.log` / prod's source | **presigned S3 URL, user-supplied**, per object. `nvp1-kalt-ovp-content`, path `entry/flavors/<pp>/<qq>/<entry>_<asset>_<ver>.<ext>.conv.log`. `X-Amz-Expires=432000` = 5 days |
| re-run an INCOMPLETE row | no shell on `nvp1-arm4-gmmnq` — user runs `test_ffmpeg8.php -line …` |

- **No API action serves a convert log** (verified in server source 23.6.0). It is a file sync
  (`FileSyncObjectType::ASSET` subType 2); no `fileSync` service exists in `api_v3/services/`.
  An admin KS buys nothing here.
- **Path partition rule** (verified on 5 ids): `getPathFromId(entryId)` = **last 4 chars of the
  entry id, split 2/2** (`1_cz6jl1xv` → `l1/xv`). Highest-yield single check in the whole process.
- `/tmp/kaltura-fetch/` (logs, `test_ffmpeg8.php`) and `/tmp/kaltura-server/` (server source
  23.6.0) are **wiped on WSL reboot** — re-fetch.
- Remote harness files, still the server-side source of truth: `ffm8_report.py` (parser),
  `run_test_ffmpeg8.sh`, `test_ffmpeg8.php`, `test_kdl_compare.php`, `build-ffmpeg.sh`,
  `dependencies8.json` (FF8 wrappers → `/web/content/shared/bin/ffmpeg-8.1.1-{arm,x86}-bin/`).
  MobaXterm's local cache (`Downloads/MobaXterm/RemoteFiles/<session_id>/`) rotates — treat as
  neither complete nor stable.

## Traps — these invert conclusions

- `results.csv` / `report_ff6.csv` diff pairs read **f1−f2 = prod − ours**. Backwards flips
  every conclusion.
- The VMAF gate is an **undirected parity test** on the score gap: our output being *better*
  trips it identically to worse.
- `ffm8_report.py`'s `Severity Details` **prose inverts VMAF direction** on 8 of 15 rows. The
  token (`BAD` / `SF-GD` / `2nd+`) is correct; `2nd+` = second operand better. Extract the sign
  yourself.
- `TestBench.11` returns **HTTP 200 with a 0-byte body for missing paths** — 200 ≠ exists.
- The plain `.log` beside a `.conv.log` is 0 B. Always take `.conv.log`.
- Prod may run **chunked** (`KChunkedEncode`) while setX runs single-process ffmpeg — an
  independent confound on any byte-level comparison.
- A **CS label is not a cause**; one CS can map to several CCs.
- An **INCOMPLETE row can be a hard crash, not a hang** (s10 = PHP fatal at `KDLWrap.php:50`,
  0.12 s, no ffmpeg). Check the log tail before assuming a fetch stall. No log at all ⇒ the run
  may never have happened (s48–50).
- Establish the mechanism once per **entry**, not per row.
- `unzip` is absent in this WSL — use `python3 -c "import zipfile…"`.
- Never cite a sample as bare `sN` — always attach entry + asset id.

## Working rules

- **Persist before stopping.** Everything in `/tmp` dies on reboot; two runs of evidence have
  already been lost that way. Copy anything worth citing into this folder.
- **All record files are currently untracked and uncommitted.**
- **Push scope is `prom-resp-handoff` only** — never `work/`, `tools/`, `home/`. The user pushes.

## Other files in Downloads (do NOT move or overwrite — foundation data)

`/mnt/c/Users/anatol.schwartz/Downloads`

- Roll-ups: `results.csv` (`n,entry,asset,WxH,dur,prod_v_ff6,prod_v_ff8,ff6_v_ff8,ff8_regression,category,detail`),
  `report_ff6.csv` (Result, Severity+details, VMAF, SourceCompare 1st/2nd, 13 `diff<field:…>` cols).
  `results.csv`'s CS8/category-X detail strings are **stale** — not ours to edit.
- Scripts (ours): `extract_ffmpeg_stats.py`, `KDLOperatorFfmpeg0_10.php`, `test_ffmpeg7.dev.php`
  — relationship to the remote harness **to confirm**.
- Data (read-only): `report_ff6.csv.orig`, `ffmpeg_stats_output.md` (live),
  `BuildNotes.ffmpeg-7.0 - setA_ff6_ff7.csv`
- Reference binaries: `ffmpeg-6.0-…amd64.tar.gz`, `ffmpeg-4.4-…amd64.tar.gz`,
  `ffmpeg-7.1-essentials_build.7z`
- MagicYUV test asset: `magicyuv_yuv422p.avi` (belongs to `ffmpeg6-cve-fix`)
- Lipsync media (parked, separate thread): `1_v9fjnlso_lipsync_596-608.mp4`,
  `1_v9fjnlso_1_qn2iwn07_src.mp4`, `1_v9fjnlso_1_9l1ayldb_540p.mp4`

## Open threads

- [ ] **s39 partner id** (entry `1_bl8a8pjb`) — blocks upgrading that row's setX input from
      inferred (Med) to probed. Prod's log carries no `partnerId`, so no widget KS can be minted.
- [ ] **setX-side `.conv.log` path on `TestBench.11`** — unknown; candidate paths all 200/0-byte.
- [ ] **s48/s49/s50 (`1_m35j8fvw`)** — 8 roll-up rows vs 5 convert logs. Why did three sessions
      produce a row but no log? The "malformed source / hung at scan-type" label is **retracted**.
- [ ] **`ffm8_report.py`** — the 4 fixes (`C1/C3/H1/H3`, applied 2026-06-21) have **never been run
      against a real log**. Also unresolved: were they saved back to the server? And the
      VMAF-direction prose bug above.
- [ ] Re-run the 4 INCOMPLETEs (s10 = CC3 crash, s48–50 = no log).
- [ ] Regenerate the empty `compare_ff6_ff8.res`.
- [ ] Decide whether the `1_hv3fszcl` ≥540p gain warrants a baseline/threshold change.
- [ ] Restate plan §4.4 per G1–G3 of `_rereview_findings_2026-07-28.md`.
- [ ] `analyze_set.py` (plan §3) still unwritten — setX was analysed ad hoc.
- [ ] Confirm the loose `Downloads` scripts/csv vs the remote harness — same layer or not.
- [ ] Confirm the purpose of the 2026-06-28 `build-ffmpeg.sh` edit (BUILD track).
- [ ] (Later) the lipsync media.

## Notes / chat log

<!-- Drop exported chats, decisions, and running notes below. -->
