# Third-party Sources and References

This repository does **not** redistribute third-party APKs, module ZIPs, Firmware, vendor images, or proprietary system files. It only records official source URLs and SHA-256 checksums for reproducibility.

## Base firmware archive used for research

```text
File:       Atomu-AL00B 8.0.0.204(C00)_Firmware_8.0.0_r1_EMUI8.0_05014YRQ.zip
Model:      HONOR AUM-AL00 / Atomu-AL00B, China All-Netcom (C00)
Build:      Android 8.0.0 / EMUI 8.0.0 / 8.0.0.204(C00)
Source index:  https://www.androidfirmwarefile.com/firmware/honor-7a-aum/
Download page: https://www.androidfirmwarefile.com/download/?id=116304&row=6
MD5:        4223c5eac95ccc622eebd4b8c10a56e3
Archive password: UPtools
```

Important: the outer ZIP uses WinZip AES encryption. The password is **uppercase `U`, uppercase `P`, lowercase `tools`** (`UPtools`). All-uppercase `UPTOOLS` is incorrect. This password applies to the original firmware archive only, not to the MIUI GSI archive.

## MIUI 12 Global GSI used for the port

```text
File:       MIUI-12-Global_V12_0_1_0-GSI-Aonly.7z
Inner image: ErfanGSIs/output/MIUI-12-Global_V12_0_1_0-Aonly-10-20201222-ErfanGSI-YuMiGSIs.img
Variant:    MIUI 12 Global V12.0.1.0.QCNMIXM, Android 10 / SDK 29, A-only, system-as-root
Base donor: Redmi 8 / olive (used only as GSI source; drivers/kernel remain Honor7A)
SourceForge folder: https://sourceforge.net/projects/berkay-gsi/files/MIUI/
Download page:      https://sourceforge.net/projects/berkay-gsi/files/MIUI/MIUI-12-Global_V12_0_1_0-GSI-Aonly.7z/download
Archive SHA-256:    6f257387288a3094288a4e3e90a677119a70747326685604d096c983a5783364
Extracted raw image SHA-256:
            54f43b6e5572a8259df1eb524c116794354414f7dfe09a4c1d8a79aa13e57c95
```

Local mirror of the downloaded GSI/reference archive collection:

```text
https://gofile.io/d/zvfsSHAK
https://gofile.io/d/ot1EeqPV   # Redmi 3S land MIUI 12 port package
```

Redmi 3S land package original AndroidFileHost fid:

```text
https://androidfilehost.com/?fid=4349826312261812391
```

## Other downloaded / reference packages

- Open Camera 1.57 (F-Droid official repo):
  https://f-droid.org/repo/net.sourceforge.opencamera_97.apk
  SHA-256 `4a9c6d8c98d536e8858bb15c15aa405124e4190a23fe641e6e53cbeb35a930d9`
- Google Play services 26.49.34 (APKMirror download page):
  https://www.apkmirror.com/apk/google-inc/google-play-services/google-play-services-26-49-34-release/google-play-services-26-49-34-100400-1044288524-3-android-apk-download/
  SHA-256 `76619825a8e0fb0fb40718c10357c5f59c82c57fd1356d52d5ce6041e2556c5b`
- Coolapk Honor 7A toolbox / boot layout reference:
  https://www.coolapk.com/feed/9469409
- 4PDA partition expansion reference:
  https://4pda.to/forum/index.php?showtopic=936581&view=findpost&p=107133640
- GCC 4.9 toolchain repository used for kernel builds:
  https://github.com/LineageOS/android_prebuilts_gcc_linux-x86_aarch64_aarch64-linux-android-4.9 @ `5e030eafe024784a73cdf47e6936ac0dbfc763dc`

Do not flash the stock firmware package directly onto the currently patched device; it was used for read-only component/IMS reference.

## Root detection apps

- Securify: https://github.com/RabehX/Securify/releases/tag/v2.1.0
- Native Root Detector: https://github.com/reveny/Android-Native-Root-Detector/releases/tag/v7.7.0
- SecurityRiskAndroid: https://github.com/radito/SecurityRiskAndroid/releases/tag/v.0.1.1

