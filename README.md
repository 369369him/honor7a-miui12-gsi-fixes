# Honor 7A (AUM-AL00) MIUI 12 Global GSI Fixes & Research

## 中文版

> **免责声明 / Disclaimer:** 本仓库仅记录个人实验与脱敏研究资料，不是刷机教程、成品 ROM、技术支持或保修承诺。任何参考、照搬、运行或改编本仓库内容导致的设备无法开机、基带/IMEI/分区/内核损坏、数据丢失或其他损失，均由操作者自行承担；作者与仓库所有者不承担责任。详见 [docs/DISCLAIMER.md](docs/DISCLAIMER.md)。

这是面向 GitHub 整理的 **Honor 7A / 荣耀畅玩 7A (AUM-AL00)** 移植与修复资料包。主仓库树包含本人编写的脚本、补丁、文档、无镜像骨架包和脱敏后的诊断记录；**大镜像与成品归档放在 GitHub Releases**，见下面“Release 下载”。Release 中仅归档本项目明确列出的 LOS17.1 社区镜像、当前系统链镜像、研究内核、ReSukiSU 管理器与保存补丁；不上传原厂完整固件包、MIUI/Honor 专有 APK、IMEI、序列号、ADB 公钥或 Wi-Fi 密码。

### 设备与环境

- 设备：`HONOR AUM-AL00 / HWAUM-Q`，荣耀畅玩 7A
- 当前系统：MIUI 12 Global GSI，Android 10 / SDK 29
- Vendor 底座：Honor EMUI 8.0.0.204(C00)
- 内核：自定义 p41（`3.18.66-g966d209`），含 KernelSU/SUSFS 兼容工作
- Root 管理器：ReSukiSU，`ksud 4.2.0-rc3`
- 内存：2.7 GB RAM，zram 1.5 GB
- 已知启动状态：Bootloader unlocked / `orange` / `ro.debuggable=1` / SELinux Permissive

### 仓库内容

| 路径 | 内容 |
|---|---|
| `docs/` | 设备画像、修复状态、Root 检测审计、模块兼容性、ADB 授权弹窗分析、MIUI 缺陷与不足、多机型刷机设计、音频/地区/历史说明 |
| `tools/` | 原始脚本和补丁：诊断日志开关、热点桥接、WiFi 兼容性补丁、亮度/电源键补丁、内核补丁、电话 IMS 启动助手、一键刷机框架 |
| `evidence/` | 脱敏后的只读诊断、检测器日志、校验和、类/字符串扫描摘要 |
| `MANIFEST.sha256` | 本仓库所有文件的 SHA-256 校验清单 |

### 主仓库树不包含的内容

- 大镜像不放主仓库树，统一放 GitHub Releases，见下面“Release 下载”。
- 个人数据：IMEI、序列号、Wi-Fi 密码、ADB 密钥、小米账号信息、电话号码、邮箱、原始未脱敏日志。
- WSL 虚拟磁盘（`ext4.vhdx`）与完整内核源码树。

### Release 下载

- MIUI12 READY CURRENT 分卷发布：`v1.0.0-aum-al00a-miui12-ready`  
  https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-aum-al00a-miui12-ready
- LOS17.1 镜像、最终 V3 all 内核、ReSukiSU 管理器与保存补丁：`v1.0.0-los17-archive`  
  https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-los17-archive

### 已验证修复 / 功能

