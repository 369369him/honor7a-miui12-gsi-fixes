#!/usr/bin/env python3
"""Build no-image TWRP framework ZIPs for Honor7A multi-model flashing."""
import hashlib
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "skeleton_zips")
os.makedirs(OUT, exist_ok=True)

COMMON_FILES = [
    "META-INF/com/google/android/update-binary",
    "META-INF/com/google/android/updater-script",
    "tools/common.sh",
    "tools/detect_profile.sh",
    "tools/expand_system_4gib.sh",
    "tools/flash_selected.sh",
    "config/selection.example",
]

PROFILES = {
    "all": [
        "profiles/AUM-AL00A_3G_32G.env",
        "profiles/AUM-AL00_2G_32G.env",
        "profiles/AUM-AL20_3G_32G.env",
        "profiles/AUM-AL00_2G_16G.env",
        "profiles/AUM-TL00_2G_32G.env",
    ],
    "3g32": [
        "profiles/AUM-AL00A_3G_32G.env",
        "profiles/AUM-AL00_2G_32G.env",
        "profiles/AUM-AL20_3G_32G.env",
        "profiles/AUM-TL00_2G_32G.env",
    ],
    "al00a_3g32": [
        "profiles/AUM-AL00A_3G_32G.env",
        "profiles/AUM-AL00A_3G_32G.measured.txt",
    ],
    "2g16": [
        "profiles/AUM-AL00_2G_16G.env",
    ],
}

