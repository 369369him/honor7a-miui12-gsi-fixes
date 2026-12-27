# Project History Timeline

This is a sanitized, condensed timeline assembled from all local handoff documents and history summaries. It separates verified results from obsolete/overturned hypotheses.

## 2026-12-16 ~ 12-17: LOS 17.1 GSI rescue and V1 kernel root

- Device started on LineageOS 16/Android 9 with phh ADB root.
- LOS 17.1 GSI first booted after changing `ro.vndk.version` 27→26 and removing FBE from `/vendor/etc/fstab.qcom`.
- LOS brightness fix patched `/system/lib64/libandroid_servers.so` offset `0x69c18` (`ubfiz w8,w21,#4,#8` → `uxtb w8,w21`).
- APatch/KernelPatch 0.14.0 was tested and failed with bootloop/eRecovery; factory p41 restored. **Do not retry APatch on this device.**
- V1 BakaSU/ReSukiSU v4.2.0-rc3 built-in kernel root succeeded (`u:r:ksu:s0`, KSU_VERSION 35171).
- phh-su and `me.phh.superuser` were removed; GSI `phh-remotectl*`/`phh-on-*` components were retained because they are not phh-su.
- M0 baseline: `/proc/kallsyms` had ~230 KSU/kernelSU symbols; dmesg had KSU hook messages.
- M1 removed Zygisk modules `zygisksu`/`zygisk-sui` with backup.

## 2026-12-18: M3 P0 and M4 full SUSFS on 3.18

- M3 implemented a custom SUSFS v2.4.0 interface compatibility layer on 3.18.66: `SUS_PATH`, `SUS_KSTAT`, `SPOOF_UNAME`, `HIDE_KSU_SUSFS_SYMBOLS`; V2 image passed 23/0.
- M4 completed 5 additional features: `ENABLE_LOG`, `SPOOF_CMDLINE_OR_BOOTCONFIG`, `SUS_MAP`, `SUS_MOUNT`, `OPEN_REDIRECT`; V3 all passed 51/0.
- 3.18 SUSFS is **not upstream-supported**; it is a hand-written compatibility layer under `tools/kernel/v2_susfs_compat/` and `tools/kernel/v3_susfs_compat/`.
- The ReSukiSU manager UI covers 8/9 features; symbol hiding is compile-time always-on.

## 2026-12-19 ~ 12-22: LOS+MIUI module branch and MIUI 12 Global GSI port

- A separate LOS17.1 + MiuiCore/MiuiHome experiment was tried and later abandoned. Important lessons:
  - `meta-overlayfs` 1.3.1 used read-only overlayfs unsupported on 3.18; `magic_mount_rs` worked.
  - MiuiCore newer `public.libraries.txt` `nopreload` broke Android 10 linker.
  - MiuiCore v4.11-fix disabled vendor branch and excluded unsafe libraries.
  - IMS `org.codeaurora.ims` bundled `libui.so` caused RescueParty shutdown; fixed by renaming duplicate bundled libs without modifying APK signature.
  - `LEGACY_STORAGE` appop/uid mismatch caused vold remount loop; fixed by resetting package-level allow to default.
- MIUI 12 Global `V12.0.1.0.QCNMIXM` A-only GSI (Redmi 8 olive base) was selected as the port target.
- `system` partition expanded from ~2.47 GiB to 4 GiB; `userdata` rebuilt as f2fs.
- Early MIUI boot versions v1–v16 fixed SELinux CIL, property contexts, `prop.default`, `manifest_healthd.xml`, WifiService property permission, keymaster vendor property expectations, product symlink, wifi-service DataIntegrityChecker, etc.

## 2026-12-23: MIUI 12 Global GSI stable boot, ADB install, brightness/WiFi/camera

