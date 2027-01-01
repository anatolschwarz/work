#!/usr/bin/env python3
#######################################################
# Sample processing -- docs/sample-processing-design.md  §2, §3
#
# Python driver over test_ffmpeg8.php. Actions: `convert` (§3.1), `compare`
# (§3.2).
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
#
# §3.2 compare -- one prefix: prod asset vs that rendition; two comma-separated
# prefixes: rendition vs rendition.
#
#   python3 samples_processing.py compare samples_final.csv --from 1 --to 10 \
#       --renditions-folder ff8tests/convert/setY --prefix ff6,ff8 \
#       --output-folder /tmp/setY_compare
#######################################################
import argparse
import os
import queue
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time

DELIM = "~"
COL_ENTRY = 1
COL_SRC_PATH = 5
COL_ASSET = 6
COL_ASSET_PATH = 7

PHP_SCRIPT = "ff8tests/test_ffmpeg8.php"

# §2.1.6 -- fixed for the convert action
CONVERT_FIXED = ["-kdl", "2", "-vmaf", "0",
                 "-concurrent", "90", "-minConcurrent", "90", "-shared", "1"]

# §2.2.6 -- fixed for the compare action
COMPARE_FIXED = ["-vmaf", "1", "-samplesCount", "15"]

# §2.2.10 -- the harness's final line; compareFiles logs its own RESULT: before it
RESULT_RE = re.compile(r"\[runCompare\].*?(RESULT:(?:Success|Failure)!!!.*)")

# §2.2.12 -- the harness's own mark for: 1st used less CPU, by more than 10%,
# with both above 30 s
CPU_1ST_RE = re.compile(r"CPU:1st\+,")

# §2.2.12 -- a VMAF score graded ERR: the measurement itself is not usable
VMAF_ERR_RE = re.compile(r"VMAF:\w+\([^)]*:ERR")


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


def label(args):
    """§2.2.9 -- <prefix>, or <prefix1>_vs_<prefix2>."""
    return args.prefix.replace(",", "_vs_")


def session_name(row):
    """<c1>_<c6>."""
    f = row.split(DELIM)
    return "%s_%s" % (f[COL_ENTRY - 1], f[COL_ASSET - 1])


def asset_ext(row):
    """The extension of prod's output (c7), with the dot; '' when it has none.

    Our output gets the same extension. ffprobe reports 'matroska,webm' for both
    containers, and the media parser picks one by the file extension. Without it
    our VP8 output reads as matroska and prod's as webm: a false failure.

    test_ffmpeg8.php names the output, in assetExtension(). The rule here must stay
    the same as there, or the compare does not find the file."""
    m = re.search(r"\.[0-9a-zA-Z]{1,5}$", os.path.basename(row.split(DELIM)[COL_ASSET_PATH - 1]))
    return m.group(0) if m else ""


def log_path(row, args):
    """§2.1.10 -- <output folder>/<prefix>_<c1>_<c6><ext>.conv.log.
    §2.2.9 -- <output folder>/compare_<label>_<c1>_<c6>.log."""
    if args.action == "compare":
        name = "compare_%s_%s.log" % (label(args), session_name(row))
        return os.path.join(args.output_folder, name)
    # the harness reads the CPU from <output file>.conv.log, so the log name has the
    # output's extension too
    name = "%s%s.conv.log" % (session_name(row), asset_ext(row))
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


def rewrite_path(path):
    """§2.2.4 -- compare only; convert passes the row verbatim."""
    path = path.replace("//", "/")
    if path.startswith("/web/"):
        path = "/nvp1-kalt-ovp-content/" + path[len("/web/"):]
    return path


def compare_cmd(row, args):
    """§3.2.3 -- the compare php command line, built here and nowhere else."""
    f = row.split(DELIM)
    # the names that the convert gave. Outputs from before the extension was added
    # (setZ, setZ1) are not found
    rends = [os.path.join(args.renditions_folder,
                          "%s_%s%s" % (p, session_name(row), asset_ext(row)))
             for p in args.prefix.split(",")]
    if len(rends) == 1:
        rends.insert(0, rewrite_path(f[COL_ASSET_PATH - 1]))
    return ["php", PHP_SCRIPT, "-action", "compareRenditions"] + COMPARE_FIXED + [
        "-ffmpegBin", args.ffmpeg_bin,
        "-ffprobeBin", args.ffprobe_bin,
        "-tmpFolder", args.tmp_folder,
        "-outputFolder", args.output_folder,
        "-sessionPrefix", label(args),
        "-sessionName", session_name(row),
        "-source", rewrite_path(f[COL_SRC_PATH - 1]),
        "-file", rends[0],
        "-file2", rends[1],
    ]


# action -> (command builder, php action, fixed values)
ACTIONS = {
    "convert": (convert_cmd, "convert", CONVERT_FIXED),
    "compare": (compare_cmd, "compareRenditions", COMPARE_FIXED),
}


