# LineageOS 17.1 Baseline and Historical Fixes

This project later moved to MIUI 12 Global GSI, but LOS 17.1 GSI was the initial working Android 10 baseline and remained a recovery/reference system.

## Baseline images (provenance only; not redistributed)

| File | SHA-256 prefix / value | Notes |
|---|---|---|
| `lineage-17.1-20210808-UNOFFICIAL-treble_arm64_avS.img.xz` | `636a5d7a…550ac` | phh/AOSP10 arm64 A-only GSI used as early working system and file donor. |
| LOS 17.1 card flash zip | `596315f1…` | Historical card-flash reference. |
| `TWRP-3.3.0-msm8937_64-20190413.img` (123pan complete) | `51430002ae0860d9b3f5b9de964bfbec396c69526e2eec66ed3ddd41cc6fa6d2` | Kernel + ramdisk + DTB; different from older local same-name file `9f3b8e97…`. |
| `TrebleApp.apk` | `0efbfd58076690146f201cb58710e4dcc5ed84e938f387274be431f61df92fce` | phh TrebleApp donor for Hostapd HIDL stub; not redistributed. |
| `DocumentsUI.apk` | `e8c453cd22e7296c460f97e8b1f8ecfafd92a925e9eed8cc58b42b6d7e962037` | Later copied to MIUI GSI for SAF file picker; not redistributed. |

## First boot fixes

1. `ro.vndk.version` 27→26 in `/system/etc/init/gsi/init.vndk-27.rc` because EMUI8 vendor is VNDK 26.
2. Remove `fileencryption=aes-256-xts:aes-256-cts` from `/vendor/etc/fstab.qcom` `/data` line so vold can mount data.
3. Brightness patch on `/system/lib64/libandroid_servers.so` offset `0x69c18`:
   ```text
   ubfiz w8,w21,#4,#8  (a81e1c53) -> uxtb w8,w21 (a81e0053)
   ```
   Original SHA `05dc4756…666a5275`; patched SHA `8fe5b0c4…4c79`.

## Operation notes

- No `fastbootd` on the stock bootloader.
- No usable pstore/ramoops/UART; early panic evidence came from Huawei BFM `/log/boot_fail/.../kmsg.log`.
- Termux loopback ADB and `dd` were used before stable fastboot/TWRP transfer.
- TWRP 3.3.0 built for AUM-L29/ATU did not cleanly boot on AUM-AL00 without the 123pan/hybrid p41 work.
- SourceForge direct mirrors work better with `?viasf=1` + `aria2c -x16 -s16`; AndroidFileHost links are temporary.

## Root progression on LOS 17.1

```text
V1  KSU root, no hiding
M0  baseline: ~230 ksu/kernelsu symbols in /proc/kallsyms
M1  remove zygisk-sui/zygisksu with backup (f41b33e0…)
M2  SUSFS 3.18 gap analysis
M3  V2 P0, 23 PASS/0 FAIL, SHA 1810f63c…
M4  V3 all, 51 PASS/0 FAIL, SHA f8213e58…
M5  real detector M5 comparison not performed in that stage
```

See `docs/M4_SUSFS_VERIFICATION.md` and `docs/KERNEL_HASHES.md`.
