#!/usr/bin/env python3
#######################################################
# V2 stage 3 -- chunk loop
#   docs/sample-extract-design-v2.md  §4.1, §4.2, §4.3
#   (§4.2 post-processing -- aggregation is 4.2.1; §4.3 reporting, last)
#
# Drives samples_chunk.sh (bj route) and samples_recover.sh (asset route) over
# the driver's ids file, one chunk at a time. Calls the bash scripts; never
# mysql directly.
#
# §4.1.1 -- read the ids file in chunks of N (N=1000 default).
# §4.1.2 -- the bj route needs no id list: samples_chunk.sh cuts its own chunk
#           out of the ids file from FROM/COUNT and quotes it. The comma list is
#           built only for samples_recover.sh, which takes it UNQUOTED as $1
#           and quotes it internally.
# §4.1.3 -- run samples_chunk.sh per chunk: stdout -> chunk_<i>.csv,
#           stderr -> chunk_<i>.err, 'hdr' on chunk 0 only. DB_SRV/DB_USR/DB_PSW
#           are read from the environment by the bash script, so the env is
#           inherited as-is.
# §4.1.4 -- c1 of the chunk CSV is the entry id (samples_chunk.sh selects e.id
#           first; the header row's c1 is the literal 'entry'). Collect c1 into a
#           set, subtract from the chunk -> dropped ids, in chunk order.
# §4.1.5 -- if dropped is non-empty, call samples_recover.sh with those ids as an
#           unquoted comma list ($1), no 'hdr' (the header is already in
#           chunk_0.csv), and APPEND its stdout to chunk_<i>.csv / stderr to
#           chunk_<i>.err. --start/--finish are passed through as $2/$3; when
#           omitted the script's own defaults apply.
# §4.1.6 -- still-dropped after recovery. NOT a presence test: R6 makes every
#           recovery input id emit at least one row, so re-subtracting c1 would
#           always give the empty set. Usability lives in c26 rca, so an entry
#           counts as recovered only when it has a row with rca ''. Still-dropped
#           = dropped ids with no such row. bj rows carry rca '' by construction,
#           so the same test over the whole CSV is consistent.
#
# §4.2.1 -- append the chunk CSV to the joint CSV, header once.
# §4.2.2 -- delimiter tab -> '~'.
# §4.2.3 -- remove the doubled '//' in paths.
# §4.2.4 -- c23: extract the value out of the truncated custom_data substring.
# §4.2.5 -- c24: same.
# §4.2.6 -- drop non-usable rows (c26 rca non-empty) from --final; they stay in
#           the joint CSV.
# §4.2.7 -- manage duplicates over the finished joint CSV -> --final (shuffled).
#
# §4.3.1 -- the joint report: run header, then session totals, rca breakdown
#           and lists, written once after the loop; per-chunk counters stay in
#           each chunk's .err.
# S1, S2 (docs/ff6to8-issues-and-actions.md) -- the source in --final. In the route=asset rows
#           the DB gives the promoted copy (S2); in bj rows of entries trimmed or
#           replaced after the convert, the output is made from another source (S1).
#           Prod's convert log on S3 (c7 + .conv.log) names the file that the
#           output was made from. c5 is corrected from the log. A row with
#           no log, not exactly one source in it, or a source missing on S3 is
#           removed from --final; it stays in the joint CSV. Needs S3 access (pod).
#
# §4.3.2 -- anomaly checks are not in the report; they run on demand.
#
# The per-chunk csv/err files are TRANSIENT -- once the joint CSV and joint
# report are final they carry nothing that is not already in them, so --outdir
# defaults to /tmp.
#
#   python3 samples_generate.py entries.ids
#   python3 samples_generate.py entries.ids --chunk-size 10000 --outdir /tmp/smp
#   python3 samples_generate.py --fix-sources old_final.csv --final new_final.csv
#######################################################
import argparse
import os
import random
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import unquote

HERE = os.path.dirname(os.path.abspath(__file__))
CHUNK_SH = os.path.join(HERE, "samples_chunk.sh")
RECOVER_SH = os.path.join(HERE, "samples_recover.sh")

