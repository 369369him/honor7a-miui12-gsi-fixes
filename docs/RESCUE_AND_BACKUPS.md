# Rescue, Partition Layout, and Backup Discipline

See `docs/DISCLAIMER.md` before doing any partition or firmware operation.

## Honor 7A Huawei-specific boot layout

This device has **no traditional `boot` partition**. Huawei splits boot/recovery/erecovery into separate kernel and ramdisk partitions.

| Partition | Name | Size | Role |
|---|---|---:|---|
| p19 | `aboot` | — | LK bootloader; high-risk, do not flash casually |
| p38 | `erecovery_kernel` | — | eRecovery; do not touch |
| p39 | `erecovery_ramdisk` | — | eRecovery; do not touch |
| p40 | `erecovery_vendor` | — | eRecovery; do not touch |
| **p41** | `kernel` | 56 MiB / 58,720,256 B | kernel-only + QCDT/DTB tail, `ramdisk_size=0`; **effective cmdline is in the p41 header** |
| **p42** | `ramdisk` | 16 MiB / 16,777,216 B | Android system ramdisk |
| **p43** | `recovery_ramdisk` | 32 MiB / 33,554,432 B | TWRP/recovery ramdisk |
| p47 | `persist` | — | calibration/NV; **never write/delete** |
| p51 | `vendor` | ~608 MiB | EMUI 8 vendor |
| p52 | `product` | ~192 MiB | old product partition; GSI uses `/system/product` |
| p54 | `system` | expanded to 4 GiB | GSI system |
| p55 | `userdata` | ~23.37 GiB | f2fs userdata |

Critical implications:

- TWRP = **p41 kernel + p43 ramdisk**. A broken p41 can prevent TWRP from booting.
- eRecovery (p38–p40) can appear after repeated boot failures; it usually exposes USB mass storage, **not** ADB/fastboot.
- p42 cmdline is not used by the bootloader; p41 header cmdline is authoritative.
- Do not repack as a normal `boot.img`, do not `fastboot flash boot`, do not relock bootloader, and do not flash LDN/ATU/TL00 firmware or kernels.

## Fastboot / recovery entry

Verified entry:

```text
Power off → hold Volume Down + Power → fastboot
```

Recovery key method used in research:

```text
Power off → unplug USB → hold Power + Volume Up → release on HONOR / "booting now" prompt
```

Fastboot whitelist was narrow on this device. Commands like `oem poweroff`, `oem dump-*`, `fastboot fetch`, `oem cmdline` were rejected. A long hardware power press (~10–15 s) can force power off.

## Verified rescue command pattern

Only when the target partition is verified and backed up:

```bash
fastboot devices
fastboot flash kernel <verified_p41_kernel.img>
fastboot reboot
```

Emergency factory p41 rollback hash:

```text
kernel_p41_orig.img SHA-256:
d263202a985271db73a122b26371f6c2fae8d14634210d4fb857c642c3d2d373
```

If TWRP USB transfer is unstable, use 512 KB chunks with pauses and resume, writing to persistent `/data/local/tmp/` rather than `/tmp` (tmpfs).

## Backup discipline

1. Keep at least two copies of every critical image (PC + phone/recovery), with SHA-256 checksums.
2. Before any partition write: record current p41/p42/p43 SHA-256 and size; verify target path and byte count.
3. Never write to `oeminfo`, `nvme`, `frp`, `secure_storage`, `modemst1/2`, `persist`, or other calibration partitions.
4. Do not delete old backups unless the user explicitly confirms.
5. Current phone state is not a byte-for-byte snapshot of any single published system image; it is a cumulative set of in-place patches. Rolling back to an older full system image loses later fixes.

## Known backup sets in the local project history

The following are documented as local backups, **not included in this repository**:

- Factory p41/p42 kernels and ramdisk, V1/V2/V3 all SUSFS kernels, sdfix kernels, p1a kernel.
- 43-partition device-side backup under `/data/local/tmp/bak/parts/` (about 5.6 GiB) with `MANIFEST.txt`.
- Full p42 ramdisk backup and p43/TWRP ramdisk backups.
- Boot image rebuild backup and `/data/local/tmp/boot_rebuild_20261225/`.
- p41 kernel pre-p1a backup and `vendor.default.prop` rollback copies.

See `docs/KERNEL_HASHES.md` and `docs/BOOT_REBUILD_PLAN.md` for important hashes and the ART boot-image rebuild procedure.