def session_params(action, rows, args):
    """§3.1.5 -- the named values, plus what the action fixes."""
    _, php_action, fixed = ACTIONS[action]
    extra = []
    if action == "compare":
        extra = [("renditions", args.renditions_folder)]
    return [
        ("action", action),
        ("csv_file", args.csv_file),
        ("range", "%d..%s" % (args.frm, args.to if args.to else "end")),
        ("rows", len(rows)),
        ("output_folder", args.output_folder),
    ] + extra + [
        ("prefix", args.prefix),
        ("ffmpeg_bin", args.ffmpeg_bin),
        ("ffprobe_bin", args.ffprobe_bin),
        ("tmp_folder", args.tmp_folder),
        ("concurrency", args.concurrency),
        ("session_report", args.session_report),
        ("cwd", os.getcwd()),
        ("php", " ".join(["php", PHP_SCRIPT, "-action", php_action] + fixed)),
    ]


def approve(params):
    """§3.1.5 -- present and require approval. True when the user confirms."""
    for k, v in params:
        print("%-14s %s" % (k + ":", v), file=sys.stderr)
    sys.stderr.write("proceed? (y/n): ")
    sys.stderr.flush()
    return sys.stdin.readline().strip() == "y"


def read_result(lp):
    """§3.2.4 -- the harness's final RESULT: line, or None."""
    result = None
    with open(lp, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            mt = RESULT_RE.search(ln)
            if mt:
                result = mt.group(1).strip()
    return result


def verdict(result, prefix):
    """§2.2.12 -- (Success|Failure|NONE, reasons). Failure when the harness says
    so, when a VMAF score is graded ERR or, rendition vs rendition only, when
    the 2nd used more CPU."""
    if not result:
        return "NONE", []
    head = result.split(";PSNR:", 1)[0]
    reasons = re.findall(r"diff<(\w+):", head)
    for tag in ("PSNR", "VMAF", "SourceCompare"):
        if tag + ":BAD" in result:
            reasons.append(tag)
    ours = []
    if VMAF_ERR_RE.search(result):
        ours.append("VMAF_ERR")
    if "," in prefix and CPU_1ST_RE.search(result):
        ours.append("CPU")
    if result.startswith("RESULT:Success") and not ours:
        return "Success", []
    return "Failure", reasons + ours


def is_fragmented(head):
    """True when the first bytes of a file are of a fragmented MP4: 'mvex' inside
    'moov', or a 'moof' box. ffprobe's format name and the brand code are the same
    for a normal MP4. A box is: size (4 bytes), type (4 bytes), content."""
    def boxes(pos, end):
        while pos + 8 <= end:
            size, kind = struct.unpack(">I4s", head[pos:pos + 8])
            hdr = 8
            if size == 1 and pos + 16 <= end:       # 64-bit size
                size, hdr = struct.unpack(">Q", head[pos + 8:pos + 16])[0], 16
            yield kind, pos + hdr, min(pos + size, end)
            if size < hdr:                          # to the end of the file, or broken
                return
            pos += size

    for kind, start, end in boxes(0, len(head)):
        if kind == b"moof":
            return True
        if kind == b"moov" and any(k == b"mvex" for k, _, _ in boxes(start, end)):
            return True
    return False


def aws(*args):
    """An aws command on the media buckets. Raises RuntimeError when it fails."""
    r = subprocess.run(["aws", "--profile", "buckets"] + list(args),
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.PIPE)
    if r.returncode != 0:
        raise RuntimeError("aws %s: %s" % (
            " ".join(args), r.stderr.decode("utf-8", "replace").strip()))


def fetch_fragmented(src, folder):
    """H10 (docs/ff6to8-issues-and-actions.md) -- a local copy of a fragmented MP4 source, or
    None for any other source.

    ffmpeg goes through all the fragments, one S3 request each, every time it opens
    such a file: up to 2 minutes. VMAF opens the source about 14 times per sample, so
    one row took hours. From a local copy it takes minutes."""
    bucket, key = src.lstrip("/").split("/", 1)
    head = os.path.join(folder, "head")
    aws("s3api", "get-object", "--bucket", bucket, "--key", key,
        "--range", "bytes=0-1048575", head)
    with open(head, "rb") as fh:
        if not is_fragmented(fh.read()):
            return None
    # the same file name: the harness reads the container by the extension
    local = os.path.join(folder, os.path.basename(src))
    aws("s3", "cp", "--only-show-errors", "s3://%s/%s" % (bucket, key), local)
    return local


def run_row(idx, row, args):
    """One php process for one row. stdout+stderr to the row's log. Returns the
    per-row metrics of §3.1.7."""
    lp = log_path(row, args)
    cmd = ACTIONS[args.action][0](row, args)
    t0 = time.time()
    folder, copied = None, ""
    try:
        with open(lp, "wb") as log:
            if args.action == "compare":
                os.makedirs(args.tmp_folder, exist_ok=True)
                folder = tempfile.mkdtemp(prefix="src_", dir=args.tmp_folder)
                i = cmd.index("-source") + 1
                try:
                    local = fetch_fragmented(cmd[i], folder)
                except (OSError, RuntimeError) as e:
                    # the row fails, the run goes on
                    log.write(("source copy failed: %s\n" % e).encode())
                    cmd, local = ["false"], None
                if local:
                    copied, cmd[i] = "%d MB, %.1f s" % (
                        os.path.getsize(local) >> 20, time.time() - t0), local
            p = subprocess.Popen(cmd, stdout=log,
                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
            _, status, ru = os.wait4(p.pid, 0)
            p.returncode = status
    finally:
        if folder:
            shutil.rmtree(folder, ignore_errors=True)
    result = read_result(lp) if args.action == "compare" else None
    return {
        "idx": idx,
        "row": row,
        "log": lp,
        "rc": status,
        "result": result,
        "copied": copied,
        # §2.2.11 -- compare: no final RESULT: line is an error too
        "err": status != 0 or (args.action == "compare" and result is None),
        "elapsed": time.time() - t0,
        "cpu_user": ru.ru_utime,
        "cpu_sys": ru.ru_stime,
        "maxrss": ru.ru_maxrss,
    }


def write_row_report(m, args):
    """§3.1.7 -- the per-row report, beside the row's log. On error it also
    carries the CSV row, so the log and the row are both reachable (R10)."""
    rp = m["log"][:-len(".log")] + ".rep"
    with open(rp, "w", encoding="utf-8") as fh:
        fh.write("csv_file: %s\n" % args.csv_file)
        fh.write("csv_index: %d\n" % m["idx"])
        fh.write("log: %s\n" % m["log"])
        fh.write("rc: %d\n" % m["rc"])
        fh.write("elapsed: %.1f\n" % m["elapsed"])
        fh.write("cpu_user: %.1f\n" % m["cpu_user"])
        fh.write("cpu_sys: %.1f\n" % m["cpu_sys"])
        fh.write("maxrss_kb: %d\n" % m["maxrss"])
        if m["copied"]:
            fh.write("source_copied: %s\n" % m["copied"])
        if args.action == "compare":
            fh.write("result: %s\n" % (m["result"] or "NONE"))
            v, reasons = verdict(m["result"], args.prefix)
            fh.write("verdict: %s\n" % v)
            fh.write("reasons: %s\n" % ", ".join(reasons))
        if m["err"]:
            fh.write("csv_row: %s\n" % m["row"])
    return rp


def write_session_report(path, params, metrics, secs):
    """§3.1.7 -- the brief aggregate; one line per row, the failures named."""
    fail = [m for m in metrics if m["err"]]
    compare = dict(params)["action"] == "compare"
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("== samples_processing.py\n")
        fh.write(time.strftime("%a %b %d %I:%M:%S %p %Z %Y") + "\n")
        for k, v in params:
            fh.write("%s: %s\n" % (k, v))
        fh.write("elapsed: %.1f\n" % secs)
        fh.write("rows_run: %d\n" % len(metrics))
        fh.write("rows_failed: %d\n" % len(fail))
        if compare:
            vs = {m["idx"]: verdict(m["result"], dict(params)["prefix"])
                  for m in metrics}
            for r in ("Success", "Failure"):
                fh.write("verdict_%s: %d\n" % (r.lower(), sum(
                    1 for v, _ in vs.values() if v == r)))
        fh.write("\n")
        for m in sorted(metrics, key=lambda x: x["idx"]):
            fh.write("%d\trc=%d\t%.1fs\tcpu=%.1f/%.1f\t%s%s\n" % (
                m["idx"], m["rc"], m["elapsed"], m["cpu_user"], m["cpu_sys"],
                m["log"], "\t%s\t%s\t%s" % (
                    vs[m["idx"]][0], ", ".join(vs[m["idx"]][1]),
                    m["result"] or "NONE") if compare else ""))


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
    ap.add_argument("action", choices=sorted(ACTIONS))
    ap.add_argument("csv_file")
    ap.add_argument("--from", dest="frm", type=int, default=1,
                    help="first row, 1-based, header excluded")
    ap.add_argument("--to", type=int, default=0, help="last row; 0 = to the end")
    ap.add_argument("--output-folder", required=True)
    ap.add_argument("--renditions-folder", default="",
                    help="compare: where the renditions are; default: --output-folder")
    ap.add_argument("--prefix", default="",
                    help="compare: one prefix, or two comma-separated")
    ap.add_argument("--ffmpeg-bin", required=True)
    ap.add_argument("--ffprobe-bin", required=True)
    ap.add_argument("--tmp-folder", required=True)
    ap.add_argument("--concurrency", type=int, default=1,
                    help="worker pool size (§2.1.8)")
    ap.add_argument("--session-report", default="",
                    help="default: <output-folder>/<prefix>_samples_<action>.rep")
    args = ap.parse_args()
    if args.action == "compare":
        ps = args.prefix.split(",")
        if len(ps) > 2 or not all(ps):
            sys.exit("samples_processing.py: compare needs one or two prefixes")
        if not args.renditions_folder:
            args.renditions_folder = args.output_folder
    if not args.session_report:
        name = "samples_%s.rep" % args.action
        if args.prefix:
            name = "%s_%s" % (label(args), name)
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
        sum(1 for m in metrics if m["err"])), file=sys.stderr)


if __name__ == "__main__":
    main()
