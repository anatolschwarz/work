#!/usr/bin/env python3
"""Relative A/V timing difference between two media files, seek-free.

Both files are decoded in ONE full pass each (no per-window -ss), so every
window shares the file's own origin and there is no frame-phase/seek artifact.

Two signals per file:
  * audio: mono waveform at --sr
  * video: per-frame motion activity (mean abs diff of consecutive downscaled
    grayscale frames) on a fixed fps grid starting at the file origin

Each signal pair is cross-correlated per window with parabolic peak
interpolation (sub-sample / sub-frame).

Sign convention: positive = B is LATER than A.

  audio_off_ms  - how much later B's audio is than A's
  video_off_ms  - how much later B's video is than A's
  av_rel_ms     = audio_off - video_off
                  > 0 : relative to A, B's audio is later w.r.t. its video
                        (i.e. B's audio lags its video more than A's does)
                  < 0 : B's audio leads its video more than A's does

Usage:
  av_offset_fullpass.py A B [--sr 16000] [--fps 25] [--win 20] [--step 60]
"""
import argparse
import subprocess
import sys

import numpy as np


def decode_audio(path, sr):
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path,
        "-map", "0:a:0", "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").astype(np.float64)


def decode_activity(path, fps, w, h):
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-i", path,
        "-map", "0:v:0", "-an",
        "-vf", f"fps={fps},scale={w}:{h},format=gray",
        "-f", "rawvideo", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=True)
    raw = proc.stdout
    n = len(raw) // (w * h)
    fr = np.frombuffer(raw[: n * w * h], dtype=np.uint8).reshape(n, h * w).astype(np.float64)
    return np.abs(np.diff(fr, axis=0)).mean(axis=1)


def xcorr(a, b, rate, max_shift_s):
    """Positive lag = b later than a. Returns (ms, normalised peak)."""
    n = min(len(a), len(b))
    if n < 16:
        return None, 0.0
    a = a[:n] - a[:n].mean()
    b = b[:n] - b[:n].mean()
    if a.std() == 0 or b.std() == 0:
        return None, 0.0
    nfft = 1 << (2 * n - 1).bit_length()
    cc = np.fft.irfft(np.fft.rfft(b, nfft) * np.conj(np.fft.rfft(a, nfft)), nfft)
    cc = np.concatenate((cc[-(n - 1):], cc[:n]))
    lags = np.arange(-(n - 1), n)
    m = int(max_shift_s * rate)
    keep = np.abs(lags) <= m
    cc_k, lags_k = cc[keep], lags[keep]
    i = int(np.argmax(cc_k))
    frac = 0.0
    if 0 < i < len(cc_k) - 1:
        y0, y1, y2 = cc_k[i - 1], cc_k[i], cc_k[i + 1]
        den = y0 - 2 * y1 + y2
        if den != 0:
            frac = 0.5 * (y0 - y2) / den
    norm = np.sqrt(np.sum(a * a) * np.sum(b * b))
    return (lags_k[i] + frac) / rate * 1000.0, float(cc_k[i] / norm) if norm else 0.0


def summarise(name, v, res_note):
    if not v:
        print(f"# {name}: no usable windows")
        return
    arr = np.array(v)
    sd = arr.std(ddof=1) if len(arr) > 1 else 0.0
    print(f"# {name}: n={len(arr)} mean={arr.mean():+.2f} median={np.median(arr):+.2f} "
          f"sd={sd:.2f} min={arr.min():+.2f} max={arr.max():+.2f} ms   [{res_note}]")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--sr", type=int, default=16000)
    p.add_argument("--fps", type=float, default=25.0)
    p.add_argument("--win", type=float, default=20.0)
    p.add_argument("--step", type=float, default=60.0)
    p.add_argument("--skip", type=float, default=30.0, help="ignore first/last N s")
    p.add_argument("--max-shift", type=float, default=2.0)
    p.add_argument("--size", default="96x54")
    args = p.parse_args()

    w, h = (int(x) for x in args.size.split("x"))

    print(f"# A = {args.a}", file=sys.stderr)
    print(f"# B = {args.b}", file=sys.stderr)
    print("# decoding (full pass, no seek) ...", file=sys.stderr)
    aa = decode_audio(args.a, args.sr)
    ba = decode_audio(args.b, args.sr)
    av = decode_activity(args.a, args.fps, w, h)
    bv = decode_activity(args.b, args.fps, w, h)
    print(f"# audio samples: A={len(aa)} B={len(ba)}  "
          f"video frames: A={len(av)} B={len(bv)}", file=sys.stderr)

    dur = min(len(aa) / args.sr, len(ba) / args.sr,
              len(av) / args.fps, len(bv) / args.fps)
    starts = np.arange(args.skip, dur - args.win - args.skip, args.step)

    print(f"# A = {args.a}")
    print(f"# B = {args.b}")
    print(f"# win={args.win}s step={args.step}s  sign: positive = B later than A")
    print(f"{'start_s':>8} {'audio_ms':>10} {'a_corr':>7} "
          f"{'video_ms':>10} {'v_corr':>7} {'av_rel_ms':>11}")

    A, V, R = [], [], []
    for s in starts:
        ia, na = int(s * args.sr), int(args.win * args.sr)
        iv, nv = int(s * args.fps), int(args.win * args.fps)
        ao, ac = xcorr(aa[ia:ia + na], ba[ia:ia + na], args.sr, args.max_shift)
        vo, vc = xcorr(av[iv:iv + nv], bv[iv:iv + nv], args.fps, args.max_shift)
        if ao is None or vo is None:
            print(f"{s:>8.0f} {'--':>10} {'--':>7} {'--':>10} {'--':>7} {'--':>11}")
            continue
        rel = ao - vo
        print(f"{s:>8.0f} {ao:>10.2f} {ac:>7.3f} {vo:>10.2f} {vc:>7.3f} {rel:>11.2f}")
        A.append(ao)
        V.append(vo)
        R.append(rel)

    print()
    summarise("audio_off", A, f"grid {1000.0/args.sr:.4f} ms")
    summarise("video_off", V, f"grid {1000.0/args.fps:.2f} ms, sub-frame interp")
    summarise("av_rel   ", R, "audio_off - video_off")


if __name__ == "__main__":
    main()
