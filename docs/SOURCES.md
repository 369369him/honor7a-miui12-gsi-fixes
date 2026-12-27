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
```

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
- SUSFS4KSU original: https://gitlab.com/simonpunk/susfs4ksu
- sidex15 SUSFS module docs: https://github.com/sidex15/susfs4ksu-module/wiki

## Hardware references

- NXP TFA9872 datasheet: https://www.nxp.com/docs/en/data-sheet/TFA9872.pdf

## Checksums

See `evidence/root_detectors/downloads_manifest.tsv` for file sizes and SHA-256 values of the exact downloaded builds used during testing.
