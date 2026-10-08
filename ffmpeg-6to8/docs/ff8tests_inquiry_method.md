# Inquiry method — setX prod-vs-ff6/ff8 failure walk (raw notes for a future skill)

Written 2026-09-01 from Findings 1–4 (`_findings_2026-08-30.md`) + the s32 walk
(`1_vyweb25p` / `1_a1489tra`). Distinguishes **verified rules** from **hypotheses**.
Category scheme re-cut 2026-09-02 (§0).

---

## 0. Categories — two axes

**CS** = symptom, what the gate reported. These are `results.csv`'s A–E/X labels, split where one
label carried two symptoms. **CC** = cause, why it happened.

| CS | abbr | symptom | rows | CSV label |
|---|---|---|---|---|
| CS1 | `VMAF` | prod is the low-VMAF operand, no metadata diffs | s7, s9, s24, s31, s35, s37 | A |
| CS2 | `VBR` | `videoBitRate` ~6% lower on our side | s26, s39 | B |
| CS3 | `DUR` | prod's output longer than its source | s32, s34 | C |
| CS4 | `DIM` | output dimensions differ | s32, s33 | C |
| CS5 | `FPS` | 59.94→29.97 on our side | s41, s42 | D |
| CS6 | `AUD` | audio bitrate and sample rate lower on our side | s40, s41, s42 | D |
| CS7 | `CONT` | container id `mp42~isom` | s29, s34 | E |
| CS8 | `INC` | no verdict — the run did not complete | s10, s48, s49, s50 | X |