OUT_DELIM = "~"                 # §4.2.2
COL_SRC_PATH = 5                # S2
COL_ASSET = 6                   # §4.2.7
COL_AST_PATH = 7                # S2
COL_ROOT_RAW = 23               # §4.2.4
COL_REPL_RAW = 24               # §4.2.5
COL_ROUTE = 25                  # S2
COL_RCA = 26                    # §4.2.6

# S2 -- S3 access; on a pod aws is not on the PATH of a kubectl exec shell
AWS = shutil.which("aws") or "/root/.local/bin/aws"
AWS_PROFILE = "buckets"
S3_JOBS = 8
S3_BATCH = 200

# s:<len>:"<value>" or i:<value> after the key. The substring is cut mid-blob, so
# the closing quote may be absent.
_SER = re.compile(r'^[^"]*";(?:s:\d+:"([^"]*)"?|i:(-?\d+))')

# what mysql writes to stderr; the password warning is not an error
_MYSQL_ERR = re.compile(r"^(ERROR\b|mysql: )")
_PSW_WARN = "Using a password on the command line"


def read_ids(path):
    """(ids, header_lines). Entry ids one per line, blank lines dropped, order
    preserved. Leading '#' lines are the header and are not ids."""
    ids, nhdr, in_hdr = [], 0, True
    with open(path) as fh:
        for ln in fh:
            s = ln.strip()
            if in_hdr and s.startswith("#"):
                nhdr += 1
                continue
            if not s:
                continue
            in_hdr = False
            ids.append(s)
    return ids, nhdr


def read_window(path):
    """(start, finish) off the ids file's '#START=<d> FINISH=<d>' header line,
    or ('', '') when there is none."""
    start = finish = ""
    with open(path) as fh:
        for ln in fh:
            s = ln.strip()
            if not s.startswith("#"):
                break
            for tok in s.lstrip("#").split():
                k, _, v = tok.partition("=")
                if k == "START":
                    start = v
                elif k == "FINISH":
                    finish = v
    return start, finish


def chunks_of(n_ids, size):
    """(index, from, count) per chunk. `from` is 1-based, as samples_chunk.sh wants."""
    out = []
    for i, start in enumerate(range(0, n_ids, size)):
        out.append((i, start + 1, min(size, n_ids - start)))
    return out


def id_list(ids):
    """Comma list for samples_recover.sh $1 -- unquoted; the script quotes it."""
    return ",".join(ids)


def run_chunk(ids_file, frm, cnt, hdr, csv_path, err_path):
    """samples_chunk.sh -> csv_path / err_path. Returns (rc, seconds)."""
    cmd = ["bash", CHUNK_SH, ids_file, str(frm), str(cnt)]
    if hdr:
        cmd.append("hdr")
    t0 = time.time()
    with open(csv_path, "wb") as out, open(err_path, "wb") as err:
        rc = subprocess.call(cmd, stdout=out, stderr=err)
    return rc, time.time() - t0


def run_recover(drops, start, finish, csv_path, err_path):
    """samples_recover.sh over the dropped ids; stdout APPENDED to csv_path,
    stderr to err_path. No 'hdr'. Returns (rc, seconds)."""
    cmd = ["bash", RECOVER_SH, id_list(drops)]
    if start and finish:
        cmd += [start, finish]
    t0 = time.time()
    with open(csv_path, "ab") as out, open(err_path, "ab") as err:
        rc = subprocess.call(cmd, stdout=out, stderr=err)
    return rc, time.time() - t0


def emit(msg, err_path):
    """A counter line, to our own stderr AND appended to the chunk's .err so the
    file is self-contained. err_path is written by samples_chunk.sh first, so
    every emit() call happens after that run."""
    print(msg, file=sys.stderr)
    with open(err_path, "a", encoding="utf-8") as fh:
        fh.write(msg + "\n")


