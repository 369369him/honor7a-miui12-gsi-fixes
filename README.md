# Honor 7A (AUM-AL00) MIUI 12 Global GSI Fixes & Research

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
| `tools/` | Original scripts and patches: diagnostic logging switch, hotspot bridge, WiFi compatibility patch, brightness/powerkey patches, kernel patch, telephony IMS boot helper |
| `evidence/` | Sanitized read-only diagnostics, detector log, checksums, class/string scan summaries |
| `MANIFEST.sha256` | SHA-256 checksums for all packaged files |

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

## Quick reading order

1. `docs/DEVICE_PROFILE.md`
2. `docs/FIX_STATUS.md`
3. `docs/ROOT_DETECTION_AUDIT.md`
4. `docs/MODULE_COMPATIBILITY.md`
5. `docs/ADB_AUTH_DIALOG_ANALYSIS.md`
6. `docs/KERNEL_MODIFICATIONS.md`