- **WiFi 兼容性**：针对旧 EMUI8 supplicant 的框架侧 cipher/key-management 过滤修复；多个全新 WPA/WPA2 个人热点实测通过。
- **热点**：KernelSU 模块桥 + `wifi-service.jar` v6 快速重启竞态修复；用户验证手机对手机连接与上网，包括开启时改密码后重连。
- **电话 / VoLTE**：`telephony-common.jar` 订阅 `-1` 修复 + `caf_ims_boot` IMS 服务覆盖；双卡注册与真实 VoLTE 通话已验证。
- **亮度**：MIUI/华为 lights 路径物理下限修复；非零亮度下限已验证。
- **GMS ANR**：Google Play services 更新后停止重启/ANR 循环。
- **手电筒**：新增设备特性声明以恢复标准手电筒。
- **Xmsf 无效设备 ID 警告**：AppOps `READ_DEVICE_IDENTIFIERS=allow` 授权 FindDevice；警告不再出现且未禁用 WarningActivity。
- **DocumentsUI / 文件选择器**：补回 AOSP DocumentsUI，修复 FlClash 与通用 SAF 文件选择器。
- **早期开机日志风暴**：p41 内核补丁静默不支持的 ART `membarrier` 283/389，并精确放行 `logd.klogd` 读取 `/proc/kmsg`。
- **诊断日志开关**：`diag_logctl` 安全控制早期 boot 日志探针。
- **相机**：MIUI 相机依赖 Xiaomi 私有 vendor tag；Open Camera 前后摄可用。

### 已知限制 / 未解决问题

- **当前 SELinux 是 Permissive，不是 Enforcing。** 这是 MIUI 12 GSI + EMUI8 vendor 兼容链（`sdfix5`）造成的真实运行状态，不是伪装状态。详见 [docs/MIUI12_KNOWN_LIMITATIONS.md](docs/MIUI12_KNOWN_LIMITATIONS.md)。
- 指纹录入受阻：Settings 缺少 `ChooseLockPattern` / `ChooseLockPassword` 活动。
- 默认浏览器 / 默认相机未设置；MIUI 相机本身可能因 Xiaomi 私有 vendor tag 崩溃。
- Health app `com.mi.health` 可能因 APK 内缺 `libwcdb.so` 崩溃。
- Bootloader unlocked、`ro.debuggable=1`、`userdebug`、Permissive SELinux、KernelSU/ReSukiSU 痕迹仍会被强 Root 检测看到。
- 这套 GSI 没有 USB 调试授权弹窗；见 `docs/ADB_AUTH_DIALOG_ANALYSIS.md`。

### 多机型 / 一键刷机框架

- 一键刷机框架见 `tools/one_click_flash/`，设计为 **一个工具框架 + 机型/容量 profile + 严格检测 + 对应镜像**，不是一个镜像通刷所有机型。
- 自动扩容脚本已从写死 32GB 改为动态读取当前设备 GPT 的 p55 End，以支持 3+32 与 2+16 分区；2+16 profile 仍需真机或原厂 GPT 校验。
- 多机型规划见 [docs/MULTI_MODEL_FLASH_PLAN.md](docs/MULTI_MODEL_FLASH_PLAN.md)。
- 完整可刷 ZIP 需要各机型本地 `system/vendor/ramdisk/kernel` 大镜像；这些专有/设备镜像不放 GitHub。

### 重要安全 / 发布说明

- 不要上传专有 system/vendor/firmware dumps、原始 `UPDATE.APP`、MIUI/Honor APK 或第三方 root 管理器 APK。
- 不要公开 IMEI、序列号、ADB 公钥、Wi-Fi 密码、账号标识或原始未脱敏日志。
- 脚本是设备专项研究产物。运行前必须审阅并保留 boot/kernel/分区备份。
- 第三方模块和检测器只记录官方 URL 与 SHA-256，不分发二进制。
- **内核兼容性**：修改后的 p41 内核只在 LineageOS 17.1 GSI 与当前 MIUI 12 Global GSI 上验证过；可能**不**支持原厂 EMUI8。不要在没有完整备份的情况下把原厂完整固件刷到当前自定义 p41 + GSI 系统上。详见 `docs/KERNEL_MODIFICATIONS.md`。
- **责任边界**：本仓库仅为个人研究/证据记录。刷机、分区写入、内核编译、基带/NV/校准相关操作以及第三方二进制使用均由操作者自行承担全部风险。详见 `docs/DISCLAIMER.md`。

