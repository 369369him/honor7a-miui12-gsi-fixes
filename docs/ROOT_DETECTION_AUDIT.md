# Root Detection Audit

Date: 2026-12-27. Device: Honor7A AUM-AL00, MIUI 12 Global GSI, ReSukiSU `ksud 4.2.0-rc3`, custom p41 with SUSFS compatibility layer.

## Detectors installed (not redistributed here)

| App | Package | Version | Official source | SHA-256 |
|---|---|---|---|---|
| Securify | `io.github.rabehx.securify` | `2.1.0-foss` | https://github.com/RabehX/Securify/releases/tag/v2.1.0 | `8f531882a37cdc8d900c4f222a068d13571f026a2ab7834fff0f81e6a8e1d5a2` |
| Native Root Detector | `com.reveny.nativecheck` | `7.7.0` | https://github.com/reveny/Android-Native-Root-Detector/releases/tag/v7.7.0 | `1033d24102af2632fe5c379e28c9ea9a20bc1d570e171ac3e50f8afd35fc4bd6` |
| SecurityRiskAndroid | `com.example.securitysample` | `1.0` (`v0.1.1` debug) | https://github.com/radito/SecurityRiskAndroid/releases/tag/v.0.1.1 | `48dd9aa14e99fcb690683fbd23ebaa67b8df2d9de733040b5d26d4a62b23165b` |

Securify SHA-256 matched the official `checksum.txt`.

## SecurityRiskAndroid result

Raw sanitized evidence: `evidence/root_detectors/SecurityRiskAndroid_log.txt`.

```text
SCORE=23
VERDICT=BLOCK
```

Score threshold from source: `>=8 BLOCK`, `>=4 WARNING`, else `CLEAN`.

### Detected signals and score contribution

| Signal | Points | Cause |
|---|---:|---|
| `KERNELSU_PROBE` | 6 | Modern KernelSU supercall / probe hit; `KERNELSU_SUPERCALL=DETECTED` is one contributor. |
| `DISK_ROOT_ARTIFACTS` | 5 | Root-only disk paths visible (`/data/adb`, `/data/adb/modules`, `/data/adb/ksu`, etc.). |
| `SUSPICIOUS_MAPS` | 5 | `/memfd:/jit-cache (deleted)` ART JIT cache; likely false positive from detector's conservative memfd rule. |
| `BOOTLOADER_UNLOCKED` | 3 | `ro.boot.flash.locked=0`, `ro.boot.verifiedbootstate=orange`. |
| `BUILD_PROPS` | 3 | `ro.debuggable=1`, `ro.adb.secure=0`, `ro.build.type=userdebug`, `ro.boot.selinux=permissive`. |
| `USB_DEBUGGING` | 1 | `init.svc.adbd=running`, USB config contains `adb`. |
| **Total** | **23** | **BLOCK** |

### Clean signals

The following were clean in the same run, showing that existing SUSFS/mount/maps hiding is effective for many classic traces:

```text
ROOT_PATHS=CLEAN
ROOT_MOUNTS=CLEAN
DEADBEEF_PROBE=CLEAN
SELINUX_INCONSISTENCY=CLEAN
MAPS_ARTIFACTS=CLEAN
MAPS_FILTERED=CLEAN
PROC_VIEW_MISMATCH=CLEAN
SMAPS_CONSISTENCY=CLEAN
DEBUGGER=CLEAN
LINKER_INLINE=CLEAN
GOT_PLT=CLEAN
JNI_TABLE=CLEAN
JVM_TABLE=CLEAN
MODULES=CLEAN
PACKAGE_RISK=CLEAN
PACKAGE_INCONSISTENCY=CLEAN
FRAMEWORK_RUNTIME=CLEAN
SUSPICIOUS_PROCESS=CLEAN
MEMORY_LIVE=CLEAN
MEMORY_DISK=CLEAN
```

## Interpretation

- Kernel-level hiding already covers mount/maps/proc/JNI/GOT/PLT well.
- The remaining major exposures are KernelSU modern supercall, `/data/adb` disk paths, and real device security posture (`orange`, `userdebug`, `Permissive`, ADB).
- `/memfd:/jit-cache` appears to be ART JIT cache, not a root artifact.
- Hardware attestation and Play Integrity cannot be solved by changing `ro.product.model` or `ro.build.fingerprint` alone.

## Hardening boundaries

1. Hide/suppress KernelSU modern supercall for untrusted UIDs at kernel level: requires kernel patch, not a normal module.
2. Hide `/data/adb*` paths for non-root/non-manager UIDs. The custom 3.18 SUSFS layer reached 9 features in V3 all (`docs/M4_SUSFS_VERIFICATION.md`), but upstream `ksu_susfs`/BRENE helper binaries are not compatible with this custom command interface, so configuration must use the matching custom interface/kernel support.
3. Disable USB debugging when not needed.
4. True `user`/`Enforcing`/locked posture requires rebuilding system/vendor and SELinux policy; high risk on this GSI+EMUI8 vendor combination.