def mysql_errors(err_path):
    """mysql's own error lines out of a chunk .err. The password warning is not one."""
    out = []
    with open(err_path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            s = ln.rstrip("\n")
            if _MYSQL_ERR.match(s) and _PSW_WARN not in s:
                out.append(s)
    return out


def report_header(rep_path, fields):
    """§4.3.1 -- the run header, written before the loop."""
    with open(rep_path, "a", encoding="utf-8") as fh:
        fh.write("== samples_generate.py -- V2 chunk loop\n")
        fh.write(time.strftime("%a %b %d %I:%M:%S %p %Z %Y") + "\n")
        for k, v in fields:
            fh.write("%s: %s\n" % (k, v))
        fh.write("\n")


def append_report(rep_path, title, fields):
    """§4.3.1 -- one block appended to the single joint report (the
    session totals, written once after the loop)."""
    with open(rep_path, "a", encoding="utf-8") as fh:
        fh.write("== %s\n" % title)
        for k, v in fields:
            fh.write("%s: %s\n" % (k, v))
        fh.write("\n")


def csv_entries(csv_path):
    """Entry ids (c1) present in a chunk CSV. Header row and blank lines skipped."""
    seen = set()
    with open(csv_path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            eid = ln.split("\t", 1)[0].strip()
            if eid and eid != "entry":
                seen.add(eid)
    return seen


def dropped(chunk_ids, yielded):
    """Chunk ids absent from the chunk CSV, in chunk order."""
    return [i for i in chunk_ids if i not in yielded]


def csv_usable(csv_path):
    """Entry ids (c1) with at least one USABLE row -- c26 rca empty. Header skipped.
    A 26-field line is required; a short line cannot be judged and is skipped."""
    ok = set()
    with open(csv_path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            f = ln.rstrip("\n").split("\t")
            if len(f) < 26 or not f[0].strip() or f[0].strip() == "entry":
                continue
            if f[25].strip() in ("", "NULL"):
                ok.add(f[0].strip())
    return ok


def csv_rca(csv_path, ids):
    """For the given entry ids: the set of non-empty c26 rca labels on their rows.
    A 26-field line is required; a short line cannot be judged and is skipped."""
    want, labels = set(ids), {}
    with open(csv_path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            f = ln.rstrip("\n").split("\t")
            if len(f) < 26 or f[0].strip() not in want:
                continue
            rca = f[25].strip()
            if rca not in ("", "NULL"):
                labels.setdefault(f[0].strip(), set()).add(rca)
    return labels


def ser_value(raw):
    """§4.2.4/§4.2.5 -- the value out of a truncated custom_data substring."""
    raw = (raw or "").strip()
    if not raw or raw == "NULL":
        return ""
    m = _SER.match(raw)
    if not m:
        return ""
    return (m.group(1) if m.group(1) is not None else m.group(2)).strip()


def squeeze_slashes(v):
    """§4.2.3 -- collapse runs of '/' to one."""
    return re.sub(r"/{2,}", "/", v) if v else v


def post_process(fields):
    """§4.2.2-§4.2.5 on one already-split row."""
    out = [squeeze_slashes(f) for f in fields]
    out[COL_ROOT_RAW - 1] = ser_value(fields[COL_ROOT_RAW - 1])
    out[COL_REPL_RAW - 1] = ser_value(fields[COL_REPL_RAW - 1])
    return out


def append_joint(csv_path, joint_path, write_header):
    """§4.2.1 -- post-process the chunk CSV and append it to the joint CSV.
    Header written only when write_header. Returns (rows appended, malformed rows).
    §4.2.1 -- a row with <26 fields is malformed: counted, and written as-is
    (no post_process, which indexes c23/c24) so it stays inspectable in the joint."""
    appended = malformed = 0
    with open(csv_path, encoding="utf-8", errors="replace") as src, \
            open(joint_path, "a", encoding="utf-8") as dst:
        for ln in src:
            f = ln.rstrip("\n").rstrip("\r").split("\t")
            if not f or not f[0].strip():
                continue
            if f[0].strip() == "entry":
                if write_header:
                    dst.write(OUT_DELIM.join(f) + "\n")
                    write_header = False
                continue
            if len(f) < COL_RCA:
                malformed += 1
                dst.write(OUT_DELIM.join(f) + "\n")
            else:
                dst.write(OUT_DELIM.join(post_process(f)) + "\n")
            appended += 1
    return appended, malformed


def write_final(joint_path, final_path, max_assets):
    """§4.2.7 -- collapse duplicate asset ids (c6) to one random row, then keep up
    to max_assets random assets per entry (c1). The output rows are shuffled.
    Returns the number of rows written (header excluded)."""
    header = ""
    by_asset = {}                       # (entry, asset) -> [row, ...]
    order = []                          # (entry, asset) in first-seen order
    with open(joint_path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            row = ln.rstrip("\n")
            if not row:
                continue
            f = row.split(OUT_DELIM)
            if f[0] == "entry":
                header = row
                continue
            # §4.2.6 -- non-usable rows (c26 rca non-empty, or a short line, as
            # csv_usable) stay in the joint CSV only; they never reach final
            if len(f) < COL_RCA or f[COL_RCA - 1].strip() not in ("", "NULL"):
                continue
            key = (f[0], f[COL_ASSET - 1])
            if key not in by_asset:
                by_asset[key] = []
                order.append(key)
            by_asset[key].append(row)

    keep = {}                           # entry -> [asset, ...]
    for entry, asset in order:
        keep.setdefault(entry, []).append(asset)
    if max_assets > 0:
        for entry, assets in keep.items():
            if len(assets) > max_assets:
                keep[entry] = random.sample(assets, max_assets)

    rows = [random.choice(by_asset[(entry, asset)]) for entry, asset in order
            if asset in keep[entry]]
    random.shuffle(rows)
    with open(final_path, "w", encoding="utf-8") as dst:
        if header:
            dst.write(header + "\n")
        for row in rows:
            dst.write(row + "\n")
    return len(rows)


# S2 -- why the source is corrected. The asset route takes the source from the
# entry's current original. After the convert, prod may delete the uploaded file
# and make a converted copy the original (promoted). The CSV then points to the
# copy, while prod encoded the upload, and the harness would encode another file
# than prod did. Only prod's convert log names the real one.
#
# S1 -- the bj route takes the source from the convert job, but the output from the
# asset as it is now. When the entry was trimmed or replaced after the convert, the
# asset holds another output, stored under another entry and made from that entry's
# source. Its own convert log names that source, so the same correction applies.

# a log line that runs ffmpeg, and its -i values
_FF_LINE = re.compile(r"\S*ffmpeg\S* ")
_FF_INPUT = re.compile(r""" -i +("[^"]*"|'[^']*'|\S+)""")


def s3_path(path):
    """/<bucket>/<key>. '/web' is the content bucket, as in the harness."""
    if path.startswith("/web/"):
        path = "/nvp1-kalt-ovp-content/" + path[len("/web/"):]
    return squeeze_slashes(path)


def aws(*args):
    """stdout of an aws command, or None when the object does not exist (404).
    Any other failure raises, so an access problem never reads as a missing file."""
    r = subprocess.run([AWS, "--profile", AWS_PROFILE] + list(args),
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE)
    if r.returncode == 0:
        return r.stdout.decode("utf-8", "replace")
    err = r.stderr.decode("utf-8", "replace").strip()
    if "(404)" in err or "(NoSuchKey)" in err:
        return None
    raise RuntimeError("aws %s: %s" % (" ".join(args), err))


def log_source(log):
    """The source in prod's convert log, or None unless there is exactly one."""
    found = set()
    for ln in log.splitlines():
        if not _FF_LINE.match(ln):
            continue
        for p in _FF_INPUT.findall(ln):
            p = p.strip("\"'")
            # the same file is logged as an S3 path, a signed S3 URL or a signed
            # proxy URL; all are brought to /<bucket>/<key>, as in the CSV
            if p.startswith("http"):
                p = unquote(p.split("?", 1)[0])
                p = re.sub(r"^https?:/+[^/]+/direct/s3/bucket/([^/]+)/sig/[^/]+/",
                           r"/\1/", p)
                p = re.sub(r"^https?:/+([^./]+)\.s3[^/]*/", r"/\1/", p)
            # a chunked convert encodes video and audio apart and merges them; the
            # merge reads these temporary files, they are not the source
            if "tmp_convert" in p or "chunkenc" in p:
                continue
            # the watermark image is an input too
            if ".wmtmp." in p:
                continue
            found.add(s3_path(p))
    return found.pop() if len(found) == 1 else None


def fix_source(row):
    """(row, or None to remove it; outcome) for one row."""
    f = row.split(OUT_DELIM)
    log = aws("s3", "cp", "s3:/" + s3_path(f[COL_AST_PATH - 1]) + ".conv.log", "-")
    if not log:
        return None, "no_log"
    src = log_source(log)
    if src is None or not re.match(r"/[^/]+/.", src):
        return None, "no_single_source"
    # the upload is marked deleted in the DB, so make sure that the file still exists
    bucket, key = src[1:].split("/", 1)
    if aws("s3api", "head-object", "--bucket", bucket, "--key", key) is None:
        return None, "source_missing"
    if src == s3_path(f[COL_SRC_PATH - 1]):
        return row, "same"
    # c5 only: c2 (source asset id) stays as the DB gave it; the harness takes the
    # real asset id from the file name
    f[COL_SRC_PATH - 1] = src
    return OUT_DELIM.join(f), "fixed"


def needs_check(row):
    """S2: every asset row. S1: a bj row whose output is stored under another entry
    than c1 and the source's. The entry was trimmed or replaced after the convert,
    so the output can come from another source than the job's."""
    f = row.split(OUT_DELIM)
    if len(f) < COL_ROUTE:
        return False
    if f[COL_ROUTE - 1] == "asset":
        return True
    # a file name starts with its entry id, 10 characters
    src, out = (os.path.basename(f[c - 1])[:10] for c in (COL_SRC_PATH, COL_AST_PATH))
    return f[COL_ROUTE - 1] == "bj" and out not in (f[0], src)


def fix_sources(csv_path, out_path):
    """S1, S2 -- csv_path -> out_path (may be the same file) with the sources
    corrected. Written only when every row was checked. Returns the
    report fields."""
    with open(csv_path, encoding="utf-8", errors="surrogateescape", newline="\n") as fh:
        rows = [ln.rstrip("\n") for ln in fh]
    todo = [i for i, r in enumerate(rows) if needs_check(r)]
    n = dict.fromkeys(("same", "fixed", "no_log", "no_single_source", "source_missing"), 0)
    removed = []
    with ThreadPoolExecutor(S3_JOBS) as pool:
        # in batches, so that a failure stops the run early
        for b in range(0, len(todo), S3_BATCH):
            part = todo[b:b + S3_BATCH]
            for i, (row, what) in zip(part, pool.map(fix_source, [rows[i] for i in part])):
                n[what] += 1
                if row is None:
                    f = rows[i].split(OUT_DELIM)
                    removed.append("%s/%s:%s" % (f[0], f[COL_ASSET - 1], what))
                rows[i] = row
            print("sources checked %d/%d" % (b + len(part), len(todo)), file=sys.stderr)
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8", errors="surrogateescape", newline="\n") as dst:
        for r in rows:
            if r is not None:
                dst.write(r + "\n")
    os.replace(tmp, out_path)
    return ([("checked_rows", len(todo))] + list(n.items())
            + [("removed_rows", len(removed)), ("removed", ",".join(removed))])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids_file", nargs="?")
    ap.add_argument("--fix-sources", metavar="CSV", default="",
                    help="only correct the sources of this final CSV, "
                         "into --final; no ids_file, no DB")
    ap.add_argument("--chunk-size", type=int, default=1000)
    ap.add_argument("--outdir", default="/tmp",
                    help="where chunk_<i>.csv/.err are written (transient; default /tmp)")
    ap.add_argument("--joint", default="samples_joint.csv",
                    help="joint CSV, post-processed, '%s'-delimited" % OUT_DELIM)
    ap.add_argument("--final", default="samples_final.csv",
                    help="final CSV after §4.2.6 filtering and §4.2.7 duplicate management")
    ap.add_argument("--report", default="samples_joint.rep",
                    help="joint report, written once after the loop (§4.3.1)")
    ap.add_argument("--max-assets", type=int, default=2,
                    help="max assets kept per entry; 0 = no cap")
    ap.add_argument("--start", default="",
                    help="recovery START ($2); overrides the ids file header")
    ap.add_argument("--finish", default="",
                    help="recovery FINISH ($3); overrides the ids file header")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the plan; run nothing")
    args = ap.parse_args()

    if args.fix_sources:
        try:
            fields = fix_sources(args.fix_sources, args.final)
        except (OSError, RuntimeError) as e:
            sys.exit("samples_generate.py: source fix failed, %s not written: %s"
                     % (args.final, e))
        for k, v in fields:
            print("%s: %s" % (k, v))
        return
    if not args.ids_file:
        ap.error("ids_file is required")

    if args.chunk_size < 1:
        sys.exit("samples_generate.py: --chunk-size must be >= 1")

    os.makedirs(args.outdir, exist_ok=True)
    if not os.access(args.outdir, os.W_OK):
        sys.exit("samples_generate.py: outdir not writable: %s" % args.outdir)

    ids, nhdr = read_ids(args.ids_file)
    if not ids:
        sys.exit("samples_generate.py: no ids in %s" % args.ids_file)

    # dates: CLI -> ids file header -> samples_recover.sh's own defaults
    if args.start and args.finish:
        start, finish = args.start, args.finish
    else:
        start, finish = read_window(args.ids_file)

    chunks = chunks_of(len(ids), args.chunk_size)
    print("ids_file=%s  ids=%d  chunk_size=%d  chunks=%d  outdir=%s  joint=%s  report=%s"
          % (args.ids_file, len(ids), args.chunk_size, len(chunks), args.outdir,
             args.joint, args.report), file=sys.stderr)
    if not args.dry_run:
        report_header(args.report, [
            ("ids_file", args.ids_file),
            ("ids", len(ids)),
            ("chunk_size", args.chunk_size),
            ("chunks", len(chunks)),
            ("START", start),
            ("FINISH", finish),
            ("outdir", args.outdir),
            ("joint", args.joint),
            ("final", args.final),
            ("max_assets", args.max_assets),
            ("REVIEW", "extract the still-dropped entries from the joint CSV (entries whose "
                       "every row has c26 rca non-empty: awk -F'~' 'NR>1{if($26!=\"\" && "
                       "$26!=\"NULL\") r[$1]=1; else c[$1]=1} END{for(e in r) if(!(e in c)) "
                       "print e}' %s) and check them for edge cases / meaningful use cases "
                       "that need handling; entries with no row at all are in "
                       "no_row_at_all_ids" % args.joint),
            ("CONSIDER", "once sample-set generation is complete, consider "
                         "distribution / representativeness histograms "
                         "(a one-glance data-health view) over joint / final"),
        ])
    # §4.3.1 -- session totals, accumulated over the loop, written once after it
    tot_in = tot_yielded = tot_recovered = tot_malformed = tot_joint = 0
    tot_still, tot_uncovered, tot_errs = [], [], []
    tot_rca = {}
    for i, frm, cnt in chunks:
        csv_path = os.path.join(args.outdir, "chunk_%d.csv" % i)
        err_path = os.path.join(args.outdir, "chunk_%d.err" % i)
        # samples_chunk.sh is header-unaware: offset FROM past the header lines
        sh_frm = frm + nhdr
        if args.dry_run:
            print("chunk_%d  from=%d  count=%d  csv=%s" % (i, sh_frm, cnt, csv_path),
                  file=sys.stderr)
            continue
        rc, secs = run_chunk(args.ids_file, sh_frm, cnt, i == 0, csv_path, err_path)
        rows = sum(1 for _ in open(csv_path, "rb"))
        emit("chunk_%d  from=%d  count=%d  rc=%d  %.1fs  rows=%d  csv=%s" % (
            i, sh_frm, cnt, rc, secs, rows, csv_path), err_path)
        if rc != 0:
            sys.exit("samples_generate.py: chunk_%d failed (rc=%d); see %s" % (i, rc, err_path))

        chunk_ids = ids[frm - 1:frm - 1 + cnt]
        yielded = csv_entries(csv_path)
        drops = dropped(chunk_ids, yielded)
        extra = len(yielded) - (len(chunk_ids) - len(drops))
        emit("chunk_%d  yielded=%d  dropped=%d  yielded_not_in_chunk=%d" % (
            i, len(yielded), len(drops), extra), err_path)

        recovered, still, uncovered = [], [], []
        if not drops:
            emit("chunk_%d  recovery skipped (no drops)" % i, err_path)
        else:
            rrc, rsecs = run_recover(drops, start, finish, csv_path, err_path)
            emit("chunk_%d  recover ids_in=%d  rc=%d  %.1fs" % (
                i, len(drops), rrc, rsecs), err_path)
            if rrc != 0:
                sys.exit("samples_generate.py: chunk_%d recovery failed (rc=%d); see %s"
                         % (i, rrc, err_path))

            usable = csv_usable(csv_path)
            recovered = [d for d in drops if d in usable]
            still = [d for d in drops if d not in usable]
            uncovered = [d for d in drops if d not in csv_entries(csv_path)]
            emit("chunk_%d  recovered=%d  still_dropped=%d  no_row_at_all=%d" % (
                i, len(recovered), len(still), len(uncovered)), err_path)
            for labels in csv_rca(csv_path, still).values():
                for rca in labels:
                    tot_rca[rca] = tot_rca.get(rca, 0) + 1

        # §4.2 -- post-process and append the completed chunk to the joint CSV
        app, bad = append_joint(csv_path, args.joint, i == 0)
        emit("chunk_%d  joint_appended=%d  malformed=%d" % (i, app, bad), err_path)

        # §4.3.1 -- accumulate this chunk into the session totals
        tot_in += cnt
        tot_yielded += len(yielded)
        tot_recovered += len(recovered)
        tot_malformed += bad
        tot_joint += app
        tot_still += still
        tot_uncovered += uncovered
        tot_errs += ["chunk_%d: %s" % (i, e) for e in mysql_errors(err_path)]

    if not args.dry_run:
        # §4.2.6/§4.2.7 -- drop non-usable rows, manage duplicates
        n_final = write_final(args.joint, args.final, args.max_assets)

        # S1, S2 -- a failure leaves the final as write_final wrote it
        failed = ""
        try:
            src_fields = fix_sources(args.final, args.final)
            n_final -= dict(src_fields)["removed_rows"]
        except (OSError, RuntimeError) as e:
            failed = str(e)
            src_fields = [("FAILED", "%s -- sources in %s are NOT corrected; run "
                                     "--fix-sources on it" % (failed, args.final))]

        # §4.3.1 -- one session-totals block, after the loop
        append_report(args.report, "session totals", [
            ("ids_in", tot_in),
            ("yielded_entries", tot_yielded),
            ("recovered_entries", tot_recovered),
            ("still_dropped", len(tot_still)),
            ("no_row_at_all", len(tot_uncovered)),
            ("malformed_rows", tot_malformed),
            ("mysql_errors", len(tot_errs)),
            ("joint_rows", tot_joint),
            ("final_rows", n_final),
        ])
        # still_dropped entries per c26 rca (an entry with several labels counts under each)
        append_report(args.report, "rca breakdown (still_dropped entries)",
                      sorted(tot_rca.items(), key=lambda kv: (-kv[1], kv[0])))
        append_report(args.report, "lists", [
            ("no_row_at_all_ids", ",".join(tot_uncovered)),
        ] + [("mysql_error", e) for e in tot_errs])
        append_report(args.report, "sources, from prod's convert logs", src_fields)
        if failed:
            sys.exit("samples_generate.py: source fix failed, %s has uncorrected sources: %s"
                     % (args.final, failed))


if __name__ == "__main__":
    main()