| CC | abbr | cause | rows |
|---|---|---|---|
| CC1 | `DRSRC` | Drop source swap — prod encoded the original ingest file, which Kaltura flagged deleted or never made an asset of, while leaving it on storage; setX encoded the promoted source asset | s7, s9, s24, s31, s35, s37, s26, s39, s29 |
| CC2 | `REPL` | Replacement — the entry was replaced, its assets are links to a temp entry's files, so prod's bytes come from the temp entry's job while setX works under the original entry's ids and flavorParams | s32, s33, s34 (s40's entry too) |
| CC3 | `DLTAS` | Deleted-asset — prod's asset row is not retrievable, the harness falls back to a hardcoded flavor and then crashes | s10 |
| CC4 | `PRMOL` | Params overload — the conversion profile's `overloadParams` are never merged, so the regenerated command uses bare flavorParams | s40, s41, s42 |

16 of the 19 failing rows carry a cause. The three without one are s48, s49, s50
(entry `1_m35j8fvw`) — see §5b.

### Retired ids — cited in older text, do not reuse

- `V1`→**CC1**, `V2`→**CC2**, `V6`→**CC3**, `V7`→**CC4**.
- `V3` *silent file rewrite* — **retired**, its row folded into CC1. On s29 prod's input was
  `1_nd91nhu1_import.mp4` (the raw import, no asset id in the name) and setX's was the promoted
  asset `1_nd91nhu1_1_0orxl7xj_1.mp4`. Two different input files, which is what the brand pair and
  the payload delta were showing — not a rewrite of one file.
- `V4` *null `cmdLines`* — **retired**. The convert flow runs `-kdl 2` and regenerates the command
  from flavorParams by design, so a `NULL` `cmdLines` is expected input, not a fault, and explains
  no measured diff.
- `V5` *KDL target re-derivation* — **retired**. KDL derives the target from the actual source on
  every run. It **propagates** a source difference into dims and bitrate; it does not cause one.
  Kept as the propagation step under CC2 (§3.3, §4 Dimensions).

---

## 1. Where things are

| artifact | location | access |
|---|---|---|
| setX convert log | `http://ny-www.kaltura.com/content/shared/tmp/qualityTest/TestBench.11/ff8tests/convert/setX/convert_ff6_<entry>_<asset>.conv.log` | plain HTTP from WSL, no VPN/shell. ~240–270 KB, 3–4k lines |
| setX compare logs | same dir, `compare_convert_{ff6,ff8,ff6_vs_convert_ff8}_<entry>_<asset>.log` | same. 670–860 KB |
| prod convert log | `entry/flavors/<pp>/<qq>/<entry>_<asset>_<ver>.mp4.conv.log` on `nvp1-kalt-ovp-content` S3 | **presigned URL, user-supplied** for partners that don't resolve anonymously |
| roll-up | `Downloads/results.csv` — `n,entry,asset,WxH,dur,prod_v_ff6,prod_v_ff8,ff6_v_ff8,ff8_regression,category,detail` | local |
| gate detail | `Downloads/report_ff6.csv` — Result, Severity+details, VMAF, SourceCompare 1st/2nd, 13 `diff<field:…>` cols | local |

- **No directory index** on the setX dir (200, empty body) — build names from `results.csv`.
- The plain `.log` next to a `.conv.log` is 0 B. Always take `.conv.log`.
- `/tmp` is wiped by WSL reboots. Two runs of evidence have already been lost there.
  Copy anything worth citing into the repo before stopping.

### Path partition rule (VERIFIED on 5 ids)

`getPathFromId(entryId)` = **last 4 chars of the entry id, split 2/2**:

| entry | partition |
|---|---|
| `1_vyweb25p` | `b2/5p` |
| `1_lz247mqn` | `7m/qn` |
| `1_rj6ufbt9` | `fb/t9` |
| `1_nbze5w4c` | `5w/4c` |
| `1_lm9tt3i1` | `t3/i1` |

This is the single most productive check in the whole process — see §3.1.

---

## 2. The `-line` record

setX's `test_ffmpeg8.php -line <arg>`. Appears ~6× per log; grep `\[line\] =>` or `\[14\] =>`.
Field layout as observed (s32, s34, s40):

```
1  entryId
2  srcAssetId
3  partnerId            ← NOT a byte size
4  createdAt
5  srcPath              ← file_sync path of the source
6  prodAssetId
7  prodPath             ← file_sync path of prod's rendition
8  cmdLines             ← PHP-serialized a:N{engineId => KDL template}, or the string NULL
9  duration (s)
10 |||                  ← separator
11+ prod's fmt/codecs/dims: contId, vidCodecId, flavorParamsId, contFmt, vidCodec, audCodec, W, H, ts
```

The trailing number before the format block is the **flavorParamsId** (487041, 487061,
1290181 …), not a size.

---

## 3. Check order — cheapest first, highest yield first

### 3.1 Do the paths belong to the record's entry?

Apply the §1 partition rule to `srcPath` and `prodPath` and compare to `entryId`.

- Both match → coherent record, proceed to 3.2.
- One or both differ → **source/pairing mismatch class**. The `-line` resolved genuine
  file_sync locations belonging to *other* entries. Everything downstream (dims, duration,
  bitrate, container brand, VMAF) may be an artifact of that, not of ffmpeg.
  - s34: ids from `1_vyweb25p`, source from `1_lz247mqn`, prod from `1_rj6ufbt9` — **three** entries.
  - s32: same three entries, different prod asset (`1_wjg8o96a` vs `1_vf81v623`).
  - s40: ids from `1_gc18dapy`, both paths from `1_nbze5w4c`.

### 3.2 Is `cmdLines` NULL?

**Not a cause — a record-shape tell.** Under `-kdl 2` the harness regenerates the command from
flavorParams whether the stored template is present or not, so neither state explains a measured
diff. What the NULL does tell you is that the flavorParamsOutput lookup on the record's ids found
nothing, which on s40 is the replacement's fingerprint: those rows belong to the temp entry
`1_nbze5w4c` / `1_cpd1j329`, not to `1_gc18dapy` / `1_3du6nptx` (CC2).

- **NULL** → read it as "ids and stored command live in different entries", then go to §3.1/CC2.
- **Present** → it was still not replayed. s32 had `a:3` templates and ran a regenerated command.

### 3.3 Diff the stored template against the executed command

- executed: grep `\[runConvert\] NOTICE: engine <N>:` in the setX log
- stored: the `cmdLines` blob, key = same engine id
- prod's own: grep `^ffmpeg -threads` in the prod log (also `ExecuteSession … cmdLine:`)

s32: stored said `-b:v 154k -s 704x360 -aspect 704:360 -crf 30`; executed was
`-b:v 400k -s 708x360 -aspect 708:360`, leading `-crf 30` dropped. KDL **re-derived** the target
from the actual source and overrode the stored numbers — which it does on every run. That is the
**propagation step**, not a cause: it converts the source difference (CC2 here) into the dims and
bitrate the gate then reports.

### 3.4 Probe both sources and compare

Both logs carry ffprobe JSON plus a parsed `[contentStreams] => {...}`. Pull
width/height/SAR/DAR/duration/bitrate for **each side's actual input**.

s32:

| | prod input `1_g14uzeng` | setX `-line` input `1_4jtjxtbx` |
|---|---|---|
| dims | 1760×900 | 1760×896 |
| DAR | 1.955556 | 1.964286 (55:28) |
| dur | 185.520 s | 181.320 s |
| bitrate | 128.85 kbps | 541.32 kbps |

That one table explained all three reported diffs.

---

## 4. Deduction rules

### Dimensions (VERIFIED in code — `infra/cdl/kdl/KDLFlavor.php`)

`evaluateTargetVideoFramesize()` :947 —

- both target dims unset (`:999`) → **target = source dims**
- target width unset (`:1005`) → `width = height × darSrcFrame`, where `darSrcFrame` is the
  source's frame ratio, replaced by the container DAR when they differ by >5% (`:983`)
- `round()` both (`:1152`)
- mod constraint (`:1173`): `modVal=16` normally, but **`modVal=2`** when
  `_forceMult16==0` (or the size is 640/480×360 or 1920×1080) *and* the target codec is in
  {H264, H264B, H264M, H264H, H265}
- `matchBestModConstrainedVideoFramesize()` :1210 — builds mod-down and mod-up for each dim
  (mod-up suppressed if it exceeds the source dim or the flavor's own dim), compares
  `|darSrcFrame − w/h|` across all 4 combos, takes the closest

Worked, s32 (h264b, mod-2, height 360 fixed, width unset):

| | prod (src 1760×900, DAR 1.955556) | setX (src 1760×896, DAR 55:28 = 1.964286) |
|---|---|---|
| 360 × DAR | 704.000 | 707.143 |
| round | 704 | 707 |
| mod-2 | 704%2=0 → unchanged | w_dw=706 (Δ 0.003175), w_up=708 (Δ 0.002381) → **up** |
| result | **704**×360 | **708**×360 |

s33 (source-sized flavor, both dims unset): target = source, mod-2 leaves both → source
height passes straight through, **900 vs 896**.

So `704~708` and `900~896` are **arithmetic on differing sources, not a scaler bug** — a
4-px source-height difference is enough. This overturned
`_rootcause_ff6_baseline_2026-08-28.md` §C, whose CS4 `DIM` rows resolve to CC2.

### Duration — the three-way triangulation

Measure prod, ours, and the `-line` source. Whichever operand is far from the source is
the one reading different content.

- s34: prod−src = 4208 ms, ours−src = 28 ms → prod read other content.
- s32: 185.520 − 181.320 = **4.200 s**, matching the row's `SC_1st:BAD`.

### Bitrate

`-b:v` 154k (prod) vs 400k (setX) with the flavor's nominal target = 400k. Prod's source
was 128.85 kbps, setX's 541.32 kbps.
**Hypothesis (Unverified):** KDL caps the video target toward a low source bitrate. This
would also produce CS2 `VBR`-looking `videoBitRate` diffs. Needs the KDL bitrate logic
read to confirm.

### Container brand / `contId`

`mp42~isom` is the ISOBMFF `ftyp` major_brand — **but only if the output is ISOBMFF**.
On an mp3 output (flavorParams 1290181) there is no `ftyp` at all; the tag arrives as an
ID3v2 `TXXX` frame copied from the input, so `contId` fingerprints the two runs' **inputs**,
not their muxers. Check the flavor's container before theorising about muxing.

Why the copy happens (VERIFIED, `man ffmpeg` 6.1.1): *"By default, global metadata is copied
from the first input file … These default mappings are disabled by creating any mapping of
the relevant type."* So an implicit `-map_metadata 0`. `-map_metadata -1` is the documented
dummy mapping that disables it — *"A negative file index can be used to create a dummy
mapping that just disables automatic copying."*

- The video flavor templates **do** carry `-map_metadata -1` → no `contId` diff possible.
- The mp3 template (1290181) **omits** it → the mp4 input's `major_brand`/`minor_version`/
  `compatible_brands` land in the mp3's ID3 and get compared.
- `KFFMpegMediaParser.php:205` guards on `isset($format->tags->major_brand)`, so a stripped
  tag leaves `containerId` **null**; both sides null ⇒ `compareObjects` emits nothing.

s29 verified pair, both probed with the same ffprobe 6.1.1, both written by Lavf60.3.100:

| | prod | setX ff6 |
|---|---|---|
| brand / minor / compatible | `mp42` / 0 / `mp42isom` | `isom` / 512 / `isomiso2avc1mp41` |
| duration | 2562.795102 | 2562.847347 |
| size | 20,502,784 | 20,503,133 |

Our source mp4 probes `isom / 512 / isomiso2avc1mp41` — an exact three-field match to our
mp3, which is what proves the inheritance. `isom/512/isomiso2avc1mp41` is ffmpeg's own mp4
muxer signature; `mp42/0/mp42isom` is not, so a different writer produced prod's input.

**Both inputs are now identified (2026-09-02, user):** prod encoded `1_nd91nhu1_import.mp4`, the
raw import; setX encoded the promoted asset `1_nd91nhu1_1_0orxl7xj_1.mp4`. So s29 is **CC1**, and
`contId` on this row fingerprints the two inputs, as on s34.

### VMAF

The gate is an **undirected parity test** on the score gap: our output being *better* trips
it identically to being worse. `ffm8_report.py`'s `Severity Details` prose inverts direction
on all 6 CS1 `VMAF` rows and both CS2 `VBR` rows — 8 of 15. The token (`BAD/SF-GD/2nd+`)
is correct; `2nd+` = second operand better. Always extract the sign yourself.

---

## 5. Cause catalogue — CC1–CC4

CC1 and CC2 share one root: **the file setX converted is not the file prod converted** (CC2 via a
different entry, so also different parameters). CC3 is a crash, CC4 a parameter-source gap on the
same file. Check in this order; CC1/CC2 are decidable from the setX log alone.

| CC | abbr | fingerprint | rows |
|---|---|---|---|
| CC1 | `DRSRC` | prod's `-i` path names a file the API listing has no asset for — a `_11` version whose asset id is absent, or a pre-asset `<entry>_import.<ext>`; setX's `-line` source is the promoted asset | s7, s9, s24, s31, s35, s37, s26, s39, s29 |
| CC2 | `REPL` | `-line` path partition ≠ entry id (§3.1); ids and paths name different entries; prod's convert log is the temp entry's job | s32, s33, s34, s40 |
| CC3 | `DLTAS` | log's resolved `flavorId` ≠ `-line` field 12, and equals the hardcoded fallback **487061**; run dies in `doKdl` before ffmpeg | s10 |
| CC4 | `PRMOL` | executed params equal the *bare* flavorParams defaults; prod's equal the conversion profile's overloads. Typically fps and audio bitrate | s40, s41, s42 |

Retired `V3`/`V4`/`V5` and the `V→CC` map: §0.

### CC4 `PRMOL` — `overloadParams` dropped (entry `1_gc18dapy`, partner 2783511, profile 13627093)

`test_ffmpeg8.php:493` takes `assetParamsPeer::retrieveByPK($flavorId)` — the bare flavorParams
row — and hands it to `CDLGenerateTargetFlavors`. It never reads the entry's
`conversionProfileId` and never merges `conversionProfileAssetParams.overloadParams`. Prod does.

| assetParamsId | profile `overloadParams` | prod measured | setX measured |
|---|---|---|---|
| 487061 (s40 `1_3du6nptx`) | AudioBitrate **192**, SampleRate 48000, *no MaxFrameRate* | 189.38 kbps, 29.97 fps | 61.59 kbps, 29.97 fps |
| 487081 (s41 `1_fug3u5j1`) | **MaxFrameRate 60**, AudioBitrate **256**, 48000 | 253.38 kbps, **59.94** fps | 125.59 kbps, **29.97** fps |
| 487091 (s42 `1_40ymibaz`) | **MaxFrameRate 60**, AudioBitrate **320**, 48000, + `ConversionEnginesExtraParams` (`-async 2 -vsync 1 -crf 20 -maxrate 4000k …`) | 317.38 kbps, **59.94** fps | 125.59 kbps, **29.97** fps |

Prod's audio tracks each overload (192→189.38, 256→253.38, 320→317.38); setX tracks the
flavorParams default (64→61.59, 128→125.59). The fps diff appears on exactly the two rows
carrying `MaxFrameRate 60` and is absent on the one without it. s41's executed command
confirms it: `-b:v 2500k -s 1280x720 -r 29.97 -g 60 … -b:a 128k -ar 44100 -ac 2` — no overload,
no `-async 2 -vsync 1`.

Fingerprint: **`vidFps` exactly halved (59.94→29.97) plus a halved `audBitR`, with
`SC_2ndRes BAD` and `ff6_v_ff8 PASS`.** Also inflates "ours is better" VMAF (+5.3 / +5.5),
since a 29.97 output is scored against a 59.94 reference.

The `overloadParams` are only readable with an **admin KS** (§5a) — the user supplied them here.

### CC3 `DLTAS` — deleted prod asset (s10, entry `1_mf0519c5` / asset `1_lc2lxd6h`)

`test_ffmpeg8.php:482-489`:

```php
$asset = assetPeer::retrieveById($assetId);
if(isset($flavorId)) ;
else if(isset($asset)) $flavorId=$asset->getFlavorParamsId();
else $flavorId=487061;          // hardcoded fallback, silent
```

`assetPeer::setDefaultCriteriaFilter()` (`alpha/lib/model/assetPeer.php:65`) adds
`STATUS != FLAVOR_ASSET_STATUS_DELETED`, and `retrieveById` (:153) runs under it — so a
deleted asset yields null. (`retrieveByIdNoFilter` :169 exists; the harness doesn't use it.)
**null ≠ "deleted" by itself** — permission/partner scoping (limited-access accounts) gives the
same null. s10 was determined DELETED by the user.

Fingerprints, in order of cost:

1. `grep 'doKdl\] NOTICE: flavorId:'` vs `-line` field 12. A resolved **487061** that the
   `-line` doesn't name = the fallback fired. In s10 the fallback flavor is 540p/h264m/900k
   while the rendition under test is 640×360/h264b/400k — a different rendition entirely.
2. The run then dies: `PHP Fatal … getPartnerId() on null in KDLWrap.php:50`
   (`assetPeer::retrieveById($cdlMediaInfo->getFlavorAssetId())` also null, no guard).
   0.12 s, no ffmpeg, no ffprobe, no `ScanType` — **an INCOMPLETE row can be a hard crash,
   not a hang.** Check the tail before assuming a fetch stall.
3. Kaltura API cross-check (see below) — corroborating, not decisive.

### Kaltura API check — works without credentials

Unprivileged widget KS is enough to read entry + asset rows:

```
KS=$(curl -s "http://ny-www.kaltura.com/api_v3/service/session/action/startWidgetSession?widgetId=_<partnerId>&format=1" | jq -r .ks)
curl -s -d "ks=$KS" -d "entryId=<entry>" -d format=1 .../service/baseentry/action/get
curl -s -d "ks=$KS" -d "entryId=<entry>" -d format=1 .../service/flavorasset/action/getByEntryId
```

- `getByEntryId` returns every asset's `id, flavorParamsId, status, width, height, bitrate`.
  s26 (`1_cz6jl1xv`, partner 391241): `1_1bkueany`=487041/854×360/272k, `1_3ezzwgll`=487091.
- `flavorAsset.get` (by asset id alone) is `SERVICE_FORBIDDEN` to a widget KS — needs admin.
- s10's entry `1_mf0519c5` **and** its `srcPath` entry `1_njjwa8zh` both return
  `ENTRY_ID_NOT_FOUND` (partner 1751071), while the s26 control on the same route succeeds.
  A widget KS cannot separate deleted from non-public, so treat this as a sign only.

Command provenance — which params the executed command came from — is not a cause on its own,
but it belongs in the same sweep: it is what makes a parameter diff meaningless (§3.2, CC4).

**CC1 need not be visible in the paths.** With CC2 something in the `-line` points elsewhere.
With CC1 the record can be entirely self-consistent — prod's `-i` sits under the entry's own
partition — and the swap shows only in the *payload*: identical encoder, bitrate, sample rate,
channels, yet duration and size differ (s29: +52 ms, +349 B). The same input would give a
byte-identical output, so a payload delta is proof of two inputs. Inherited container tags are
the cheap tell (§4 Container brand); the payload delta is the proof. This is the evidence the
retired `V3` "silent file rewrite" was reading — right evidence, wrong conclusion: s29's two
inputs are now named (§0).

### The two underlying Kaltura mechanisms

**(a) Promote-and-drop** = **CC1 `DRSRC`** (Finding 1, all 6 CS1 `VMAF` rows). Kaltura promotes the
highest-quality asset to `source` and flags the original **deleted while its file stays on
storage**. `flavorAsset.getByEntryId` therefore cannot see prod's real input, yet
`…_<origAsset>_11.<ext>` is still fetchable. Fingerprints:

- prod's real input is a `_11` version with an asset id absent from the API listing
- 5 of 6 were Chrome-captured WebM/VP9, 1 was Intel-QSV h264 → **mechanism, not codec**
- the promoted `source` carries `video warnings: 2107,<actual>,4000#The target flavor
  bitrate … does not comply` and `isOriginal: true`, flavorParamsId 487091

**(b) Replacement / relinking** = **CC2 `REPL`** (Finding 2 + s32/s34). Replacement creates a temp entry with
its own ids; on completion the original entry's assets become **links** to the temp entry's
files. Fingerprints:

- `-line` paths partition to a *different* entry than the ids (§3.1)
- prod's log, run earlier, reads the entry's **own** partition
- ⇒ the relinking happened **between** the prod run and the `-line` build.
  s32: prod 2026-05-01, setX 2026-06-17.
- **Unverified:** that the link targets are replacement temp entries specifically. Not
  checked against file_sync records.
- Corollary, explanatory only — **no diagnostic weight** (§3.2): `cmdLines` comes back NULL when
  the flavorParamsOutput rows carrying the stored command belong to the temp entry, so a lookup
  keyed on the original ids finds nothing. Plausible, unverified.

---

## 5a. What only the user can get (no access from here)

Ask for these by name; don't burn turns rediscovering that they're blocked.

| needed | why blocked | what to ask for |
|---|---|---|
| `conversionProfile.get`, `conversionProfileAssetParams.list` | `SERVICE_FORBIDDEN` to a widget KS | an **admin KS or admin secret** for the entry's partner |
| `flavorParams.get`, `flavorAsset.get` (by asset id) | same | same admin KS |
| whether a null `retrieveById` was **DELETED** vs permission-scoped | widget KS can't see either; both surface as `ENTRY_ID_NOT_FOUND` | the user's determination, or admin KS + `retrieveByIdNoFilter`-equivalent |
| prod's own `.conv.log`, prod's source file | S3 `nvp1-kalt-ovp-content` = 403 anonymously | a **presigned URL** per object (time-limited credential — never commit it) |
| re-run of an INCOMPLETE row | no shell on `nvp1-arm4-gmmnq` | the user re-runs `test_ffmpeg8.php -line …` |

Readable from here without credentials: the setX logs over plain HTTP, and — via an unprivileged
widget KS — `baseEntry.get` and `flavorAsset.getByEntryId` (see §5 Kaltura API check).

## 5b. Uncaused rows — s48, s49, s50 (entry `1_m35j8fvw`)

Three CS8 `INC` rows with **no cause established**, and the label they carry is wrong.

- `results.csv` calls them *malformed source, hung at scan-type*. **Retracted:** on `TestBench.11`
  these three assets (`1_csxrbqmv`, `1_9xkbyaxz`, `1_hj85ibq6`) have **no `convert_ff6_*.conv.log`
  at all**, so there is no run to have hung at scan-type.
- The same entry's other five assets (`1_6cs5ud8m`, `1_xdu5jy99`, `1_o8h0syhm`, `1_hatfhst1`,
  `1_8nqtkhau`) each logged and PASSed inside one 10:56–10:58 window on 2026-06-17. The source is
  convertible and the entry is fine — which also removes the S3-fetch-hang hypothesis carried over
  from s10.
- 8 `results.csv` rows for the entry vs 5 convert logs. The open question is why three sessions
  produced a roll-up row but no convert log — i.e. whether they ran at all.
- s10 is **not** in this bucket: it has a log, and it crashed (CC3).

## 5c. Symptom → candidate cause

| CS | first candidate | then | discriminating check |
|---|---|---|---|
| CS1 `VMAF` | CC1 | — | prod's `-i` path against the API asset listing (§3.1, §5) |
| CS2 `VBR` | CC1 | CC4 | is rate control capped CRF? then bitrate is input-driven, not a target |
| CS3 `DUR` | CC2 | — | prod's output vs its **own** source duration, then partition-check the paths |
| CS4 `DIM` | CC2 | CC1 | recompute KDL's mod-2 math from each run's actual source dims (§4) |
| CS5 `FPS` | CC4 | CC2 | executed `-r` vs bare flavorParams vs the profile's `MaxFrameRate` |
| CS6 `AUD` | CC4 | CC1 | executed `-b:a`/`-ar` vs the flavorParams defaults (64/128k, 44100) |
| CS7 `CONT` | CC1 | — | non-ISOBMFF flavor? then the brand is inherited from the input (§4) |
| CS8 `INC` | CC3 | — | tail of the convert log; **no log at all ⇒ §5b**, not a hang |

## 6. Traps

- `results.csv` / `report_ff6.csv` diff pairs read **f1-f2 = prod − ours**. Getting this
  backwards inverts every conclusion.
- Prod may run **chunked** (`KChunkedEncode`, memcache `tokenprodng`) while setX runs plain
  single-process ffmpeg — an independent confound on any byte-level comparison. s32 is the
  reverse: both sides chunked (prod concurrent 30, setX 90).
- One entry can produce several failing rows. Establish the mechanism once per **entry**,
  not per row: CC4 = 3 rows / 1 entry (`1_gc18dapy`); s32/s33/s34 = 3 rows / 1 entry.
- A **CS** label is not a cause — that is the whole point of the two axes (§0). §C's two
  "independent defects" collapsed into one source swap once both inputs were probed, and one CS
  can map to more than one CC (§5c).
- `unzip` is absent in this WSL; use `python3 -c "import zipfile…"`.
- Compound bash (`cmd || echo`) breaks permission-allowlist matching and forces a prompt.

---

## 6a. Note — incorporate the report's anomaly sensing

The sample-generation report carries **anomaly detection** over the generated sample set. Those
same criteria apply to the generation, convert/compare and evaluation procedures — an anomaly
flagged at generation time is a candidate explanation for a failing row, and the checks are worth
running again at convert and at evaluation.

**Do not duplicate the criteria here** — they change. The authoritative list lives in the sample
report's own design doc (`docs/sample-extract-design-v2.md`, the anomaly-set section) and in the
report the generation run emits. Read them from there.

Also to be covered by that anomaly set: **non-standard WxH** (output dimensions — definition still
open: frequency threshold vs aspect-ratio deviation).

---

## 7. Minimal runbook per sample

1. Row from `results.csv` (entry, asset, WxH, dur, category, detail) + `report_ff6.csv` diffs.
2. Fetch the setX ff6 log by name. Grep `\[line\] =>`.
3. Partition-check both paths against the entry id (§3.1).
4. Read the resolved `flavorId` and the executed command; compare its params against prod's and
   against the bare flavorParams defaults (§3.2–3.3). A NULL `cmdLines` is expected and proves
   nothing; a gap against the profile's overloads is CC4.
5. Fetch prod's `.conv.log` (presigned; ask the user when the partner doesn't resolve).
   Take its `-i` path — that is prod's **real** input.
6. Probe both inputs; build the 4-row table (dims, DAR, duration, bitrate).
7. Recompute the reported diffs from those two inputs (§4). Anything that falls out of the
   input difference is a harness artifact, not an ffmpeg 6→8 effect.
8. Only what survives step 7 is a candidate real defect — and `ff6_v_ff8` is the sole
   apples-to-apples comparator in the row.
