# Why the USB Debugging Authorization Dialog Does Not Appear

Status: static analysis complete; final runtime branch confirmation requires a fresh logcat capture when `ro.adb.secure=1` is triggered.

## Observed behavior

On this MIUI 12 Global GSI + EMUI8 vendor device:

- Normal Android "Allow USB debugging?" dialog with Allow/Deny does not appear.
- Previously, ADB was made usable by adding the host public key to the phone's allowed list / using insecure ADB.
- Current known-good state:

```text
ro.adb.secure=0
ro.debuggable=1
adb_enabled=1
development_settings_enabled=1
SELinux=Permissive
```

When `ro.adb.secure=0`, adbd does not require RSA authorization, so no dialog is expected. When modules forced `ro.adb.secure=1`, adbd requested authorization but the UI still did not appear, leaving the host `unauthorized`.

## Static decompilation evidence

Pulled from device into a local analysis directory (not redistributed here):

```text
services.jar
framework-res.apk
MiuiSystemUI.apk
Settings.apk
framework.jar
```

### 1. `services.jar`

`com.android.server.adb.AdbDebuggingManager` exists and contains:

```text
createConfirmationIntent(...)
startConfirmation(...)
startConfirmationActivity(...)
startConfirmationService(...)
```

`startConfirmation()` reads two framework string resources:

```text
0x104015f  config_customAdbPublicKeyConfirmationComponent
0x1040160  config_customAdbPublicKeyConfirmationSecondaryUserComponent
```

From `framework-res.apk`, these resolve to:

```text
com.android.systemui/com.android.systemui.usb.UsbDebuggingActivity
com.android.systemui/com.android.systemui.usb.UsbDebuggingSecondaryUserActivity
```

`startConfirmationActivity()` calls `PackageManager.resolveActivity(intent, MATCH_DEFAULT_ONLY)` then `startActivityAsUser()`. If both Activity and Service fail, it logs:

```text
AdbDebuggingManager: unable to start customAdbPublicKeyConfirmation[SecondaryUser]Component ... as an Activity or a Service
```

### 2. `MiuiSystemUI.apk`

Manifest declares:

```xml
<activity
    android:name="com.android.systemui.usb.UsbDebuggingActivity"
    android:permission="android.permission.MANAGE_USB"
    android:excludeFromRecents="true"
    android:finishOnCloseSystemDialogs="true" />

<activity
    android:name="com.android.systemui.usb.UsbDebuggingSecondaryUserActivity"
    android:excludeFromRecents="true"
    android:finishOnCloseSystemDialogs="true" />
```

`UsbDebuggingActivity.onCreate()`:

- extends `miui.app.Activity`
- reads intent extras `fingerprints` and `key`
- if either is null, calls `finish()` immediately
- otherwise builds `miui.app.AlertDialog` with title/message/checkbox and OK/Cancel buttons
- positive/negative button calls `UsbDebuggingHelper.allowDebugging(isChecked, mKey)` or `denyDebugging()`
- `UsbDebuggingHelper` calls `ServiceManager.getService("adb")` as `android.debug.IAdbManager`

`miui.app.Activity` and `miui.app.AlertDialog` exist in baseline `miui.apk`, so the class is not simply missing.

## Most likely causes

1. **Activity resolution/launch fails on this GSI**
   - Component disabled, overlay replacement, or manifest/permission mismatch.
   - Expected log: `unable to start adb whitelist activity` or `unable to start customAdbPublicKeyConfirmation...`.
2. **Activity starts but crashes while creating MIUI dialog**
   - Theme/resource mismatch, `miui.app.AlertDialog` incompatibility, or SystemUI resource package mismatch.
   - Expected log: `AndroidRuntime FATAL EXCEPTION` with `UsbDebuggingActivity`, `Resources$NotFoundException`, `InflateException`, or `ClassNotFoundException`.
3. **adbd never enters authorization flow**
   - `ro.adb.secure=0` or key already authorized; no dialog by design.
4. **Confirmation deferred**
   - `AdbDebuggingManager` logs `Deferring adb confirmation until after vold decrypt` when `vold.decrypt=trigger_restart_min_framework`.

## Diagnostic commands

```powershell
adb logcat -c
# toggle USB debugging or reconnect host
adb logcat -b main,system -v time | Select-String "AdbDebuggingManager|UsbDebuggingActivity|ActivityTaskManager|AndroidRuntime|MiuiSystemUI|ClassNotFound|Resources"
```

On device:

```bash
getprop ro.adb.secure
getprop ro.debuggable
settings get global adb_enabled
settings get global development_settings_enabled
cmd package resolve-activity --brief -n com.android.systemui/com.android.systemui.usb.UsbDebuggingActivity
dumpsys package com.android.systemui | grep -i UsbDebugging
cmd overlay list
```

## Practical solutions

### Recommended (lowest risk)

Keep `ro.adb.secure=0` and avoid modules that globally reset it to `1`. This device already works reliably in that mode. If secure ADB is needed, manually add the host public key to `/data/misc/adb/adb_keys` instead of relying on the missing dialog.

### Proper UI fix

Depending on runtime logcat:

- If Activity is disabled: `pm enable --user 0 com.android.systemui/com.android.systemui.usb.UsbDebuggingActivity`.
- If overlay breaks component resolution: disable/fix the offending overlay.
- If manifest/exported/permission mismatch: patch and re-sign SystemUI or use a compatible SystemUI build.
- If MIUI dialog/theme crashes: replace `UsbDebuggingActivity` dialog implementation with AOSP `AlertDialog` or use a matching MIUI SystemUI package.

The full UI fix requires modifying signed system components and is higher risk than the allowlist/insecure-ADB workaround.
