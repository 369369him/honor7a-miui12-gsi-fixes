#!/usr/bin/env python3
"""Local-only dry-run checker for Honor7A exact profile.

Reads only non-personal device metadata and partition sizes.
Does not read /sdcard, /data/data, /data/user/0, accounts, Wi-Fi,
IMEI, serial number, ADB keys, or raw logs.
"""
import argparse
import os
import re
import shutil
import subprocess

DEFAULT_ADB = os.environ.get("ADB_PATH", "adb")
HERE = os.path.dirname(os.path.abspath(__file__))


def run(cmd, timeout=20):
    p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout)
    return (p.stdout or "") + (p.stderr or "")


def sh(adb, script):
    return run([adb, "shell", script]).strip()


def load_env(path):
    data = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            data[k.strip()] = v.strip()
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adb", default=DEFAULT_ADB)
    ap.add_argument("--profile", default=os.path.join(HERE, "profiles", "AUM-AL00A_3G_32G.env"))
    args = ap.parse_args()
    adb = args.adb
    if adb == "adb":
        adb = shutil.which("adb") or os.path.join(HERE, "platform-tools", "adb.exe")
    prof = load_env(args.profile)

    if not os.path.isfile(adb):
        print("ADB_NOT_FOUND")
        return 2

    devices = run([adb, "devices"])
    if not any(re.match(r"^\S+\s+device\b", l) for l in devices.splitlines()):
        print("NO_ADB_DEVICE")
        return 3
    print("ADB_DEVICE=<connected-device-masked>")

    props = {}
    for key in [
        "ro.product.device",
        "ro.hw.oemName",
        "ro.build.display.id",
        "ro.build.fingerprint",
        "ro.build.version.release",
        "ro.build.type",
        "ro.debuggable",
        "ro.adb.secure",
        "ro.boot.selinux",
    ]:
        props[key] = sh(adb, f"getprop {key}")
        print(f"{key}={props[key]}")

    getenforce = sh(adb, "getenforce")
    mem = sh(adb, "grep MemTotal /proc/meminfo")
    mem_kb = int(re.search(r"MemTotal:\s+(\d+)", mem).group(1)) if re.search(r"MemTotal:\s+(\d+)", mem) else 0
    total_sectors = int(sh(adb, 'su -c "blockdev --getsz /dev/block/mmcblk0"') or 0)
    by = "/dev/block/platform/soc/7824900.sdhci/by-name"
    p54_bytes = int(sh(adb, f'su -c "blockdev --getsize64 {by}/system"') or 0)
    p55_bytes = int(sh(adb, f'su -c "blockdev --getsize64 {by}/userdata"') or 0)
    p54_sectors = p54_bytes // 512
    p55_sectors = p55_bytes // 512

    print(f"getenforce={getenforce}")
    print(f"MemTotal_kB={mem_kb}")
    print(f"total_sectors={total_sectors}")
    print(f"p54_size_sectors={p54_sectors}")
    print(f"p55_size_sectors={p55_sectors}")

    checks = []
    if prof.get("OEM_MATCH"):
        checks.append(("OEM_MATCH", prof["OEM_MATCH"] in props["ro.hw.oemName"]))
    if prof.get("BUILD_MODEL_MATCH"):
        checks.append(("BUILD_MODEL_MATCH", prof["BUILD_MODEL_MATCH"] in props["ro.build.display.id"] or prof["BUILD_MODEL_MATCH"] in props["ro.build.fingerprint"]))
    if prof.get("FINGERPRINT_MATCH"):
        checks.append(("FINGERPRINT_MATCH", prof["FINGERPRINT_MATCH"] in props["ro.build.fingerprint"]))
    checks.append(("RAM_RANGE", int(prof["RAM_MIN_KB"]) <= mem_kb <= int(prof["RAM_MAX_KB"])))
    checks.append(("STORAGE_CLASS_32G", total_sectors >= 55000000))
    if prof.get("EXPECTED_TOTAL_SECTORS"):
        checks.append(("EXPECTED_TOTAL_SECTORS", total_sectors == int(prof["EXPECTED_TOTAL_SECTORS"])))
    if prof.get("EXPECTED_SYS_SIZE_SECTORS"):
        checks.append(("EXPECTED_SYS_SIZE_SECTORS", p54_sectors == int(prof["EXPECTED_SYS_SIZE_SECTORS"])))
    if prof.get("EXPECTED_DATA_SIZE_SECTORS"):
        checks.append(("EXPECTED_DATA_SIZE_SECTORS", p55_sectors == int(prof["EXPECTED_DATA_SIZE_SECTORS"])))

    print("--- PROFILE CHECK ---")
    print(f"PROFILE={prof.get('PROFILE_ID')}")
    for name, ok in checks:
        print(f"{name}={'PASS' if ok else 'FAIL'}")
    all_ok = all(ok for _, ok in checks)
    print("RESULT=" + ("MATCH" if all_ok else "NO_MATCH"))
    print("PRIVACY_SCOPE=non-personal metadata and partition sizes only")
    return 0 if all_ok else 4


if __name__ == "__main__":
    raise SystemExit(main())