## Root hiding / Zygisk / attestation modules

- sidex15/susfs4ksu-module: https://github.com/sidex15/susfs4ksu-module
- rrr333nnn333/BRENE: https://github.com/rrr333nnn333/BRENE
- ahmed-alnassif/ReSuSFS: https://github.com/ahmed-alnassif/ReSuSFS
- Dr-TSNG/ZygiskNext: https://github.com/Dr-TSNG/ZygiskNext
- snake-4/Zygisk-Assistant: https://github.com/snake-4/Zygisk-Assistant
- frknkrc44/HMA-OSS: https://github.com/frknkrc44/HMA-OSS
- beakthoven/TrickyStoreOSS: https://github.com/beakthoven/TrickyStoreOSS
- 5ec1cff/TrickyStore: https://github.com/5ec1cff/TrickyStore
- XiaoTong6666/FuseHide: https://github.com/XiaoTong6666/FuseHide

## Kernel / root stack references

- KernelSU: https://github.com/tiann/KernelSU
- ReSukiSU: https://github.com/ReSukiSU/ReSukiSU
- BakaSU (root base used for built-in `v4.2.0-rc3`): https://github.com/Baka-SU/BakaSU
- Honor 7A 3.18.66 kernel source actually used: https://github.com/algphello/kernel_huawei_msm8937 @ `0efcbca1244c13e9c30164ee8c74ffb403277d9c`
- SUSFS4KSU original: https://gitlab.com/simonpunk/susfs4ksu
- sidex15 SUSFS module docs: https://github.com/sidex15/susfs4ksu-module/wiki

## Device trees and related platform references

- `algphello/android_device_honor_msm8937_64` (TWRP/partition reference): https://github.com/algphello/android_device_honor_msm8937_64
- `algphello/android_device_honor_AUM-L29` (AUM-L29 device tree reference): https://github.com/algphello/android_device_honor_AUM-L29
- `hw8937` organization (kernel/TWRP/Halium/local_manifests/lk2nd research): https://github.com/hw8937
- `QiTianCatKiss/kernel_huawei_enjoy8_msm8937` (Enjoy 8 3.18-stable hook/packaging reference only): https://github.com/QiTianCatKiss/kernel_huawei_enjoy8_msm8937
- `Huawei-Y6-2018-ATU-L21` (same-SoC ATU-L21 reference): https://github.com/Huawei-Y6-2018-ATU-L21
- `LineageOS/android_device_xiaomi_land` (Redmi 3S same-SoC init/USB reference): https://github.com/LineageOS/android_device_xiaomi_land
- `LineageOS/android_kernel_xiaomi_msm8937`: https://github.com/LineageOS/android_kernel_xiaomi_msm8937
- `erfanoabdi/ErfanGSIs` and `phhusson/treble_experimentations`: https://github.com/erfanoabdi/ErfanGSIs , https://github.com/phhusson/treble_experimentations
- `FrostI7Alex/linux-huawei-aum` and `msm89x7-mainline/linux` (research only): https://github.com/FrostI7Alex/linux-huawei-aum , https://github.com/msm89x7-mainline/linux

## MIUI ADB install / authorization research references

Investigated, not redistributed:

- https://leadroyal.cn/p/1189/
- https://gist.github.com/the-eric-kwok/19b378d5ff0b02271a8307b144a4db35
- https://magisk.dev/modules/enable-miui-adb/

See `docs/KERNEL_MODIFICATIONS.md` for the compatibility warning: the modified p41 kernel is validated for LineageOS 17.1 GSI and the current MIUI 12 Global GSI, **not** for stock EMUI8.

## Hardware references

- NXP TFA9872 datasheet: https://www.nxp.com/docs/en/data-sheet/TFA9872.pdf

## Checksums

See `evidence/root_detectors/downloads_manifest.tsv` for file sizes and SHA-256 values of the exact downloaded builds used during testing.
