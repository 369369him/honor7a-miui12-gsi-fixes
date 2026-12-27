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
        "profiles/AUM-AL00_2G_32G.env",
        "profiles/AUM-AL20_3G_32G.env",
        "profiles/AUM-AL00_2G_16G.env",
        "profiles/AUM-TL00_2G_32G.env",
    ],
    "3g32": [
        "profiles/AUM-AL00_2G_32G.env",
        "profiles/AUM-AL20_3G_32G.env",
        "profiles/AUM-TL00_2G_32G.env",
    ],
    "2g16": [
        "profiles/AUM-AL00_2G_16G.env",
    ],
}

BUILDS = [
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
