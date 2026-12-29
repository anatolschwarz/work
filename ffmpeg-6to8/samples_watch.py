#!/usr/bin/env python3
#######################################################
# Watcher -- a view of a samples_processing.py run over all the pods.
# docs/samples-processing-session.md, section 4, point 7
#
# Runs locally and reads the pods over ssh + kubectl. It only reports: it changes
# nothing on the pods and kills nothing.
#
# For each job and pod: whether samples_processing.py is alive; rows done, failed,
# running and waiting; the time of each running row, marked when over the limit; free
# space in /tmp.
#
#   ./samples_watch.py setZ2 --job convert:ff6 --job convert:ff8 \
#       --pod grav4=1-100 --pod grav3=101-200 --pod amd=201-300
#
#   ./samples_watch.py setZ2 --job compare:ff6_vs_ff8 --pod grav4=1-100 --every 10
#
# "failed" = the row did not complete. A compare that completed with the verdict
# Failure is done, and is counted in "verdicts".
#######################################################
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import threading
import time

BENCH = "/web/content/shared/tmp/qualityTest/TestBench.11"
CSV = "ff8tests/data/samples_final_full_20261216.csv"
SSH_TIMEOUT = 90

# Runs on the pod, from stdin, and prints one JSON line. File names and row numbers
# come from samples_processing.py itself, so they are always the same as the run's.
PROBE = r'''
import argparse, base64, json, os, shutil, subprocess, sys
q = json.loads(base64.b64decode(sys.argv[1]))
os.chdir(q["bench"])
sys.path.insert(0, "ff8tests")
import samples_processing as sp

def opt(argv, name):
    return argv[argv.index(name) + 1] if name in argv[:-1] else ""

ages = dict(ln.split() for ln in subprocess.run(
    ["ps", "-eo", "pid=,etimes="], stdout=subprocess.PIPE,
    universal_newlines=True).stdout.splitlines())
procs = []
for pid in filter(str.isdigit, os.listdir("/proc")):
    try:
        with open("/proc/%s/cmdline" % pid, "rb") as fh:
            argv = fh.read().decode("utf-8", "replace").split("\0")
        cwd = os.readlink("/proc/%s/cwd" % pid)
    except OSError:                             # the process has ended
        continue
    procs.append((argv, cwd, int(ages.get(pid, 0))))

wanted = set(q["rows"])
rows = [(i, r) for i, r in sp.read_rows(q["csv"], 1, max(wanted)) if i in wanted]
out = {"free": shutil.disk_usage("/tmp").free, "jobs": []}
for action, label in q["jobs"]:
    args = argparse.Namespace(action=action, output_folder=q["folder"],
                              prefix=label.replace("_vs_", ","))
    php_action = sp.ACTIONS[action][1]
    alive, active = 0, {}
    for argv, cwd, age in procs:
        def here(name):
            return os.path.realpath(os.path.join(cwd, opt(argv, name))) == \
                os.path.realpath(q["folder"])
        exe = os.path.basename(argv[0])
        if exe.startswith("python") and opt(argv, "--prefix") == args.prefix and any(
                os.path.basename(a) == "samples_processing.py" and b == action
                for a, b in zip(argv, argv[1:])) and here("--output-folder"):
            alive += 1
        elif exe == "php" and opt(argv, "-action") == php_action and here("-outputFolder"):
            if action == "compare" and opt(argv, "-sessionPrefix") == label:
                active[opt(argv, "-sessionName")] = age
            elif action == "convert" and opt(argv, "-sessionPrefix") == args.prefix:
                active[sp.session_name(opt(argv, "-line"))] = age
    job = {"alive": alive, "done": 0, "failed": [], "running": [], "broken": [],
           "waiting": 0, "verdicts": {}}
    for idx, row in rows:
        log = sp.log_path(row, args)
        rep = log[:-len(".log")] + ".rep"
        name = sp.session_name(row)
        if name in active:
            job["running"].append([idx, active[name]])
        elif os.path.exists(rep):
            with open(rep, encoding="utf-8", errors="replace") as fh:
                f = dict(ln.rstrip("\n").split(": ", 1) for ln in fh if ": " in ln)
            if f.get("rc") != "0" or (action == "compare" and f.get("result") == "NONE"):
                job["failed"].append(idx)
            else:
                job["done"] += 1
                if action == "compare":
                    v = f.get("verdict", "?")
                    job["verdicts"][v] = job["verdicts"].get(v, 0) + 1
        elif os.path.exists(log):
            # started, no php: its source is being copied, or the run died
            if alive:
                job["running"].append([idx, None])
            else:
                job["broken"].append(idx)
        else:
            job["waiting"] += 1
    out["jobs"].append(job)
print(json.dumps(out))
'''


def read_env():
    """tools/kaltura-access/kaltura.env, from the nearest parent folder that has it."""
    d = os.path.dirname(os.path.abspath(__file__))
    while True:
        p = os.path.join(d, "tools", "kaltura-access", "kaltura.env")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                return dict(re.findall(r"^(KALTURA_\w+)=(\S+)", fh.read(), re.M))
        if d == "/":
            sys.exit("samples_watch.py: tools/kaltura-access/kaltura.env not found")
        d = os.path.dirname(d)


