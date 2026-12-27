# External Binary Provenance and Acquisition Guide

This repository intentionally does **not** redistribute proprietary firmware, system/vendor images, third-party APKs, patched framework jars, kernel images, ramdisk images, or device backups. This document records where to obtain comparable inputs and how to verify them.

## 1. Stock EMUI 8 firmware

```text
File: Atomu-AL00B 8.0.0.204(C00)_Firmware_8.0.0_r1_EMUI8.0_05014YRQ.zip
Source index: https://www.androidfirmwarefile.com/firmware/honor-7a-aum/
Download page: https://www.androidfirmwarefile.com/download/?id=116304&row=6
Outer ZIP MD5: 4223c5eac95ccc622eebd4b8c10a56e3
Outer ZIP password: UPtools
```

Use only for read-only extraction/reference on `AUM-AL00`. Do not flash over the current custom p41 + GSI setup.

## 2. MIUI 12 Global GSI (actual port target)

```text
File: MIUI-12-Global_V12_0_1_0-GSI-Aonly.7z
SourceForge folder: https://sourceforge.net/projects/berkay-gsi/files/MIUI/
Direct download: https://sourceforge.net/projects/berkay-gsi/files/MIUI/MIUI-12-Global_V12_0_1_0-GSI-Aonly.7z/download
Archive SHA-256: 6f257387288a3094288a4e3e90a677119a70747326685604d096c983a5783364
Extracted raw system SHA-256: 54f43b6e5572a8259df1eb524c116794354414f7dfe09a4c1d8a79aa13e57c95
Historical Gofile mirror: https://gofile.io/d/zvfsSHAK
```

## 3. LOS 17.1 GSI (baseline / donor for TrebleApp and DocumentsUI)

```text
File: lineage-17.1-20210808-UNOFFICIAL-treble_arm64_avS.img.xz
SourceForge download:
https://sourceforge.net/projects/andyyan-gsi/files/lineage-17.x/lineage-17.1-20210808-UNOFFICIAL-treble_arm64_avS.img.xz/download
xz SHA-256: 636a5d7aed365d909abb00f02aff3fc4c547d98cd338e1781118756b08b550ac
```

Extract and read-only mount the raw ext4 image:

```bash
xz -d lineage-17.1-20210808-UNOFFICIAL-treble_arm64_avS.img.xz
mkdir -p los_raw
mount -o ro,loop lineage-17.1-20210808-UNOFFICIAL-treble_arm64_avS.img los_raw
```

Expected donor files:

```text
los_raw/priv-app/TrebleApp/TrebleApp.apk
  SHA-256: 0efbfd58076690146f201cb58710e4dcc5ed84e938f387274be431f61df92fce

los_raw/priv-app/DocumentsUI/DocumentsUI.apk
  SHA-256: e8c453cd22e7296c460f97e8b1f8ecfafd92a925e9eed8cc58b42b6d7e962037
```

## 4. Redmi 3S land MIUI 12 package (GuardProvider donor)

```text
File: Miui12_Xiaomi.eu_20.5.14_land_Port_Rostislav89_AROMA.zip
Gofile: https://gofile.io/d/ot1EeqPV
Original AndroidFileHost fid: 4349826312261812391
AFH page: https://androidfilehost.com/?fid=4349826312261812391
ZIP SHA-256: 05ac9b142d0d5d40a48233c0ce2bbe157e7002bf02a9b95f21b6d66f0d8d55d5
```

Extract the land `system.img`, mount read-only, then locate `GuardProvider.apk` (package `com.miui.guardprovider`, version 1.0.8, 5,893,545 B). Deploy to `/system/app/GuardProvider/GuardProvider.apk` with `root:root 0644 u:object_r:system_file:s0`.

## 5. Third-party APKs with direct public links

```text
Open Camera 1.57:
https://f-droid.org/repo/net.sourceforge.opencamera_97.apk
SHA-256: 4a9c6d8c98d536e8858bb15c15aa405124e4190a23fe641e6e53cbeb35a930d9

Google Play services 26.49.34:
https://www.apkmirror.com/apk/google-inc/google-play-services/google-play-services-26-49-34-release/google-play-services-26-49-34-100400-1044288524-3-android-apk-download/
SHA-256: 76619825a8e0fb0fb40718c10357c5f59c82c57fd1356d52d5ce6041e2556c5b
```

## 6. Derived binaries with no public download

These are patched locally and **not** uploaded:

```text
TrebleApp.racefix.apk                 3886cc6faef3efa37da2c2340450941ca1cb35b8a041b4d818efdc428818374f
wifi-service.v6.jar                   83717e231d4953185dc68a9d85058cd7bdef8a10d1a886219b20ffca96e63328
services.jar final floor version      3bcd46e13e76e892a4956d4d12e04dab58ba9d7bef4ef8671b00fb5453d32c6d
telephony-common.jar v3               06b1783308516558499e53b970e3e07d61e9deb1ce15b4b800e04d3fc8a38229
boot-telephony-common.oat             1804ba5b610c76704fa866d4ffc71211a17d579c06d4aaa3a2e6e4d9127b1f76
kernel_p41_p1a_a1a2_v1.img            a35eb8fbc6cd1efe8769c99689b902d0b94667eb925c9709a938a0d813dfbe31
```

Acquisition/reproduction guidance:

- `TrebleApp.racefix.apk`: derive from the LOS17.1 `TrebleApp.apk` above; patch the `Hostapd` workflow to wait for stale `init hostapd` to exit before HIDL `addAccessPoint`.
- `wifi-service.v6.jar`: derive from MIUI `wifi-service.jar` after generic WPA/WPA2 cipher-mask fix, then apply legacy `wlan0` AP fallback and rapid-restart race fix. See `docs/HOTSPOT_V6_PATCH_NOTES.md`.
- `services.jar` floor: rebuild with `tools/brightness/patch_brightness_floor.py` from the original MIUI `services.jar`.
- `telephony-common.jar` v3: rebuild with `tools/telephony/patch_telephony.py`.
- Boot artifacts: rebuild with `tools/boot_rebuild/*` after deploying the patched `telephony-common.jar`.
- Kernel `p1a`: rebuild from the algphello 3.18 source + BakaSU rc3 + M3/M4 patches + `tools/kernel/p1a_kernel.patch`, plus the sdfix2/sdfix3/sdfix5 changes described in `docs/KERNEL_HASHES.md`.

## 7. Device-specific backups with no public source

p41/p42/p43 images, QCDT/DTB tail, vendor dumps, WifiConfigStore, appops.xml, SecurityCenter preferences, ADB keys, and full `/data` state are device-specific or private. Back them up from your own device before modifying anything; never publish them without full sanitization.
