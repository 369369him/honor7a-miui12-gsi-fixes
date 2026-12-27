# Kernel Modifications (p41 / 3.18.66)

## Scope and status

This repository does **not** include the full kernel source tree or a flashable kernel image. It includes the original modification scripts, patch, and our custom 3.18 SUSFS compatibility sources, plus upstream source/device-tree references needed to reconstruct the build.

The modified p41 kernel was built from the algphello Honor 7A 3.18.66 source with KernelSU/BakaSU built-in and several device-specific compatibility fixes.

## Important compatibility warning

**The modified p41 kernel is validated only for:**

1. The current patched **MIUI 12 Global GSI** setup on this device;
2. The earlier **LineageOS 17.1 GSI** setup used as a recovery/reference system.

**It may NOT support the stock EMUI 8.0.0.204(C00) system.**

Reasons:

- It contains KernelSU/SUSFS/sdfix/p1a modifications tied to GSI init, ramdisk, vendor mount layout, sdcardfs, SELinux behavior, and logd/kmsg interaction.
- It reuses the original 163 factory DTBs and p41 header from the device, but the kernel behavior was adjusted for GSI userdata/system layout.
- SELinux handling (Permissive / sdfix5) and sdcardfs token handling (sdfix2/sdfix3) were written for the GSI port, not for a guaranteed stock EMUI8 boot.
- Flashing the stock EMUI8 firmware package over this modified kernel/system is also risky and must not be treated as a simple rollback.

**Before any kernel or firmware operation, keep verified backups of p41, p42, ramdisk, vendor, system, and `/data/adb`.**

## Main kernel changes

| Area | Change | Purpose |
|---|---|---|
| KernelSU / BakaSU | Built-in `v4.2.0-rc3`, `KSU_VERSION=35171` | Root manager integration for ReSukiSU. |
| SUSFS P0 / M4 | Custom 3.18 compatibility layer (`tools/kernel/v2_susfs_compat`, `tools/kernel/v3_susfs_compat`, `m3_susfs_p0.py`, `m4_susfs_v3.py`) | V2 P0 4 features (23 PASS), V3 all 9 features (51 PASS); upstream SUSFS does not directly support 3.18. |
| sdcardfs sdfix2/sdfix3 | Accept/ignore newer `default_normal`, `unshared_obb` enum/token/switch values | Allow MIUI 12 GSI storage/sdcardfs to coexist with EMUI8 vendor/kernel semantics. |
| sdfix5 | Force SELinux `enforce` writes to remain Permissive in `selinuxfs.c` | Keep the GSI port bootable while vendor/framework SELinux policy is not fully compatible. |
| p1a | Silence unsupported ART `membarrier` syscalls 283/389 in `traps.c`; allow `logd.klogd` to read `/proc/kmsg` in `printk.c` | Stop dmesg/logd CPU flood from old 3.18 kernel + Android 10 ART mismatch. See `tools/kernel/p1a_kernel.patch`. |
| Packaging | Reuse original p41 header and 163 factory DTBs (`pack_p41_7a.py`) | Avoid recompiling DTS/DTB; patch `kernel_size` and padding only. |
| Build flags | GCC 4.9 (Android NDK r11c), `HOSTCFLAGS` with `-fcommon`, `HZ=300`, `CONFIG_HUAWEI_WIFI_BUILTIN=y`, `HUAWEI_CFI` disabled | Match the original Honor 7A 3.18 build environment. |

## Known final kernel artifact

Example final sdfix5 kernel image recorded during the port:

```text
kernel_p41_sdfix5_final.img
Size:     58,720,256 B
SHA-256:  ea47304b33945453ea104a9d0129578f2cd978950cd2c4c6412036abe7d2d9ba
```

The binary is **not** included here. This hash is for provenance/verification only.

## Included kernel scripts in this repo

```text
tools/kernel/p1a_kernel.patch
tools/kernel/restore_vendor_prop_orig.sh
tools/kernel/sample_newkernel_klogd.sh
tools/kernel/wsl_build.sh
tools/kernel/7a_build_tools/*
tools/kernel/v3_susfs_compat/*
```

## Upstream / device-tree references

See `docs/SOURCES.md` for the full list. Key references:

- Kernel source: https://github.com/algphello/kernel_huawei_msm8937
- Root base: https://github.com/Baka-SU/BakaSU (`v4.2.0-rc3`)
- SUSFS upstream: https://gitlab.com/simonpunk/susfs4ksu
- Device tree / TWRP reference: https://github.com/algphello/android_device_honor_msm8937_64
- AUM-L29 device tree reference: https://github.com/algphello/android_device_honor_AUM-L29
- hw8937 organization: https://github.com/hw8937
- ATU-L21 same-SoC reference: https://github.com/Huawei-Y6-2018-ATU-L21

The 3.18 SUSFS P0/M4 implementation here is a custom compatibility layer, **not** an upstream-supported 3.18 SUSFS release. See `docs/M4_SUSFS_VERIFICATION.md` for feature list and verification results.