def parse_rows(text):
    """'1-100,150' -> [1, ..., 100, 150]"""
    rows = []
    for part in text.split(","):
        a, _, b = part.partition("-")
        rows += range(int(a), int(b or a) + 1)
    return rows


def probe(env, pod, rows, args, results):
    """Run PROBE on one pod. The answer, or the error text, goes to results[pod]."""
    q = {"bench": BENCH, "csv": args.csv, "rows": rows, "jobs": args.jobs,
         "folder": "%s/ff8tests/convert/%s" % (BENCH, args.set)}
    remote = "kubectl exec -i --context %s --namespace=%s %s -- python3 -B - %s" % (
        env["KALTURA_EKS_CONTEXT"], env["KALTURA_NAMESPACE"],
        env["KALTURA_POD_" + pod.upper()],
        base64.b64encode(json.dumps(q).encode()).decode())
    cmd = ["ssh", "-p", env["KALTURA_SSH_PORT"], "-l", env["KALTURA_SSH_USER"],
           "-o", "LogLevel=ERROR", "-o", "StrictHostKeyChecking=no",
           "-o", "UserKnownHostsFile=/dev/null", "127.0.0.1", remote]
    try:
        r = subprocess.run(cmd, input=PROBE, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True,
                           timeout=SSH_TIMEOUT)
        results[pod] = json.loads(r.stdout) if r.returncode == 0 else \
            (r.stderr.strip().splitlines() or ["rc=%d" % r.returncode])[-1]
    except subprocess.TimeoutExpired:
        results[pod] = "no answer in %d s" % SSH_TIMEOUT
    except ValueError:
        results[pod] = "unexpected answer: %s" % r.stdout[:200]


def state(job):
    if job["alive"]:
        return "alive"
    if job["running"]:
        return "DRIVER DEAD, rows still running"
    if job["waiting"] or job["broken"]:
        started = job["done"] or job["failed"] or job["broken"]
        return "NOT RUNNING, rows left" if started else "not started"
    return "finished"


def show(args, results):
    print("%s  %s" % (args.set, time.strftime("%Y-%m-%d %H:%M:%S")))
    for n, (action, label) in enumerate(args.jobs):
        print("\n%s %s" % (action, label))
        for pod, text, _ in args.pods:
            res = results[pod]
            if isinstance(res, str):
                print("  %-6s rows %s  NOT REACHED: %s" % (pod, text, res))
                continue
            job = res["jobs"][n]
            print("  %-6s rows %s  %s  done %d  failed %d  running %d  waiting %d"
                  "  /tmp free %d GB" % (
                      pod, text, state(job), job["done"], len(job["failed"]),
                      len(job["running"]), job["waiting"], res["free"] >> 30))
            if job["verdicts"]:
                print("         verdicts: %s" % ", ".join(
                    "%s %d" % kv for kv in sorted(job["verdicts"].items())))
            if job["failed"]:
                print("         failed: %s" % ", ".join(map(str, job["failed"])))
            if job["broken"]:
                print("         started, never ended: %s" % ", ".join(
                    map(str, job["broken"])))
            if job["running"]:
                print("         running: %s" % ", ".join(
                    "%d (no php yet)" % i if age is None else "%d (%d min%s)" % (
                        i, age // 60,
                        ", OVER LIMIT" if age > args.limit * 60 else "")
                    for i, age in sorted(job["running"],
                                         key=lambda x: -(x[1] or 0))))
    sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("set", help="the set's folder name, e.g. setZ2")
    ap.add_argument("--job", action="append", required=True,
                    help="convert:<prefix>, compare:<prefix> or "
                         "compare:<prefix1>_vs_<prefix2>. Can be repeated")
    ap.add_argument("--pod", action="append", required=True,
                    help="<grav4|grav3|amd>=<rows>, e.g. grav4=1-100,150. "
                         "Can be repeated")
    ap.add_argument("--csv", default=CSV, help="default: %(default)s")
    ap.add_argument("--limit", type=int, default=60,
                    help="minutes; a running row over it is marked. Default: 60")
    ap.add_argument("--every", type=int, default=0,
                    help="minutes; repeat the report. Default: one report")
    args = ap.parse_args()

    env = read_env()
    args.jobs, args.pods = [], []
    for j in args.job:
        action, _, label = j.partition(":")
        if action not in ("convert", "compare") or not label:
            sys.exit("samples_watch.py: bad --job %s" % j)
        args.jobs.append((action, label))
    for p in args.pod:
        pod, _, text = p.partition("=")
        if "KALTURA_POD_" + pod.upper() not in env:
            sys.exit("samples_watch.py: unknown pod in --pod %s" % p)
        try:
            args.pods.append((pod, text, parse_rows(text)))
        except ValueError:
            sys.exit("samples_watch.py: bad rows in --pod %s" % p)

    while True:
        results = {}
        ts = [threading.Thread(target=probe, args=(env, pod, rows, args, results))
              for pod, _, rows in args.pods]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        show(args, results)
        if not args.every:
            return
        time.sleep(args.every * 60)
        print()


if __name__ == "__main__":
    main()
