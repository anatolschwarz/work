#!/usr/bin/env python3
#######################################################
# V2 stage 3 -- chunk loop
#   docs/sample-extract-design-v2.md  §4.1, §4.2, §4.3, §4.4
#
# Drives samples_chunk.sh (bj route) and samples_recover.sh (asset route) over
# the driver's ids file, one chunk at a time. Calls the bash scripts; never
# mysql directly.
#
# §4.1.1 -- read the ids file in slices of N (N=1000 default).
# §4.1.2 -- the bj route needs no id list: samples_chunk.sh slices the ids file
#           itself from FROM/COUNT and does its own quoting. The comma list is
#           built only for samples_recover.sh, which takes it UNQUOTED as $1
#           and quotes it internally.
# §4.1.3 -- run samples_chunk.sh per chunk: stdout -> chunk_<i>.csv,
#           stderr -> chunk_<i>.err, 'hdr' on chunk 0 only. DB_SRV/DB_USR/DB_PSW
#           are read from the environment by the bash script, so the env is
#           inherited as-is.
# §4.1.4 -- c1 of the chunk CSV is the entry id (samples_chunk.sh selects e.id
#           first; the header row's c1 is the literal 'entry'). Collect c1 into a
#           set, subtract from the slice -> dropped ids, in slice order.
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
# The per-chunk csv/err files are TRANSIENT -- once the joint CSV and joint
# report are final they carry nothing that is not already in them, so --outdir
# defaults to /tmp.
#
#   python3 samples_generate.py entries.ids
#   python3 samples_generate.py entries.ids --chunk-size 10000 --outdir /tmp/smp
#######################################################
import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CHUNK_SH = os.path.join(HERE, "samples_chunk.sh")
RECOVER_SH = os.path.join(HERE, "samples_recover.sh")


def read_ids(path):
    """Entry ids, one per line. Blank lines dropped, order preserved."""
    with open(path) as fh:
        return [ln.strip() for ln in fh if ln.strip()]


def slices(n_ids, size):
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
    if start or finish:
        cmd += [start or "2026-09-06", finish or "2026-09-11"]
    t0 = time.time()
    with open(csv_path, "ab") as out, open(err_path, "ab") as err:
        rc = subprocess.call(cmd, stdout=out, stderr=err)
    return rc, time.time() - t0


def csv_entries(csv_path):
    """Entry ids (c1) present in a chunk CSV. Header row and blank lines skipped."""
    seen = set()
    with open(csv_path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            eid = ln.split("\t", 1)[0].strip()
            if eid and eid != "entry":
                seen.add(eid)
    return seen


def dropped(slice_ids, yielded):
    """Slice ids absent from the chunk CSV, in slice order."""
    return [i for i in slice_ids if i not in yielded]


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids_file")
    ap.add_argument("--chunk-size", type=int, default=1000)
    ap.add_argument("--outdir", default="/tmp",
                    help="where chunk_<i>.csv/.err are written (transient; default /tmp)")
    ap.add_argument("--start", default="",
                    help="recovery START ($2); default = samples_recover.sh's own")
    ap.add_argument("--finish", default="",
                    help="recovery FINISH ($3); default = samples_recover.sh's own")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the plan; run nothing")
    args = ap.parse_args()

    if args.chunk_size < 1:
        sys.exit("samples_generate.py: --chunk-size must be >= 1")

    os.makedirs(args.outdir, exist_ok=True)
    if not os.access(args.outdir, os.W_OK):
        sys.exit("samples_generate.py: outdir not writable: %s" % args.outdir)

    ids = read_ids(args.ids_file)
    if not ids:
        sys.exit("samples_generate.py: no ids in %s" % args.ids_file)

    chunks = slices(len(ids), args.chunk_size)
    print("ids_file=%s  ids=%d  chunk_size=%d  chunks=%d  outdir=%s"
          % (args.ids_file, len(ids), args.chunk_size, len(chunks), args.outdir),
          file=sys.stderr)
    for i, frm, cnt in chunks:
        csv_path = os.path.join(args.outdir, "chunk_%d.csv" % i)
        err_path = os.path.join(args.outdir, "chunk_%d.err" % i)
        if args.dry_run:
            print("chunk_%d  from=%d  count=%d  csv=%s" % (i, frm, cnt, csv_path),
                  file=sys.stderr)
            continue
        rc, secs = run_chunk(args.ids_file, frm, cnt, i == 0, csv_path, err_path)
        rows = sum(1 for _ in open(csv_path, "rb"))
        print("chunk_%d  from=%d  count=%d  rc=%d  %.1fs  rows=%d  csv=%s" % (
            i, frm, cnt, rc, secs, rows, csv_path), file=sys.stderr)
        if rc != 0:
            sys.exit("samples_generate.py: chunk_%d failed (rc=%d); see %s" % (i, rc, err_path))

        slice_ids = ids[frm - 1:frm - 1 + cnt]
        yielded = csv_entries(csv_path)
        drops = dropped(slice_ids, yielded)
        extra = len(yielded) - (len(slice_ids) - len(drops))
        print("chunk_%d  yielded=%d  dropped=%d  yielded_not_in_slice=%d" % (
            i, len(yielded), len(drops), extra), file=sys.stderr)

        if not drops:
            print("chunk_%d  recovery skipped (no drops)" % i, file=sys.stderr)
            continue
        rrc, rsecs = run_recover(drops, args.start, args.finish, csv_path, err_path)
        print("chunk_%d  recover ids_in=%d  rc=%d  %.1fs" % (
            i, len(drops), rrc, rsecs), file=sys.stderr)
        if rrc != 0:
            sys.exit("samples_generate.py: chunk_%d recovery failed (rc=%d); see %s"
                     % (i, rrc, err_path))

        usable = csv_usable(csv_path)
        recovered = [d for d in drops if d in usable]
        still = [d for d in drops if d not in usable]
        uncovered = [d for d in drops if d not in csv_entries(csv_path)]
        print("chunk_%d  recovered=%d  still_dropped=%d  no_row_at_all=%d" % (
            i, len(recovered), len(still), len(uncovered)), file=sys.stderr)


if __name__ == "__main__":
    main()
