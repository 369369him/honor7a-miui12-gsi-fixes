# Region, Identity, and Low-RAM Notes

## Region / identity

Two separate layers should not be confused:

1. **Region / language / locale labels** are relatively easy to adjust via props or runtime settings.
2. **Device identity** (`manufacturer`, `model`, `fingerprint`, `vendor fingerprint`) is a GSI + vendor mix and should not be casually forced.

Recommended minimal cleanup:

```text
Keep: ro.miui.build.region=global
Align: ro.product.locale=zh-CN
       ro.product.locale.language=zh
       ro.product.locale.region=CN
       persist.sys.locale=zh-CN
Keep: ro.hw.country=cn
Keep: vendor/system fingerprint values as-is unless doing a full port rebuild
```

Do **not** simply set `ro.miui.build.region=cn` on a Global GSI; it changes labels, not the underlying ROM.

## Per-app virtual profile idea

A process-level hook framework (LSPosed / Zygisk native hook) could present virtual `Build.*`, `SystemProperties`, `Locale`, `ActivityManager.isLowRamDevice()` values only to whitelisted/blacklisted apps while leaving the real system untouched. This was analyzed but not implemented. It cannot bypass hardware key attestation or fix real bootloader/root posture.

## Low-RAM mode

Current device:

```text
ro.config.hw_low_ram=false
ro.config.low_ram=<unset>
zram0: 1.5 GB
```

AOSP low-RAM mode is global and controlled early at boot. Enabling it changes system-wide memory management, recents, launcher, and background policy. On this 2.7 GB device with zram already active, it was not enabled. Per-app `isLowRamDevice()` spoofing is possible only with a hook framework.
