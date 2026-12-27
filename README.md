# Honor 7A (AUM-AL00) MIUI 12 Global GSI Fixes & Research

> **免责声明 / Disclaimer:** 本仓库仅记录个人实验与脱敏研究资料，不是刷机教程、成品 ROM、技术支持或保修承诺。任何参考、照搬、运行或改编本仓库内容导致的设备无法开机、基带/IMEI/分区/内核损坏、数据丢失或其他损失，均由操作者自行承担；作者与仓库所有者不承担责任。详见 [docs/DISCLAIMER.md](docs/DISCLAIMER.md)。

中文说明：这是面向 GitHub 整理的 **Honor 7A / 荣耀畅玩 7A (AUM-AL00)** 移植与修复资料包。内容只包含本人编写的脚本、补丁、文档和脱敏后的诊断记录；不包含任何原厂固件、vendor/system 镜像、MIUI/Honor 专有 APK、第三方 root 管理器 APK、IMEI、序列号、ADB 公钥或 Wi-Fi 密码。

English summary: A curated, sanitized collection of scripts, patches, diagnostic notes, and root-hiding research for Honor 7A (AUM-AL00) running MIUI 12 Global GSI on an EMUI 8 vendor base with KernelSU/ReSukiSU and a custom p41 kernel.

## Device / Environment

- Device: `HONOR AUM-AL00 / HWAUM-Q` (Honor 7A / 荣耀畅玩 7A)
- Current system: MIUI 12 Global GSI, Android 10 / SDK 29
- Vendor base: Honor EMUI 8.0.0.204(C00)
- Kernel: custom p41 (`3.18.66-g966d209`) with KernelSU/SUSFS compatibility work
- Root manager: ReSukiSU, `ksud 4.2.0-rc3`
- Memory: 2.7 GB RAM, zram 1.5 GB
- Known bootloader state: unlocked / `orange` / `ro.debuggable=1` / SELinux Permissive

## What is in this repository

| Path | Content |
|---|---|
| `docs/` | Device profile, fix status, root detection audit, module compatibility, ADB dialog analysis, audio/region notes |
| `tools/` | Original scripts and patches: diagnostic logging switch, hotspot bridge, WiFi compatibility patch, brightness/powerkey patches, kernel patch, telephony IMS boot helper, multi-capacity one-click flash framework |
| `evidence/` | Sanitized read-only diagnostics, detector log, checksums, class/string scan summaries |
| `MANIFEST.sha256` | SHA-256 checksums for all packaged files |

## What is intentionally not included

- Proprietary firmware, vendor/system images, recovery images, DTBs, boot/kernel images, MIUI/Honor APKs, GuardProvider, TrebleApp, DocumentsUI APK, Google Play services APK, Open Camera APK, ReSukiSU manager APK, third-party detector APKs, and third-party module ZIPs.
- Personal data: IMEI, serial number, Wi-Fi passwords, ADB keys, Xiaomi account information, phone numbers, emails, or raw unredacted logs.
- WSL virtual disk (`ext4.vhdx`) and full kernel source tree.

## Verified fixes / features

- **WiFi compatibility**: generic framework-side cipher/key-management filtering fix for old EMUI8 supplicant; verified with multiple fresh WPA/WPA2 personal hotspots.
- **Hotspot**: KernelSU module bridge + `wifi-service.jar` v6 rapid-restart race fix; user verified phone-to-phone connection and internet access, including password change while active.
- **Telephony / VoLTE**: `telephony-common.jar` subscription `-1` fix + `caf_ims_boot` IMS service override; dual SIM registration and real VoLTE calls verified.
- **Brightness**: MIUI/Huawei lights path physical floor fix; nonzero brightness floor verified.
- **GMS ANR**: Google Play services updated to stop restart/ANR loop.
- **Flashlight**: added device feature declaration to restore torch.
- **Xmsf invalid device ID warning**: AppOps `READ_DEVICE_IDENTIFIERS` allow for FindDevice; warning no longer appears, without disabling WarningActivity.
- **DocumentsUI / file picker**: restored AOSP DocumentsUI to fix FlClash and generic file picker.
- **Early boot log flood**: p41 kernel patch silences unsupported ART `membarrier` syscalls 283/389 and allows `logd.klogd` to read `/proc/kmsg`.
- **Diagnostic logging switch**: `diag_logctl` toggles early boot logging safely.
- **Camera**: MIUI camera depends on Xiaomi private vendor tag; Open Camera works for rear/front.