- `sdfix2`/`sdfix3` fixed sdcardfs invalid options (`default_normal`, `unshared_obb`) and SELinux panic; first stable MIUI boot.
- `sdfix5` forced runtime Permissive so HAL registration and Android ADB became stable.
- Qoder fixed MIUI ADB install rejection by adjusting SecurityCenter preferences, adding `zz_adbunlock.rc`, and adding `GuardProvider.apk` extracted from the Redmi 3S land reference. See `docs/ADB_INSTALL_AND_GUARDPROVIDER.md`.
- Brightness: first fixed linear `brightness >> 3`, then added physical floor 32/255 for nonzero auto brightness. See `tools/brightness/`.
- WiFi: generic `wifi-service.jar` cipher mask filtering fixed WPA/WPA2-PSK on old EMUI8 supplicant; wrapper `wpa_supplicant_honor7a` fixed manual WiFi toggle.
- Camera: MIUI camera crashed on Xiaomi private vendor tag `xiaomi.ai.asd.enabled`; standard Camera2 app Open Camera worked for front/rear.

## 2026-12-24 ~ 12-25: Telephony, VoLTE, hardware, Xmsf, DocumentsUI, diagnostics

- `telephony-common.jar` patched to ignore invalid `subId=-1`; phone process stable with dual SIM.
- `caf_ims_boot.sh`/`.rc` set `org.codeaurora.ims` as default IMS service after boot, enabling real VoLTE calls on both SIMs; DSDS single-active limitation remains.
- GMS ANR loop fixed by updating Google Play services to 26.49.34 and rebuilding old `app_chimera`.
- Flashlight fixed by adding `/system/etc/device_features/msm8937_64.xml` (`support_android_flashlight=true`).
- Sensors: 5 hardware sensors verified; no magnetometer/compass/gyroscope. Vibration driver responds but no physical feel; microphone skipped by user request; notification LED red/green works; fingerprint enrollment blocked by missing Settings password activities.
- Xmsf invalid device ID warning fixed with AppOps `READ_DEVICE_IDENTIFIERS=allow` for `com.xiaomi.finddevice`; WarningActivity restored enabled. Do not uninstall FindDevice.
- DocumentsUI from LOS17.1 added to fix FlClash SAF `OPEN_DOCUMENT` file picker.
- `diag_logctl` added to gate early boot logging scripts. See `tools/diagctl/`.
- Broad audit found P1 logd/JIT issue and Health app crash; P1 later split into A1/A2/B.

## 2026-12-25 ~ 12-26: P1 root cause and full fix

- Root cause B: missing `boot-telephony-common` artifacts caused `dex2oat failed to create a runtime (code 512)`. Fixed by rebuilding all 21 ART boot images with the patched telephony jar. See `docs/BOOT_REBUILD_PLAN.md` and `tools/boot_rebuild/`.
- Root cause A2: `logd.klogd` spin loop due to `/proc/kmsg` read denial. Initially mitigated by `ro.logd.kernel=false`, then permanently fixed in kernel.
- Root cause A1: Android 10 ART `membarrier` syscall 283/389 unsupported on 3.18 caused Huawei `do_ni_syscall` register dump floods. Fixed in p1a kernel by returning `-ENOSYS` quietly.
- New p1a kernel verified with both A1 and A2 fixed and no regression.

## 2026-12-26: Hotspot fix

- Root cause: framework required HIDL `android.hardware.wifi.hostapd@1.0::IHostapd/default`, vendor only had legacy hostapd.
- Implemented KernelSU `honor7a_hostapd_bridge` module, VINTF fragment, `wifi-service.jar` v6 legacy wlan0 AP fallback and rapid-restart race fix.
- User verified phone-to-phone hotspot connection and internet access, including password change while active.

## 2026-12-27: Audit, root detectors, module compatibility, GitHub package

- SecurityRiskAndroid reported `SCORE=23 VERDICT=BLOCK`; main signals were KernelSU supercall/probe, `/data/adb` disk artifacts, ART `/memfd:/jit-cache` conservative false positive, bootloader orange, userdebug/Permissive props, and USB debugging.
- Third-party detector apps and modules were downloaded and analyzed; incompatible or risky modules were disabled.
- USB debugging authorization dialog absence was traced statically through `services.jar`, `framework-res.apk`, and `MiuiSystemUI.apk`; see `docs/ADB_AUTH_DIALOG_ANALYSIS.md`.
- Sanitized GitHub-ready repository assembled and published.
