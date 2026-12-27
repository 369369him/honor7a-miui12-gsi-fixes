# Module Compatibility Notes

These notes are about third-party root/hiding modules tested or inspected on this device. Their binaries are **not** included in this repository.

## Current device state (snapshot after last reboot)

```text
ReSuSFS               disabled
Zygisk Assistant      disabled
Zygisk Next           enabled
HMA-OSS Zygisk        enabled
Tricky Store OSS      enabled
honor7a_hostapd_bridge enabled
su_compat             enabled
selinux_hide          enabled
kernel_umount         enabled
```

Important: ReSuSFS and Zygisk Assistant were disabled because they globally set `ro.adb.secure=1`, `ro.debuggable=0`, `development_settings_enabled=0`, `adb_enabled=0`, and/or call `setenforce 1`, which conflicted with this GSI's ADB authorization workflow.

## Local kernel/SUSFS compatibility probe

Probed with upstream userspace helper binaries pushed temporarily to `/data/local/tmp` and removed afterward:

```text
BRENE susfs show version:
[-] CMD: '0x555e1', SUSFS operation not supported, please enable it in kernel

BRENE susfs show enabled_features:
[-] CMD: '0x555e2', SUSFS operation not supported, please enable it in kernel

sidex15 ksu_susfs show version:
[-] Requires susfs v1.5.3+
```

Conclusion: the p41 custom 3.18 SUSFS compatibility layer completed **9 features** in V3 all (`51 PASS / 0 FAIL`, see `docs/M4_SUSFS_VERIFICATION.md`) and later MIUI/p1a kernels descend from that lineage. However, the later probe with upstream `sidex15/susfs4ksu-module` and BRENE helper binaries showed they do **not** match this custom kernel/userspace command interface (`Requires susfs v1.5.3+` / `SUSFS operation not supported`). So upstream helper-based modules cannot simply be dropped in; internal `ksud` custom-interface features and upstream helper compatibility are different things.

## Sorted module list and SHA-256

Order = research/adaptation priority, not "install now".

| # | Module | Version | SHA-256 | Compatibility |
|---|---|---|---|---|
| 01 | sidex15/susfs4ksu-module | `v1.5.2+_R28` | `abcd6bf456ea8189298d9e496faa440201d90e4f0bd93b83c0527589001c9376` | Upstream helper binary incompatible with custom 3.18 SUSFS command interface; do not assume it works. |
| 02 | rrr333nnn333/BRENE | `v0.0.79` | `9dec830f5e9bb4f256d48c87b12b4c9a9ae10c6b87951b1f89b4d29d3fd52abc` | Install aborts on version detection; will not bootloop because it does not install. |
| 03 | ahmed-alnassif/ReSuSFS | `v26.10.23` | `e09e71645170f715c3ce98ce74aa0f17fa1faba3e9533862010e905260e6dd34` | Installed then disabled; incompatible global props/settings/SELinux behavior. |
| 04 | Dr-TSNG/ZygiskNext | `1.5.3` | `186a0a26c9fcb895af1954b42de831433c23d72d1bd0758b986069154359db67` | Installed/enabled; framework only. |
| 05 | snake-4/Zygisk-Assistant | `v2.1.4` | `9eca30a269dc676a66f67a9339185dee55cccd47dc1fc8eeea5416124626d67a` | Installed then disabled; globally resets `ro.adb.secure` and debug props. |
| 06 | frknkrc44/HMA-OSS Zygisk | `oss-179` | `c7b99d668db58bb0acb51cbb01859b8c7736b978957d4dcad83bd177edb65e4d` | Installed/enabled; hides app list only; no effect on current detector score. |
| 07 | beakthoven/TrickyStoreOSS | `v3.1.0` | `f1df8a04d2d020b9c4dda304d22c69ac62be8bdd6187a7bf0a3b94ec2152c9c3` | Installed/enabled; key attestation only; does not hide root traces. |
| 08 | 5ec1cff/TrickyStore | `v1.4.1` | `2f5e73fcba0e4e43b6e96b38f333cbe394873e3a81cf8fe1b831c2fbd6c46ea9` | Not installed; shares `id=tricky_store` with OSS build. |
| 09 | XiaoTong6666/FuseHide | `v249` | `00336676f32d6e58c330bffbfa3c0a8b78139b1d4402ae0d8e153aae5d9a98a7` | Not installed; Android 12+ only, device is Android 10. |

See `evidence/root_detectors/module_order_readme.md` for the original Chinese order notes.