## Known limitations / unresolved

- **SELinux is currently Permissive, not Enforcing.** This is a real runtime state caused by the MIUI 12 GSI + EMUI8 vendor compatibility chain (`sdfix5`), not a cosmetic spoof. See `docs/MIUI12_KNOWN_LIMITATIONS.md`.
- Fingerprint enrollment blocked because Settings lacks `ChooseLockPattern` / `ChooseLockPassword` activities.
- Default browser and default camera are unset; MIUI camera itself may crash on Xiaomi private vendor tag.
- Health app `com.mi.health` may still crash due to missing `libwcdb.so` inside its APK.
- Bootloader unlocked, `ro.debuggable=1`, `userdebug`, Permissive SELinux, KernelSU/ReSukiSU traces remain visible to strong root detectors.
- USB debugging authorization dialog does not appear on this GSI; see `docs/ADB_AUTH_DIALOG_ANALYSIS.md`.

## Important safety / publishing notes

- Do **not** upload proprietary system/vendor/firmware dumps, original `UPDATE.APP`, MIUI/Honor APKs, or third-party root manager APKs to this repo.
- Do **not** publish IMEI, serial number, ADB public keys, Wi-Fi passwords, account identifiers, or raw unredacted logs.
- Scripts are device-specific research artifacts. Review before running; keep boot/kernel/partition backups.
- Third-party modules and detectors are referenced by official URL and SHA-256 only; binaries are not redistributed here.
- **Kernel compatibility:** the modified p41 kernel is validated for LineageOS 17.1 GSI and the current MIUI 12 Global GSI only. It may **not** boot or behave correctly with stock EMUI8; do not flash stock firmware over it without full backups. See `docs/KERNEL_MODIFICATIONS.md`.
- **No responsibility:** this is personal research/evidence only. Flashing, partition writes, kernel builds, baseband/NV/calibration operations, and use of third-party binaries are entirely at the operator's own risk. See `docs/DISCLAIMER.md`.

## Quick reading order

1. `docs/DEVICE_PROFILE.md`
2. `docs/FIX_STATUS.md`
3. `docs/FULL_PROJECT_HISTORY_ZH.md`
4. `docs/HISTORY_TIMELINE.md`
5. `docs/RESCUE_AND_BACKUPS.md`
6. `docs/KERNEL_HASHES.md`
7. `docs/KERNEL_MODIFICATIONS.md`
8. `docs/BOOT_REBUILD_PLAN.md`
9. `docs/ADB_INSTALL_AND_GUARDPROVIDER.md`
10. `docs/ROOT_DETECTION_AUDIT.md`
11. `docs/MODULE_COMPATIBILITY.md`
12. `docs/ADB_AUTH_DIALOG_ANALYSIS.md`
13. `docs/SOURCES.md`
14. `docs/LOS17_BASELINE_AND_FIXES.md`
15. `docs/LOS_MIUI_MODULES_LESSONS.md`
16. `docs/M4_SUSFS_VERIFICATION.md`
17. `docs/HEALTHD_VINTF_ROOT_CAUSE.md`
18. `docs/EARLY_BOOT_DIAGNOSTIC_PROBES.md`
19. `docs/USB_SELINUX_RECOVERY_LESSONS.md`
20. `docs/REPRODUCTION_RUNBOOK.md`
21. `docs/EXTERNAL_BINARY_PROVENANCE.md`
22. `docs/HOTSPOT_V6_PATCH_NOTES.md`
23. `tools/hotspot_bridge/README_BUILD.md`
24. `docs/DISCLAIMER.md`
25. `docs/HANDOFF_DOCUMENT_INDEX.md`
26. `docs/MIUI12_KNOWN_LIMITATIONS.md`
27. `docs/MULTI_MODEL_FLASH_PLAN.md`
28. `tools/one_click_flash/README.md`
