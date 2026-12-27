# ADB Install Rejection and GuardProvider

## Symptom

On the MIUI 12 Global GSI port, ordinary `adb install -r` initially failed with:

```text
INSTALL_FAILED_USER_RESTRICTED: Install canceled by user
```

Logcat showed MIUI starting `com.miui.securitycenter/...AdbInstallActivity` for uid 2000 (shell), with permission checks reading `persist.security.adbinput`.

## Root cause

1. MIUI SecurityCenter blocked ADB installs by default.
2. `AdbInstallActivity` crashed with:
   ```text
   IllegalArgumentException: Unknown authority guard
   ```
   because the Erfan MIUI GSI lacked `com.miui.guardprovider`.

## Fix used on device

1. Backed up and edited:
   ```text
   /data/data/com.miui.securitycenter/shared_prefs/remote_provider_preferences.xml
   ```
   setting:
   ```xml
   <boolean name="security_adb_install_enable" value="true" />
   <boolean name="permcenter_install_intercept_enabled" value="false" />
   ```
   preserving owner/mode (`system:system 660`).
2. Added `/system/etc/init/zz_adbunlock.rc` to set on `post-fs-data`:
   ```text
   persist.security.adbinput=1
   persist.security.adbinstall=1
   persist.fastboot.enable=1
   ```
3. Extracted `GuardProvider.apk` v1.0.8 from the Redmi 3S land MIUI12 reference `system.img`, placed at:
   ```text
   /system/app/GuardProvider/GuardProvider.apk
   ```
   and rebooted.
4. `adb root` then `pm install` installed ReSukiSU manager; ordinary uid2000 `adb install -r` subsequently returned `Success`.

## Publishing boundary

`GuardProvider.apk` and the modified SecurityCenter XML are proprietary/user-specific and are **not** included here. This document records the mechanism and reversible steps only.
