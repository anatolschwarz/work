# Handoff 2026-09-13b — V2 §3.1 and §3.2 built and run

Continues `_handoff_2026-09-13_claude.md` (the V2 design). That file stays the design record; this one
carries the first two implemented stages.

## 1. What shipped

**The V2 files now live in the branch worktree**, not in `work/`:
`_zbale_/samples-query/ffmpeg-6to8/` on branch **`fix/samples-query-script`**, HEAD `c2b807a`.
**Nothing was committed this session.** Working tree there:

```
 M ffmpeg-6to8/qqq_ffm8.sh                      (the pre-existing +1/-84 strip, untouched this session)
?? ffmpeg-6to8/docs/sample-extract-design-v2.md  11400 B  (moved here from work/ffmpeg-6to8/docs/)
?? ffmpeg-6to8/samples_chunk.sh                   4116 B  -rwxr-xr-x
?? ffmpeg-6to8/samples_driver.sh                  1688 B  -rwxrwxrwx
```

### §3.1 Driver — `samples_driver.sh`, run against prod

v1's inner select standalone, `select e.id` only. Params: `$1` START, `$2` FINISH, `$3` LIMIT
(defaults `2026-09-06` / `2026-09-11` / `1000`, in qqq's own quoting form
`START="'${1:-2026-09-06}'"`). `rand()` **remarked**; `LIMIT` is the active cap.

**stdout = ids only; all printouts (settings, full query, timing) go to stderr** — so
`bash samples_driver.sh > entries.ids` yields a clean ids file. That split is a settled decision
(the user chose option A).

Run 2026-09-13 14:22:14 EDT, `DB_SRV=nvp1-db-operation1b.nvp1.ovp.kaltura.prod`, `DB_USR=kaltura_read`:
**1000 entry ids**. Output at `/tmp/kaltura-fetch/entry_samples.res` (11631 B, 1021 lines — the user
ran with `2>&1`, so the stderr block is in there too). **`/tmp` dies on reboot.**

### §3.2 Samples chunk generation — `samples_chunk.sh`, run test PASS on shape

`bash samples_chunk.sh <ids_file> <from> <count> [hdr]`. **It slices the ids file itself** with
`sed -n "${FROM},${TO}p"`, quotes and comma-joins — settled decision: **no per-chunk id files.**
The driver derived table became:

```sql
  from ( select e.id from kaltura.entry e where e.id in ($IDS) ) e_inner
  join kaltura.entry e on e.id=e_inner.id,
```

Everything below it (the `batch_job_sep` / `flavor_asset` / `file_sync` / `flavor_params_output` chain
and every `where` condition) is v1 verbatim. Header row emitted only when `$4` = `hdr`.

**Column contract = 26**: v1's 24 unchanged, then `route` (col 25, const `'bj'`) and `rca`
(col 26, empty). **Settled: `rca` is ONE column holding CCx tokens plus whatever the inquiry logic
adds, appended last**, so cols 1–24 remain a comparable prefix.

Run test (3.2.4), output `/tmp/kaltura-fetch/entry_chunk.res` (54904 B, 22 lines = header + 21 rows,
10 distinct entries): **26 columns on every line, `route=bj` ×21, `rca` empty ×21, no mysql error.**
Cols 1–19 byte-identical to `_probe_v1_verscond_2026-09-12.res` for the same 10 entries.

### Doc edits (`docs/sample-extract-design-v2.md`)

- Moved into the branch worktree.
- Every §3 line got two trailing spaces so `N.N.N` items render on their own lines.
- §3.2 renamed "Template" → **"Samples chunk generation"**.
- **3.2.4 added** (run test: one chunk, header on, 26 cols, `route=bj`, cols 1–24 vs the baseline).
- **Appendix A** = `samples_driver.sh` verbatim; **Appendix B** = `samples_chunk.sh` verbatim, both
  prefixed "The file is canonical; this appendix is the record." **Appendix C still TBD.**
- **§1 and §2 remain the user's own text — do not rewrite them.**

### Harness boundary — verified, not inferred

`test_ffmpeg8.php` fetched over HTTP (19868 B) and read. It takes **`-line "<row>"`** and splits on
**`~`** (`parseLine`, L541–547), positionally mapping to
`entryId, srcId, partnerId, updated_at, srcPath, assetId, assetPath, cmdLines, dur, _,_,_, flavor`
— i.e. **cols 1–9 + col 13 of the V2 row**, which matches the chunk output (col 10 is `|||`, col 13 is
`flavor`). Actions: `test`/`full`, `convert`, `compare`, `compareRenditions` (L558–583); one row per
invocation.

