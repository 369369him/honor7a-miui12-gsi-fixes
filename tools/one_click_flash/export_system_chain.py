#!/usr/bin/env python3
"""Export only system-chain block partitions from connected Honor7A.

Does NOT read /sdcard, /data/data, /data/user/0, /data/media/0,
Wi-Fi credentials, accounts, IMEI, serial number, ADB keys, or raw logs.
Does NOT write temporary files to the phone.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys

BY = "/dev/block/platform/soc/7824900.sdhci/by-name"
PARTS = {
    "kernel": ("kernel", 58720256, "kernel_p41_p1a.img"),
    "ramdisk": ("ramdisk", 16777216, "ramdisk_miui.img"),
    "vendor": ("vendor", 637534208, "vendor_miui.img"),
    "system": ("system", 4294967808, "system_miui12.img.raw"),
}


def export_part(adb, part, outdir):
    block, expected, filename = PARTS[part]
    outpath = os.path.join(outdir, filename)
    h = hashlib.sha256()
    total = 0
    mib = 1024 * 1024
    chunk_mib = 8
    full_mib = expected // mib
    extra = expected - full_mib * mib

    def read_chunk(cmd, want, retries=5):
        last = 0
        for attempt in range(1, retries + 1):
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            if p.returncode == 0 and len(p.stdout) == want:
                return p.stdout
            last = len(p.stdout)
            print(f"{part}: chunk retry {attempt}/{retries} got {last} want {want}", flush=True)
            import time
            time.sleep(1.5)
            if attempt >= 3:
                subprocess.run([adb, "reconnect", "offline"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        raise RuntimeError(f"failed to read chunk for {part}: got {last}, expected {want}")

    with open(outpath, "wb") as f:
        for start in range(0, full_mib, chunk_mib):
            count = min(chunk_mib, full_mib - start)
            cmd = [adb, "exec-out", "su", "-c", f"dd if={BY}/{block} bs=1M skip={start} count={count} 2>/dev/null"]
            chunk = read_chunk(cmd, count * mib)
            f.write(chunk)
            h.update(chunk)
            total += len(chunk)
            print(f"{part}: {total // mib} MiB / {expected // mib} MiB", flush=True)
        if extra:
            skip_512 = full_mib * 2048
            cmd = [adb, "exec-out", "su", "-c", f"dd if={BY}/{block} bs=512 skip={skip_512} count=1 2>/dev/null"]
            chunk = read_chunk(cmd, extra)
            f.write(chunk)
            h.update(chunk)
            total += len(chunk)
    if total != expected:
        raise RuntimeError(f"{part} size mismatch: got {total}, expected {expected}")
    print(f"OK {part} bytes={total} sha256={h.hexdigest()} path={outpath}", flush=True)
    return outpath, h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adb", default=shutil.which("adb") or "adb")
    ap.add_argument("--outdir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "ready_images", "raw_export"))
    ap.add_argument("--part", choices=sorted(PARTS) + ["all", "quick"], default="all")
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)
    if args.part == "all":
        parts = ["kernel", "ramdisk", "vendor", "system"]
    elif args.part == "quick":
        parts = ["kernel", "ramdisk", "vendor"]
    else:
        parts = [args.part]
    for part in parts:
        export_part(args.adb, part, args.outdir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