### 推荐阅读顺序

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
29. `docs/LOS17_RELEASE_INDEX.md`
30. `docs/REPOSITORY_ORGANIZATION.md`
31. `docs/MIUI12_RELEASE_INDEX.md`
32. `docs/STOCK_FIRMWARE_MODEL_INDEX.md`
33. `docs/RELATED_GITHUB_PROJECTS.md`
34. `docs/AUM_VARIANT_AND_STOCK_DIFFERENCES.md`

---

## English Version

> **Disclaimer:** This repository is a personal, sanitized research archive. It is not a flashing tutorial, finished ROM, support channel, or warranty. Anyone who copies, adapts, runs, or relies on anything here does so entirely at their own risk. The author and repository owner accept no responsibility for boot failure, baseband/IMEI/partition/kernel damage, data loss, or any other direct or indirect loss. See [docs/DISCLAIMER.md](docs/DISCLAIMER.md).

This is a GitHub-ready, sanitized collection of scripts, patches, documentation, and diagnostic notes for porting and repairing **Honor 7A / 荣耀畅玩 7A (AUM-AL00)**. The main repository tree contains original scripts, patches, notes, no-image framework ZIPs, and sanitized evidence. **Large images and finished archives are published in GitHub Releases**; see “Release Downloads” below. Releases contain only the explicitly listed LOS17.1 community images, current system-chain images, research kernels, the ReSukiSU manager, and saved patches. Stock full firmware packages, MIUI/Honor proprietary APKs, IMEI, serial numbers, ADB public keys, and Wi-Fi passwords are not published.

### Device and Environment

- Device: `HONOR AUM-AL00 / HWAUM-Q`, Honor 7A
- Current system: MIUI 12 Global GSI, Android 10 / SDK 29
- Vendor base: Honor EMUI 8.0.0.204(C00)
- Kernel: custom p41 (`3.18.66-g966d209`) with KernelSU/SUSFS compatibility work
- Root manager: ReSukiSU, `ksud 4.2.0-rc3`
- Memory: 2.7 GB RAM, zram 1.5 GB
- Known boot state: unlocked Bootloader / `orange` / `ro.debuggable=1` / SELinux Permissive

### Repository Contents

| Path | Content |
|---|---|
| `docs/` | Device profile, fix status, root detection audit, module compatibility, ADB dialog analysis, MIUI limitations, multi-model flashing design, audio/region/history notes |
| `tools/` | Original scripts and patches: diagnostic logging switch, hotspot bridge, WiFi compatibility patch, brightness/powerkey patches, kernel patch, telephony IMS boot helper, one-click flash framework |
| `evidence/` | Sanitized read-only diagnostics, detector log, checksums, class/string scan summaries |
| `MANIFEST.sha256` | SHA-256 checksum list for all packaged files |

### Intentionally Not in the Main Tree

- Large images are not stored in the main tree. See Releases below.
- Personal data: IMEI, serial number, Wi-Fi passwords, ADB keys, Xiaomi account information, phone numbers, emails, or raw unredacted logs.
- WSL virtual disk (`ext4.vhdx`) and full kernel source tree.

### Release Downloads

- MIUI12 READY CURRENT split release: `v1.0.0-aum-al00a-miui12-ready`  
  https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-aum-al00a-miui12-ready
- LOS17.1 images, final V3 all kernel, ReSukiSU manager, and saved patches: `v1.0.0-los17-archive`  
  https://github.com/369369him/honor7a-miui12-gsi-fixes/releases/tag/v1.0.0-los17-archive

### Verified Fixes / Features

