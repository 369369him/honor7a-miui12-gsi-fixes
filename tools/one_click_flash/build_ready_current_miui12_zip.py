#!/usr/bin/env python3
"""Build READY current-device MIUI12 TWRP package from exported system-chain images.

Scope: AUM-AL00A_3G_32G, already expanded to 4GiB system + f2fs userdata.
No userdata wipe, no GPT rewrite, no personal data included.
"""
import hashlib
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
IMGDIR = os.path.join(HERE, "ready_images", "raw_export")
OUT = os.path.join(HERE, "skeleton_zips", "Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT.zip")

TEXT_FILES = [
    ("META-INF/com/google/android/update-binary", "META-INF/com/google/android/update-binary", 0o755),
    ("META-INF/com/google/android/updater-script", "META-INF/com/google/android/updater-script", 0o644),
    ("tools/common.sh", "tools/common.sh", 0o755),
    ("tools/detect_profile.sh", "tools/detect_profile.sh", 0o755),
    ("tools/expand_system_4gib.sh", "tools/expand_system_4gib.sh", 0o755),
    ("tools/flash_selected.sh", "tools/flash_selected.sh", 0o755),
    ("config/selection.example", "config/selection.example", 0o644),
    ("profiles/AUM-AL00A_3G_32G.env", "profiles/AUM-AL00A_3G_32G.env", 0o644),
    ("profiles/AUM-AL00A_3G_32G.measured.txt", "profiles/AUM-AL00A_3G_32G.measured.txt", 0o644),
    ("local_dryrun_check.py", "pc_check/local_dryrun_check.py", 0o755),
]

IMAGE_SLOTS = [
    ("system_miui12.img.raw", "images/miui12/AUM-AL00A_3G_32G/system.img.raw", 4294967808),
    ("kernel_p41_p1a.img", "images/kernels/p1a.img", 58720256),
    ("vendor_miui.img", "images/vendor/AUM-AL00A_3G_32G/vendor.img", 637534208),
    ("ramdisk_miui.img", "images/ramdisk/AUM-AL00A_3G_32G/ramdisk.img", 16777216),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def add_text(zf, arcname, data, mode=0o644):
    info = zipfile.ZipInfo(arcname)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (mode & 0xFFFF) << 16
    zf.writestr(info, data.encode("utf-8"))


def add_binary(zf, arcname, src, mode=0o644, compress=False):
    info = zipfile.ZipInfo(arcname)
    info.compress_type = zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED
    info.external_attr = (mode & 0xFFFF) << 16
    with open(src, "rb") as f:
        zf.writestr(info, f.read())


def main():
    package_conf = (
        "PACKAGE_NAME=Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT\n"
        "PACKAGE_MODE=READY\n"
        "DEFAULT_ROM=miui12\n"
        "DEFAULT_KERNEL=p1a\n"
        "EXPAND_SYSTEM=NO\n"
        "WIPE_DATA_REQUIRED=NO\n"
    )
    readme = (
        "Honor7A AUM-AL00A 3GB+32GB MIUI12 READY CURRENT package\n"
        "=======================================================\n"
        "Scope: current expanded AUM-AL00A_3G_32G layout only.\n"
        "  p54 system = 4GiB expanded\n"
        "  p55 userdata = f2fs, untouched\n"
        "  p41 kernel = p1a\n"
        "  p42 ramdisk = current MIUI ramdisk\n"
        "  p51 vendor = current vendor compatibility state\n"
        "  p54 system = current MIUI12 Global GSI repaired state\n\n"
        "This package does NOT wipe /data and does NOT repartition.\n"
        "Do not use it on an unexpanded stock 2.47GiB system partition.\n"
        "For stock-to-expanded install, use the FRAMEWORK_ONLY package plus ARM64 tools first.\n\n"
        "Install:\n"
        "  1. Boot verified hybrid TWRP.\n"
        "  2. Put this ZIP on external SD/OTG.\n"
        "  3. Optional: create /external_sd/Honor7A_OneClick/DRY_RUN first.\n"
        "  4. Install ZIP.\n"
        "  5. Reboot.\n\n"
        "No personal data, /sdcard, /data/data, accounts, Wi-Fi, IMEI,\n"
        "serial number, ADB keys, or raw logs are included.\n"
    )
    sha_lines = []
    for src_name, arcname, expected in IMAGE_SLOTS:
        src = os.path.join(IMGDIR, src_name)
        if not os.path.isfile(src):
            raise FileNotFoundError(src)
        size = os.path.getsize(src)
        if size != expected:
            raise RuntimeError(f"{src_name} size mismatch: {size} != {expected}")
        sha_lines.append(f"{sha256(src)}  {arcname}  ({size} bytes)")

    with zipfile.ZipFile(OUT, "w") as zf:
        for src_rel, arcname, mode in TEXT_FILES:
            src = os.path.join(HERE, src_rel)
            with open(src, "r", encoding="utf-8") as f:
                add_text(zf, arcname, f.read(), mode)
        add_text(zf, "config/package.conf", package_conf)
        add_text(zf, "config/default.conf", package_conf)
        add_text(zf, "PACKAGE_README.txt", readme)
        add_text(zf, "IMAGE_SHA256.txt", "\n".join(sha_lines) + "\n")
        for src_name, arcname, expected in IMAGE_SLOTS:
            add_binary(zf, arcname, os.path.join(IMGDIR, src_name), compress=False)
        add_text(zf, "tools_bin/.keep", "")

    with zipfile.ZipFile(OUT) as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"zip test failed: {bad}")
    print("READY_ZIP", OUT, os.path.getsize(OUT), sha256(OUT))
    print("\n".join(sha_lines))


if __name__ == "__main__":
    main()
