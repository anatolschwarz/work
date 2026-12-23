#!/usr/bin/env python3
#######################################################
# Sample processing -- docs/sample-processing-design.md  §2.1, §3.1
#
# Python driver over test_ffmpeg8.php. Action `convert` only (§3.1.1); the
# dispatch is there for the actions that follow.
#
# §3.1.2 -- CLI: CSV file, index range, output folder, session prefix, ffmpeg
#           binary, ffprobe binary, tmp folder, concurrency.
# §3.1.3 -- rows of the index range, 1-based, header row excluded.
# §3.1.4 -- the php command line is built in one function.
# §3.1.5 -- session parameters presented, approval required before any row runs.
# §3.1.6 -- worker pool of N; one php process per row, stdout+stderr to the log.
# §3.1.7 -- per-row report and error data gathering; session report at the end.
#
# Run from TestBench.11/ -- `ff8tests/test_ffmpeg8.php` and the harness files it
# includes by bare name are resolved by cwd.
#
#   python3 samples_processing.py convert samples_final.csv --from 1 --to 10 \
#       --output-folder ff8tests/convert/setY --prefix ff8
#######################################################
import argparse
import os
import queue
import subprocess
import sys
import threading
import time

DELIM = "~"
COL_ENTRY = 1
COL_ASSET = 6

PHP_SCRIPT = "ff8tests/test_ffmpeg8.php"

# §2.1.6 -- fixed for the convert action
CONVERT_FIXED = ["-kdl", "2", "-vmaf", "0",
                 "-concurrent", "90", "-minConcurrent", "90", "-shared", "1"]


