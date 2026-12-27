# BatteryService / healthd / VINTF Root Cause

## Symptom during MIUI 12 Global GSI boot development

```text
BatteryService: NoSuchElementException: No IHealth service instance among [default, backup]
```

This repeated roughly every 9 seconds and prevented system_server from completing early boot.

## Incorrect early hypotheses

- "healthd is not running" — false; `init.svc.healthd=running` and the ramdisk healthd service was present.
- "`lshal` showing health HAL `N/A` means HAL is not registered" — false; shell was denied `find hal_health_hwservice`, so `lshal` results were misleading.
- "Only `healthd.rc` startup order is wrong" — false.

## Actual root cause

MIUI Android 10 `BatteryService` asks `getRawServiceInternal("android.hardware.health@2.0::IHealth", "backup")`. Android 10 HIDL `getTransport()` checks the VINTF manifest before calling `sm->get()`. The EMUI8 vendor manifest contained only `health@1.0`; the MIUI GSI lacked `/system/etc/vintf/manifest/manifest_healthd.xml` declaring `android.hardware.health@2.0::IHealth/backup` hwbinder. The transport lookup returned empty, so `getService` returned null without ever looking up the registered service.

## Fix

Add a VINTF manifest fragment declaring the `health@2.0::IHealth` / `backup` hwbinder service using the LOS17.1 reference manifest (305 B). After integration in v16, `No IHealth` errors dropped to zero and boot advanced past BatteryService.

## Adjacent finding

Repeated `libc: Access denied finding property "hwservicemanager.ready"` and `Waiting for hwservicemanager.ready` were from shell/lmkd lacking `hwservicemanager_prop` allow, not from healthd. Later CIL additions allowed specific system_server/vendor reads.

## Publish boundary

The exact manifest fragment is small and generic but derived from LineageOS/Android VINTF definitions; it was not included as a standalone file in this repository. The mechanism and verification steps are documented here.
