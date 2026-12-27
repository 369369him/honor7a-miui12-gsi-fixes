# LOS 17.1 + MIUI Modules Branch: Historical Lessons

This branch was an experiment on LineageOS 17.1 GSI to obtain MIUI Home / Gallery / Notes / freeform experience. It is **not the current MIUI 12 Global GSI system**. It is documented only as reusable engineering lessons.

## Meta-module and MiuiCore bootloops

- `meta-overlayfs` 1.3.1 used read-only overlayfs lowerdir behavior unsupported on 3.18 (`fsopen mount failed: Function not implemented`), so MiuiCore was not actually mounted.
- `magic_mount_rs` worked, which made MiuiCore take effect and exposed further incompatibilities.
- Newer MiuiCore appended `libmiui_runtime.so nopreload` to `/system/etc/public.libraries.txt`; Android 10 linker does not understand `nopreload`, causing 32-bit zygote bootloop.
- Removing `nopreload` exposed `libmiui_runtime.so` dependencies missing in Android 10 (`android::base::ShouldLog(...)`), causing zygote64 abort.
- MiuiCore v4.11 vendor branch overwrote `/vendor/etc/audio_policy_configuration.xml` with 0 bytes → audioserver crash loop. A sanitized v4.11-fix disabled the vendor branch, removed fake placeholder libs, and restricted the 64-bit public library list.

## IMS / RescueParty shutdown

- `org.codeaurora.ims` bundled its own `libgui.so`/`libui.so`; system lib mismatch (`GraphicBuffer::lockAsync`) caused `com.android.phone` crashes every ~2 seconds.
- Android RescueParty escalated to FACTORY_RESET / recovery shutdown.
- Fix without changing APK signature: rename duplicate bundled libraries in `/data/app/.../lib/arm64/` using equal-length names (`libui.so` → `lixui.so`) and update internal references. This prevents ELF size offset changes.
- Reinstalling or updating the IMS APK requires reapplying the patch.

## vold LEGACY_STORAGE loop

- Package-level `appops set <pkg> LEGACY_STORAGE allow` and uid-level Android 10 PermissionPolicyService defaults disagreed.
- `StorageManagerService` repeatedly remounted UIDs and drove `vold` to ~86% CPU.
- Fix: reset package-level allow to `default`, and remove/comment LEGACY_STORAGE statements from MiuiCore/MiuiHome module service scripts.

## Publishing boundary

Do **not** upload MiuiCore ZIPs, MiuiHome/Gallery/Notes APKs, IMS APKs, modified `public.libraries.txt`, original `runtime-permissions.xml`, platform signing keys, or module `post-fs-data.sh`/`customize.sh`/`service.sh` trees. This repository keeps only the written lessons and our own sanitized script/patch logic where applicable.