def read_rows(path, frm, to):
    """§3.1.3 -- (index, row) for the 1-based inclusive range, header excluded."""
    rows, idx = [], 0
    with open(path, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            row = ln.rstrip("\n").rstrip("\r")
            if not row:
                continue
            if row.split(DELIM, 1)[0] == "entry":
                continue
            idx += 1
            if idx < frm:
                continue
            if to and idx > to:
                break
            rows.append((idx, row))
    return rows


def log_path(row, args):
    """§2.1.10 -- <output folder>/<prefix>_<c1>_<c6>.conv.log."""
    f = row.split(DELIM)
    name = "%s_%s.conv.log" % (f[COL_ENTRY - 1], f[COL_ASSET - 1])
    if args.prefix:
        name = "%s_%s" % (args.prefix, name)
    return os.path.join(args.output_folder, name)


def convert_cmd(row, args):
    """§3.1.4 -- the convert php command line, built here and nowhere else."""
    return ["php", PHP_SCRIPT, "-action", "convert"] + CONVERT_FIXED + [
        "-ffmpegBin", args.ffmpeg_bin,
        "-ffprobeBin", args.ffprobe_bin,
        "-tmpFolder", args.tmp_folder,
        "-outputFolder", args.output_folder,
        "-sessionPrefix", args.prefix,
        "-line", row,
    ]


def session_params(action, rows, args):
    """§3.1.5 -- the named values, plus what the action fixes."""
    return [
        ("action", action),
        ("csv_file", args.csv_file),
        ("range", "%d..%s" % (args.frm, args.to if args.to else "end")),
        ("rows", len(rows)),
        ("output_folder", args.output_folder),
        ("prefix", args.prefix),
        ("ffmpeg_bin", args.ffmpeg_bin),
        ("ffprobe_bin", args.ffprobe_bin),
        ("tmp_folder", args.tmp_folder),
        ("concurrency", args.concurrency),
        ("session_report", args.session_report),
        ("cwd", os.getcwd()),
        ("php", " ".join(["php", PHP_SCRIPT, "-action", action] + CONVERT_FIXED)),
    ]


def approve(params):
    """§3.1.5 -- present and require approval. True when the user confirms."""
    for k, v in params:
        print("%-14s %s" % (k + ":", v), file=sys.stderr)
    sys.stderr.write("proceed? (y/n): ")
    sys.stderr.flush()
    return sys.stdin.readline().strip() == "y"


def run_row(idx, row, args):
    """One php process for one row. stdout+stderr to the row's log. Returns the
    per-row metrics of §3.1.7."""
    lp = log_path(row, args)
    t0 = time.time()
    with open(lp, "wb") as log:
        p = subprocess.Popen(convert_cmd(row, args), stdout=log,
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        _, status, ru = os.wait4(p.pid, 0)
        p.returncode = status
    return {
        "idx": idx,
        "row": row,
        "log": lp,
        "rc": status,
        "elapsed": time.time() - t0,
        "cpu_user": ru.ru_utime,
        "cpu_sys": ru.ru_stime,
        "maxrss": ru.ru_maxrss,
    }


def write_row_report(m, args):
    """§3.1.7 -- the per-row report, beside the row's log. On error it also
    carries the CSV row, so the log and the row are both reachable (R10)."""
    rp = m["log"][:-len(".conv.log")] + ".conv.rep"
    with open(rp, "w", encoding="utf-8") as fh:
        fh.write("csv_file: %s\n" % args.csv_file)
        fh.write("csv_index: %d\n" % m["idx"])
        fh.write("log: %s\n" % m["log"])
        fh.write("rc: %d\n" % m["rc"])
        fh.write("elapsed: %.1f\n" % m["elapsed"])
        fh.write("cpu_user: %.1f\n" % m["cpu_user"])
        fh.write("cpu_sys: %.1f\n" % m["cpu_sys"])
        fh.write("maxrss_kb: %d\n" % m["maxrss"])
        if m["rc"] != 0:
            fh.write("csv_row: %s\n" % m["row"])
    return rp


def write_session_report(path, params, metrics, secs):
    """§3.1.7 -- the brief aggregate; one line per row, the failures named."""
    fail = [m for m in metrics if m["rc"] != 0]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("== samples_processing.py\n")
        fh.write(time.strftime("%a %b %d %I:%M:%S %p %Z %Y") + "\n")
        for k, v in params:
            fh.write("%s: %s\n" % (k, v))
        fh.write("elapsed: %.1f\n" % secs)
        fh.write("rows_run: %d\n" % len(metrics))
        fh.write("rows_failed: %d\n" % len(fail))
        fh.write("\n")
        for m in sorted(metrics, key=lambda x: x["idx"]):
            fh.write("%d\trc=%d\t%.1fs\tcpu=%.1f/%.1f\t%s\n" % (
                m["idx"], m["rc"], m["elapsed"], m["cpu_user"], m["cpu_sys"],
                m["log"]))


def pool(rows, args):
    """§3.1.6 -- N workers, each taking the next unclaimed row."""
    q = queue.Queue()
    for idx, row in rows:
        q.put((idx, row))
    metrics, lock = [], threading.Lock()

    def worker():
        while True:
            try:
                idx, row = q.get_nowait()
            except queue.Empty:
                return
            m = run_row(idx, row, args)
            rp = write_row_report(m, args)
            with lock:
                metrics.append(m)
                print("row %d  rc=%d  %.1fs  %s" % (
                    idx, m["rc"], m["elapsed"], rp), file=sys.stderr)

    ts = [threading.Thread(target=worker) for _ in range(args.concurrency)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return metrics


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["convert"])
    ap.add_argument("csv_file")
    ap.add_argument("--from", dest="frm", type=int, default=1,
                    help="first row, 1-based, header excluded")
    ap.add_argument("--to", type=int, default=0, help="last row; 0 = to the end")
    ap.add_argument("--output-folder", required=True)
    ap.add_argument("--prefix", default="")
    ap.add_argument("--ffmpeg-bin", required=True)
    ap.add_argument("--ffprobe-bin", required=True)
    ap.add_argument("--tmp-folder", required=True)
    ap.add_argument("--concurrency", type=int, default=1,
                    help="worker pool size (§2.1.8)")
    ap.add_argument("--session-report", default="",
                    help="default: <output-folder>/<prefix>_samples_<action>.rep")
    args = ap.parse_args()
    if not args.session_report:
        name = "samples_%s.rep" % args.action
        if args.prefix:
            name = "%s_%s" % (args.prefix, name)
        args.session_report = os.path.join(args.output_folder, name)

    if args.frm < 1:
        sys.exit("samples_processing.py: --from must be >= 1")
    if args.to and args.to < args.frm:
        sys.exit("samples_processing.py: --to must be >= --from")
    if args.concurrency < 1:
        sys.exit("samples_processing.py: --concurrency must be >= 1")

    rows = read_rows(args.csv_file, args.frm, args.to)
    if not rows:
        sys.exit("samples_processing.py: no rows in %s for %d..%s"
                 % (args.csv_file, args.frm, args.to if args.to else "end"))

    params = session_params(args.action, rows, args)
    if not approve(params):
        sys.exit("samples_processing.py: not approved")

    t0 = time.time()
    metrics = pool(rows, args)
    write_session_report(args.session_report, params, metrics, time.time() - t0)
    print("session_report=%s  rows=%d  failed=%d" % (
        args.session_report, len(metrics),
        sum(1 for m in metrics if m["rc"] != 0)), file=sys.stderr)


if __name__ == "__main__":
    main()