**So V2 and the setN harness do not overlap: V2 selects the samples, `test_ffmpeg8.php` executes one
selected row.** V2's joint CSV is the harness's `-line` input.

## 2. Still in flight

- **§3.3 Recovery query — presented, not written.** Blocked on two decisions (see §4).
- **§3.4 chunk loop** — settled to be **python3**, and settled that it **calls the bash scripts, not
  `mysql` directly** (query text stays in one place, hand-runnable, avoids python escaping of `\"`
  and `s:` patterns). Not written.
- §3.5 reporting, §3.6 aggregation, §3.7 validation, §3.8 — not started.
- **Appendix C** (drops processing query template), **§2.7 post-processing**, **§3.5.2 anomaly set** —
  still TBD.
- **Restore `rand()`** (§3.1.2) — still not done; `limit 1000` is not a sample.
- Whether the bash scripts belong in the appendices at all: user said **"keep as it is now, we'll
  discuss it later."**
- Nothing committed in either repo this session; `work/` still has ~25 untracked record files.

## 3. Watch-outs

- **§3.7.1's comparison target is broken.** Chunk cols 1–19 match
  `_probe_v1_verscond_2026-09-12.res`, but **cols 20–24 do not** — the baseline carries an older
  layout (`b_src_path, engine, 1, 1, 0`) while v1/chunk now emit
  (`engine, b_src_path, srctype, root_raw, repl_raw`). The trailing `1|1|0` are consistent with the
  dropped `ast_ver`/`fs_ver`/`fo_astver` (Unverified, Confidence: Med). §3.7.1 as written cannot pass
  on 24 columns. **Unresolved — the user's call.**
- **CRLF broke the remote script twice.** Any route into the MobaXterm staging dir other than
  `coedit export` arrives with CRLF and bash dies with `syntax error near unexpected token '}'`.
  Signature: external byte count exceeds the anchor by exactly the line count (1732 vs 1688 = 44 CRs;
  4201 vs 4116 = 85). **Fix = `coedit export` only** (byte-for-byte, LF). Still: **never
  `coedit export` without asking.**
- **`run_test_ffmpeg8.sh` returned HTTP 200 with a 0-byte body** — the known `TestBench.11` trap. How
  it feeds rows to `test_ffmpeg8.php` is therefore **unverified**.
- v1 cols 2 and 5 differ from the pre-v1 original **by construction** (v1 reads the `batch_job_sep`
  blob: `flavorAssetId` at L51, `inputFileSyncLocalPath` at L27; the original reads the asset row:
  `fa.is_original=1` at L78, `concat(srcfs.file_root, srcfs.file_path)` at L70). **CC1 is not the
  reason they differ — it is where the difference becomes visible.** On non-promotion entries both
  routes agree.
- V2's recovery carries **one** `linked_id` hop; `kFileSyncUtils::resolve()` recurses. Depth ≥2 still
  reads pathless.
- `/tmp/kaltura-fetch/` holds both run outputs (`entry_samples.res`, `entry_chunk.res`) and the
  fetched `test_ffmpeg8.php`. **Not persisted into the repo. Dies on reboot.**
- Extracting rows from `_probe_v1_verscond_2026-09-12.res` needs `awk -F'\t' 'NF==24'` — line 1 is a
  date, and grepping ids alone produces a garbage diff.
- Process, unchanged: `chmod +x` every new script at creation; `coedit` needs the `bash ` prefix and
  the binding **name**; MobaXterm session dirs rotate (`1379420_2_0`, `1379420_2_1` seen this
  session); **targeted edits only** on `qqq_ffm8.sh`; `_mynotes_*.md` are the user's — skip.

## 4. Open questions for the user

1. **§3.3 recovery input shape** — the loop computes dropped ids, so a line range is meaningless.
   Comma list as `$1` (`bash samples_recover.sh "1_abc,1_def" [hdr]`), or a dropped-ids file plus
   from/count like the chunk script?
2. **§3.3 cols 20–24 on the asset route** — `srctype`/`root_raw`/`repl_raw` come from `entry` and stay,
   but `engine` and `b_src_path` come from `batch_job_sep`, which this route does not join. Emit them
   empty, or `left join bjc` purely to populate them?
3. **§3.7.1** — how to fix the validation target given the baseline's older 20–24 layout.
