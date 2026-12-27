# M4 / V3 all SUSFS Verification

## Scope

M3/V2 implemented four P0 SUSFS features on the custom 3.18 compatibility layer:

```text
SUS_PATH
SUS_KSTAT
SPOOF_UNAME
HIDE_KSU_SUSFS_SYMBOLS
```

M4/V3 added five more:

```text
ENABLE_LOG
SPOOF_CMDLINE_OR_BOOTCONFIG
SUS_MAP
SUS_MOUNT
OPEN_REDIRECT
```

The final merged kernel `kernel_p41_7a_ksu_v3_all.img` enabled all 9 features and passed **51 PASS / 0 FAIL**.

## Final V3 all provenance

```text
kernel_p41_7a_ksu_v3_all.img SHA-256:
f8213e587c9707a704cb55c97daa99f43cafee3b652fb2b94253ac68480b8e69
Size: 58,720,256 B
```

The final MIUI 12 Global GSI p41 kernel later descended from this V3 all base, with additional sdfix2/sdfix3/sdfix4/sdfix5 and p1a patches. Therefore:

- **V3 all 9 SUSFS features** were verified on the LOS17.1 GSI stage.
- **The later MIUI/p1a kernel lineage** inherits the custom 3.18 SUSFS work, plus sdfix/p1a, but is not a byte-identical V3 all image.
- Upstream `sidex15/susfs4ksu-module` helper binaries (`ksu_susfs_arm64`) and BRENE `susfs` helper were probed later and reported unsupported/version mismatch. That means **upstream userspace helper compatibility is not guaranteed**; it does not negate the earlier custom `ksud` 9-feature verification on V3 all.

## Individual M4 feature results

| Feature | Result | Key observation |
|---|---:|---|
| `ENABLE_LOG` | 32 PASS | Default dmesg `susfs:[` = 0; toggling on emitted `susfs_set_uname` lines; toggling off stopped new lines. |
| `SPOOF_CMDLINE_OR_BOOTCONFIG` | 33 PASS | `/proc/cmdline` spoofed to test string; `uname` unchanged; reboot restored original cmdline. |
| `SUS_MAP` | 33 PASS | App uid 10123 hit 1→0, total 7→6; root still saw hit 1; `/proc/<pid>/smaps` also clean. |
| `SUS_MOUNT` | 41 PASS | Fake `mnt_id` `2000000000` in su domain; normal mounts unaffected; shell three mount tables clean while su still saw them. |
| `OPEN_REDIRECT` | 36 PASS | scheme 2 shell read `REDIRECTED_CONTENT`, su read `ORIGINAL_CONTENT`; scheme 0 redirected both. |
| V3 all merged | 51 PASS / 0 FAIL | 9 features active; reboot reset state cleanly; no fatal dmesg errors. |

## Build / verify commands (historical)

```bash
# WSL / PowerShell wrapper from the original workspace:
wsl -d Ubuntu-22.04 -u root -- bash <WORK_ROOT>/kernel-build/run_v3.sh all

# Verification script (supports --noflash):
bash <WORK_ROOT>/kernel-build/7a/verify_v3.sh all
```

Scripts in this repository:

```text
tools/kernel/run_v3.sh
tools/kernel/7a_build_tools/m4_susfs_v3.py
tools/kernel/7a_build_tools/make_config_v3.py
tools/kernel/7a_build_tools/stage3_susfs_build.sh
tools/kernel/7a_build_tools/verify_v3.sh
tools/kernel/7a_build_tools/build_maps_probe.sh
tools/kernel/7a_build_tools/maps_probe.c
tools/kernel/v3_susfs_compat/susfs/*
```

## Testing caveats

- `grep -i ksu` is invalid for kallsyms verification because it matches `checksum`; use case-sensitive substring matching for `ksu_`, `susfs_`, `kernelsu`, `escape_to_root`, `escape_with_root`, `setup_ksu_cred`.
- SUSFS path/kstat/cmdline/redirect markers live in kernel memory and reset on reboot unless reapplied by configuration.
- M5 real banking/Play Integrity comparison was not performed on the V3 all stage; later SecurityRiskAndroid results are documented separately in `docs/ROOT_DETECTION_AUDIT.md`.
