# Reproduction Runbook (High-Level)

This is a **sanitized, high-level reproduction guide**, not a one-click flashing script. Before doing anything, read `docs/DISCLAIMER.md`, `docs/RESCUE_AND_BACKUPS.md`, and `docs/EXTERNAL_BINARY_PROVENANCE.md`.

The target is **HONOR AUM-AL00 only**. Do not apply to AUM-L29, AUM-TL00, LDN, ATU, or other models.

## Phase 0 — Prepare legal inputs and backups

Obtain and verify:

1. Stock EMUI8 `Atomu-AL00B 8.0.0.204(C00)` firmware (password `UPtools`).
2. MIUI 12 Global GSI `MIUI-12-Global_V12_0_1_0-GSI-Aonly.7z`.
3. AndyYan LOS17.1 `treble_arm64_avS` GSI (for TrebleApp/DocumentsUI donors).
4. Redmi 3S land MIUI12 package (for GuardProvider donor).
5. Kernel source `algphello/kernel_huawei_msm8937`, BakaSU `v4.2.0-rc3`, NDK r11c GCC 4.9 toolchain.

Before any write:

```text
Backup p41, p42, p43, vendor, system, userdata, persist (read-only), and /data/adb.
Record SHA-256 for every backup.
Confirm fastboot and TWRP rescue path.
```

## Phase 1 — Build kernel lineage

Order:

1. `V1`: BakaSU/ReSukiSU rc3 built-in manual hook, `KSU_VERSION=35171`, `HZ=300`, `HUAWEI_CFI` disabled, `LOCALVERSION=-g966d209`. Scripts: `tools/kernel/7a_build_tools/*`, `tools/kernel/run_v1.sh`.
2. `M3 / V2 P0`: apply `tools/kernel/v2_susfs_compat/` via `m3_susfs_p0.py`; `make_config_v2.py`; verify with `verify_v2.sh --noflash`.
3. `M4 / V3 all`: apply `tools/kernel/v3_susfs_compat/` via `m4_susfs_v3.py`; `make_config_v3.py`; verify with `verify_v3.sh all`.
4. `sdfix2/sdfix3`: apply `tools/kernel/sdfix/apply_sdfix2.py` and `apply_sdfix3.py`; build with `build_sdfix.sh`.
5. `sdfix5`: force runtime SELinux Permissive in `selinuxfs.c::sel_write_enforce()`; see `docs/KERNEL_HASHES.md` for expected image SHA.
6. `p1a`: apply `tools/kernel/p1a_kernel.patch` (`traps.c` silent `-ENOSYS` for 283/389, `printk.c` exact allow for `logd.klogd`).

Do not flash a kernel unless its target p41 and backup are verified.

## Phase 2 — Partition layout and base MIUI GSI

1. Expand `p54 system` to 4 GiB and rebuild `p55 userdata` as f2fs only after verified full backup.
2. Flash the extracted MIUI 12 Global raw/sparse system image.
3. Early boot fixes documented in `docs/HISTORY_TIMELINE.md` and `docs/HEALTHD_VINTF_ROOT_CAUSE.md`:
   - VNDK 26 compatibility;
   - `/vendor/etc/fstab.qcom` FBE removal;
   - `prop.default` / `plat_property_contexts`;
   - `manifest_healthd.xml`;
   - `plat_sepolicy.cil` WifiService property permission;
   - keymaster vendor property compatibility;
   - `/product` symlink / fstab fix;
   - `wifi-service.jar` `DataIntegrityChecker.update()` no-op.

## Phase 3 — Stable boot and ADB install

1. Boot with `sdfix3` / `sdfix5` kernel lineage.
2. Fix MIUI ADB install rejection as described in `docs/ADB_INSTALL_AND_GUARDPROVIDER.md`.
3. Install matching ReSukiSU manager (`com.resukisu.resukisu`, `ksud 4.2.0-rc3 / 35171`).

## Phase 4 — Device fixes after stable boot

Apply in this order:

1. Brightness:
   - linear `brightness >> 3`: `tools/brightness/patch_brightness_services.py`
   - physical floor 32/255: `tools/brightness/patch_brightness_floor.py`
2. WiFi:
   - generic cipher mask fix: `tools/wifi/patch_wifi_general_smali.py`
   - manual toggle wrapper: `tools/wifi/wpa_supplicant_honor7a.hotfix`
3. Camera: install Open Camera 1.57 from F-Droid; do not modify MIUI camera/vendor.
4. Telephony:
   - `tools/telephony/patch_telephony.py` for `subId=-1`
   - `tools/telephony/caf_ims_boot.sh` / `.rc` for `org.codeaurora.ims`
5. GMS ANR: update Google Play services to 26.49.34.
6. Flashlight: add `tools/flashlight/msm8937_64.xml`.
7. Xmsf warning: set AppOps `READ_DEVICE_IDENTIFIERS=allow` for `com.xiaomi.finddevice`; do not uninstall FindDevice.
8. DocumentsUI: extract from LOS17.1 GSI and install to `/system/priv-app/DocumentsUI/`.
9. P1:
   - rebuild ART boot image with `tools/boot_rebuild/*`
   - flash p1a kernel patch
10. Hotspot:
   - install `tools/hotspot_bridge/` module + `manifest_wifi_hostapd.xml`
   - derive `TrebleApp.racefix.apk` and `wifi-service.v6.jar` from external sources per `docs/HOTSPOT_V6_PATCH_NOTES.md`.

## Phase 5 — Verification

At minimum verify:

```bash
getprop sys.boot_completed
getenforce
su -c id
cmd package resolve-activity -a android.intent.action.OPEN_DOCUMENT -c android.intent.category.OPENABLE -t "*/*"
dumpsys wifi | grep -E "SSID|Supplicant state|mNetworkInfo"
dumpsys telephony.registry | grep -E "mVoiceRegState|mDataRegState"
lshal | grep -i hostapd
```

Also verify manual WiFi toggle, hotspot with a second phone, brightness, VoLTE, camera, flashlight, and no `logd.klogd` 100% CPU / no `Jit thread pool syscall 283` dmesg floods.

## Phase 6 — Rollback discipline

Always roll back in reverse order. Do not flash stock EMUI8 over the modified p41 + GSI state. See `docs/RESCUE_AND_BACKUPS.md`.