- **WiFi compatibility**: framework-side cipher/key-management filtering for the old EMUI8 supplicant; verified with multiple fresh WPA/WPA2 personal hotspots.
- **Hotspot**: KernelSU module bridge + `wifi-service.jar` v6 rapid-restart race fix; user verified phone-to-phone hotspot connection and internet access, including password change while active.
- **Telephony / VoLTE**: `telephony-common.jar` subscription `-1` fix + `caf_ims_boot` IMS service override; dual SIM registration and real VoLTE calls verified.
- **Brightness**: MIUI/Huawei lights path physical floor fix; nonzero brightness floor verified.
- **GMS ANR**: Google Play services update stopped the restart/ANR loop.
- **Flashlight**: added device feature declaration to restore standard torch support.
- **Xmsf invalid device ID warning**: AppOps `READ_DEVICE_IDENTIFIERS=allow` for FindDevice; warning no longer appears without disabling WarningActivity.
- **DocumentsUI / file picker**: restored AOSP DocumentsUI to fix FlClash and generic SAF file picker.
- **Early boot log flood**: p41 kernel patch silences unsupported ART `membarrier` syscalls 283/389 and allows `logd.klogd` to read `/proc/kmsg`.
- **Diagnostic logging switch**: `diag_logctl` toggles early boot logging safely.
- **Camera**: MIUI camera depends on Xiaomi private vendor tag; Open Camera works for rear/front.

### Known Limitations / Unresolved Issues

- **SELinux is currently Permissive, not Enforcing.** This is a real runtime state caused by the MIUI 12 GSI + EMUI8 vendor compatibility chain (`sdfix5`), not a cosmetic spoof. See [docs/MIUI12_KNOWN_LIMITATIONS.md](docs/MIUI12_KNOWN_LIMITATIONS.md).
- Fingerprint enrollment is blocked because Settings lacks `ChooseLockPattern` / `ChooseLockPassword` activities.
- Default browser and default camera are unset; MIUI camera itself may crash on Xiaomi private vendor tag.
- Health app `com.mi.health` may still crash due to missing `libwcdb.so` inside its APK.
- Bootloader unlocked, `ro.debuggable=1`, `userdebug`, Permissive SELinux, KernelSU/ReSukiSU traces remain visible to strong root detectors.
- USB debugging authorization dialog does not appear on this GSI; see `docs/ADB_AUTH_DIALOG_ANALYSIS.md`.

### Multi-Model / One-Click Flash Framework

- The one-click framework lives in `tools/one_click_flash/` and is designed as **one tool framework + model/storage profiles + strict detection + matching images**, not one universal image for all models.
- The automatic expansion script now reads the current device GPT p55 End dynamically instead of hardcoding 32GB values, allowing both 3+32 and 2+16 layouts. The 2+16 profile still requires verification on a real 2+16 device or from its stock GPT.
- See [docs/MULTI_MODEL_FLASH_PLAN.md](docs/MULTI_MODEL_FLASH_PLAN.md) for the multi-model design.
- A complete flashable ZIP requires local per-model `system/vendor/ramdisk/kernel` images. These proprietary/device images are not published on GitHub.

### Important Safety / Publishing Notes

- Do **not** upload proprietary system/vendor/firmware dumps, original `UPDATE.APP`, MIUI/Honor APKs, or third-party root manager APKs to this repo.
- Do **not** publish IMEI, serial number, ADB public keys, Wi-Fi passwords, account identifiers, or raw unredacted logs.
- Scripts are device-specific research artifacts. Review before running; keep boot/kernel/partition backups.
- Third-party modules and detectors are referenced by official URL and SHA-256 only; binaries are not redistributed here.
- **Kernel compatibility:** the modified p41 kernel is validated for LineageOS 17.1 GSI and the current MIUI 12 Global GSI only. It may **not** boot or behave correctly with stock EMUI8; do not flash stock firmware over the current custom p41 + GSI setup without full backups. See `docs/KERNEL_MODIFICATIONS.md`.
- **No responsibility:** this is personal research/evidence only. Flashing, partition writes, kernel builds, baseband/NV/calibration operations, and use of third-party binaries are entirely at the operator's own risk. See `docs/DISCLAIMER.md`.

### Suggested Reading Order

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
29. `docs/LOS17_RELEASE_INDEX.md`
30. `docs/REPOSITORY_ORGANIZATION.md`
31. `docs/MIUI12_RELEASE_INDEX.md`
32. `docs/STOCK_FIRMWARE_MODEL_INDEX.md`
33. `docs/RELATED_GITHUB_PROJECTS.md`
34. `docs/AUM_VARIANT_AND_STOCK_DIFFERENCES.md`