BUILDS = [
    ("Honor7A_AUM-AL00A_3G32_MIUI12_FRAMEWORK.zip", "Honor7A_AUM-AL00A_3G32_MIUI12", "al00a_3g32", "miui12", "p1a", "YES"),
    ("Honor7A_AUM-AL00A_3G32_FRAMEWORK.zip", "Honor7A_AUM-AL00A_3G32", "al00a_3g32", "miui12", "p1a", "YES"),
    ("Honor7A_Framework_AllProfiles.zip", "Honor7A_Framework_AllProfiles", "all", "miui12", "p1a", "YES"),
    ("Honor7A_MIUI12_3G32_FRAMEWORK.zip", "Honor7A_MIUI12_3G32", "3g32", "miui12", "p1a", "YES"),
    ("Honor7A_MIUI12_2G16_FRAMEWORK.zip", "Honor7A_MIUI12_2G16", "2g16", "miui12", "p1a", "YES"),
    ("Honor7A_LOS17_3G32_FRAMEWORK.zip", "Honor7A_LOS17_3G32", "3g32", "los17", "v3all", "YES"),
    ("Honor7A_LOS17_2G16_FRAMEWORK.zip", "Honor7A_LOS17_2G16", "2g16", "los17", "v3all", "YES"),
    ("Honor7A_KernelOnly_FRAMEWORK.zip", "Honor7A_KernelOnly", "all", "kernelonly", "factory", "NO"),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def add_file(zf, arcname, data=None, src=None, mode=0o644):
    info = zipfile.ZipInfo(arcname)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (mode & 0xFFFF) << 16
    if data is not None:
        zf.writestr(info, data)
    else:
        with open(src, "rb") as f:
            zf.writestr(info, f.read())


def build(name, package_name, profile_key, rom, kernel, expand):
    zpath = os.path.join(OUT, name)
    profiles = PROFILES[profile_key]
    package_conf = (
        f"PACKAGE_NAME={package_name}\n"
        "PACKAGE_MODE=FRAMEWORK_ONLY\n"
        f"DEFAULT_ROM={rom}\n"
        f"DEFAULT_KERNEL={kernel}\n"
        f"EXPAND_SYSTEM={expand}\n"
        "WIPE_DATA_REQUIRED=YES\n"
        "# Change PACKAGE_MODE to READY only after adding verified images.\n"
    )
    image_readme = (
        "This is a framework-only ZIP. No system/vendor/ramdisk/kernel images are included.\n"
        "Add verified images before changing config/package.conf PACKAGE_MODE from FRAMEWORK_ONLY to READY.\n\n"
        "Required paths after filling images:\n"
        "  images/<ROM>/<PROFILE_ID>/system.img.raw\n"
        "  images/kernels/<KERNEL>.img\n"
        "Optional paths:\n"
        "  images/vendor/<PROFILE_ID>/vendor.img\n"
        "  images/ramdisk/<PROFILE_ID>/ramdisk.img\n"
        "  tools_bin/parted, mke2fs, make_f2fs, resize2fs\n\n"
        "For dry-run in TWRP, create /external_sd/Honor7A_OneClick/DRY_RUN.\n"
    )
    package_readme = (
        f"Package: {package_name}\n"
        "Mode: FRAMEWORK_ONLY (no images included)\n"
        "Target profile: AUM-AL00A_3G_32G\n"
        "Measured identity: ro.hw.oemName=AUM-AL00A; display/fingerprint model=AUM-AL00\n"
        "Measured RAM: MemTotal=2905320 kB (3GB class)\n"
        "Measured storage: 32GB class; p54=4GiB expanded; p55=f2fs\n"
        f"Default ROM: {rom}\n"
        f"Default kernel: {kernel}\n"
        "This package is local-only and contains no personal data.\n\n"
        "Before flashing:\n"
        "  1. Add verified images to the paths listed in IMAGES_REQUIRED.txt.\n"
        "  2. Add required recovery tools to tools_bin/ if recovery lacks them.\n"
        "  3. Change config/package.conf PACKAGE_MODE from FRAMEWORK_ONLY to READY.\n"
        "  4. Put the ZIP on external SD/OTG and create CONFIRM_WIPE_DATA only when ready.\n"
    )
    images_required = (
        "Required image slots for this package:\n"
        "  images/miui12/AUM-AL00A_3G_32G/system.img.raw\n"
        "  images/kernels/p1a.img\n\n"
        "Recommended image slots:\n"
        "  images/vendor/AUM-AL00A_3G_32G/vendor.img\n"
        "  images/ramdisk/AUM-AL00A_3G_32G/ramdisk.img\n\n"
        "Recovery tools if missing:\n"
        "  tools_bin/parted\n"
        "  tools_bin/mke2fs\n"
        "  tools_bin/make_f2fs\n"
        "  tools_bin/resize2fs\n"
    )
    with zipfile.ZipFile(zpath, "w") as zf:
        for rel in COMMON_FILES:
            src = os.path.join(HERE, rel)
            mode = 0o755 if rel.endswith("-binary") or rel.endswith(".sh") else 0o644
            add_file(zf, rel, src=src, mode=mode)
        for rel in profiles:
            add_file(zf, rel, src=os.path.join(HERE, rel))
        add_file(zf, "config/package.conf", data=package_conf.encode("utf-8"))
        add_file(zf, "config/default.conf", data=package_conf.encode("utf-8"))
        add_file(zf, "images/README.txt", data=image_readme.encode("utf-8"))
        add_file(zf, "PACKAGE_README.txt", data=package_readme.encode("utf-8"))
        add_file(zf, "IMAGES_REQUIRED.txt", data=images_required.encode("utf-8"))
        pc_check = os.path.join(HERE, "local_dryrun_check.py")
        if os.path.isfile(pc_check):
            add_file(zf, "pc_check/local_dryrun_check.py", src=pc_check, mode=0o755)
        add_file(zf, "images/.keep", data=b"")
        add_file(zf, "kernels/.keep", data=b"")
        add_file(zf, "ramdisk/.keep", data=b"")
        add_file(zf, "vendor/.keep", data=b"")
        add_file(zf, "tools_bin/.keep", data=b"")
    return name, os.path.getsize(zpath), sha256(zpath)


def main():
    lines = []
    for args in BUILDS:
        row = build(*args)
        lines.append(f"{row[2]}  {row[0]}  ({row[1]} bytes)")
        print("BUILT", row[0], row[1], row[2])
    manifest = os.path.join(OUT, "SKELETON_MANIFEST.txt")
    with open(manifest, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("MANIFEST", manifest)


if __name__ == "__main__":
    main()
