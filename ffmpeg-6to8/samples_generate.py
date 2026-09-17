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
# §4.2.6 -- manage duplicates over the finished joint CSV -> --final.
#
# §4.3.1 -- one report block per chunk, appended to the single joint report.
#           Anomaly counts are absent: §4.3.2 is undefined.
#
# The per-chunk csv/err files are TRANSIENT -- once the joint CSV and joint
# report are final they carry nothing that is not already in them, so --outdir
# defaults to /tmp.
#
#   python3 samples_generate.py entries.ids
#   python3 samples_generate.py entries.ids --chunk-size 10000 --outdir /tmp/smp
#######################################################
import argparse
import os
import random
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CHUNK_SH = os.path.join(HERE, "samples_chunk.sh")
RECOVER_SH = os.path.join(HERE, "samples_recover.sh")

OUT_DELIM = "~"                 # §4.2.2
COL_ASSET = 6                   # §4.2.6
COL_ROOT_RAW = 23               # §4.2.4
COL_REPL_RAW = 24               # §4.2.5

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
    """§4.3.1 -- the run block, written once before the chunk blocks."""
    with open(rep_path, "a", encoding="utf-8") as fh:
        fh.write("== samples_generate.py -- V2 chunk loop\n")
        fh.write(time.strftime("%a %b %d %I:%M:%S %p %Z %Y") + "\n")
        for k, v in fields:
            fh.write("%s: %s\n" % (k, v))
        fh.write("\n")


def append_report(rep_path, i, fields):
    """§4.3.1 -- one block per chunk, appended to the single joint report."""
    with open(rep_path, "a", encoding="utf-8") as fh:
        fh.write("== chunk_%d\n" % i)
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
    Header written only when write_header. Returns the rows appended."""
    appended = 0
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
            dst.write(OUT_DELIM.join(post_process(f)) + "\n")
            appended += 1
    return appended


def write_final(joint_path, final_path, max_assets):
    """§4.2.6 -- collapse duplicate asset ids (c6) to one random row, then keep up
    to max_assets random assets per entry (c1)."""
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

    with open(final_path, "w", encoding="utf-8") as dst:
        if header:
            dst.write(header + "\n")
        for entry, asset in order:
            if asset not in keep[entry]:
                continue
            dst.write(random.choice(by_asset[(entry, asset)]) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids_file")
    ap.add_argument("--chunk-size", type=int, default=1000)
    ap.add_argument("--outdir", default="/tmp",
                    help="where chunk_<i>.csv/.err are written (transient; default /tmp)")
    ap.add_argument("--joint", default="samples_joint.csv",
                    help="joint CSV, post-processed, '%s'-delimited" % OUT_DELIM)
    ap.add_argument("--final", default="samples_final.csv",
                    help="final CSV after duplicate management (§4.2.6)")
    ap.add_argument("--report", default="samples_joint.rep",
                    help="joint report, one block appended per chunk (§4.3.1)")
    ap.add_argument("--max-assets", type=int, default=2,
                    help="max assets kept per entry; 0 = no cap")
    ap.add_argument("--start", default="",
                    help="recovery START ($2); overrides the ids file header")
    ap.add_argument("--finish", default="",
                    help="recovery FINISH ($3); overrides the ids file header")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the plan; run nothing")
    args = ap.parse_args()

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
        ])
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

        recovered, still = [], []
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

        # §4.2 -- post-process and append the completed chunk to the joint CSV
        app = append_joint(csv_path, args.joint, i == 0)
        emit("chunk_%d  joint_appended=%d" % (i, app), err_path)

        # §4.3.1 -- append this chunk's block to the joint report
        errs = mysql_errors(err_path)
        append_report(args.report, i, [
            ("ids_in", cnt),
            ("yielded_entries", len(yielded)),
            ("recovered_entries", len(recovered)),
            ("still_dropped", len(still)),
            ("still_dropped_ids", ",".join(still)),
            ("mysql_errors", len(errs)),
        ] + [("mysql_error", e) for e in errs])

    # §4.2.6 -- manage duplicates over the finished joint CSV
    if not args.dry_run:
        write_final(args.joint, args.final, args.max_assets)


if __name__ == "__main__":
    main()
