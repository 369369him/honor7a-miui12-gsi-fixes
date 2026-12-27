#!/usr/bin/env python3
"""Import a LocalSend/UMS-exported system image, verify size, and build READY ZIP."""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(HERE, "ready_images", "raw_export", "system_miui12.img.raw")
EXPECTED = 4294967808


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    args = ap.parse_args()
    src = args.src
    if not os.path.isfile(src):
        print("SRC_NOT_FOUND", src)
        return 2
    size = os.path.getsize(src)
    if size != EXPECTED:
        print(f"SIZE_MISMATCH got={size} expected={EXPECTED}")
        return 3
    digest = sha256(src)
    print(f"IMPORTED_SYSTEM bytes={size} sha256={digest}")
    os.makedirs(os.path.dirname(DEST), exist_ok=True)
    shutil.copyfile(src, DEST)
    if sha256(DEST) != digest:
        print("COPY_VERIFY_FAILED")
        return 4
    builder = os.path.join(HERE, "build_ready_current_miui12_zip.py")
    rc = subprocess.call([sys.executable, builder])
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
