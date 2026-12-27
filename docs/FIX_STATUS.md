# Fix Status

Status legend: **Verified** = tested on device; **Workaround** = usable but not native/ideal; **Known issue** = unresolved; **Research** = documented but not deployed.

| Area | Status | Summary |
|---|---|---|
| WiFi connection | Verified | Framework-side cipher/key-management filtering fix for old EMUI8 supplicant; fresh hotspots and auto-reconnect verified. |
| WiFi manual toggle | Verified | Wrapper waits for `sysfs wlan0`, triggers driver start, then execs original supplicant. |
| Hotspot | Verified | `honor7a_hostapd_bridge` + `wifi-service.jar` v6 fixes HIDL registration and rapid-restart race; user verified client internet access and password change while active. |
| Telephony / SIM | Verified | `telephony-common.jar` fixes `subId=-1` URI crash; dual SIM `LOADED,LOADED` and stable `com.android.phone`. |
| VoLTE | Verified | `caf_ims_boot` override sets `org.codeaurora.ims` after boot; real VoLTE calls verified. |
| Brightness | Verified | `services.jar` floor patch avoids near-black auto-brightness collapse; physical floor verified. |
| Flashlight | Verified | Device feature declaration restored torch behavior. |
| GMS ANR | Verified | Updated Google Play services stopped repeated ANR/restart loop. |
| Xmsf invalid device ID warning | Verified | AppOps `READ_DEVICE_IDENTIFIERS=allow` for FindDevice; warning stays gone without disabling WarningActivity. |
| DocumentsUI / file picker | Verified | AOSP DocumentsUI restored; generic `OPEN_DOCUMENT` / `GET_CONTENT` and FlClash file picker work. |
| Early boot logd storm / P1 | Verified | p41 kernel patch returns `-ENOSYS` for unsupported ART membarrier 283/389 and allows `logd.klogd` to read `/proc/kmsg`. |
| M3/M4 custom 3.18 SUSFS | Verified | V2 P0 4 features (23 PASS/0 FAIL) and V3 all 9 features (51 PASS/0 FAIL); later p41 lineage inherits this work plus sdfix/p1a. |
| Diagnostic logging switch | Verified | `diag_logctl on/off/status/restart` gates early boot loggers. |
| Camera | Workaround | MIUI camera relies on Xiaomi private vendor tag; Open Camera works for front/rear. |
| Fingerprint | Known issue | HAL online, but Settings lacks `ChooseLockPattern` / `ChooseLockPassword`; cannot set lockscreen credential or enroll. |
| Default browser / camera | Known issue | Unset; http/camera intents open chooser. |
| Health app | Known issue | `com.mi.health` can crash with missing `libwcdb.so` inside APK. |
| Notes / SoundRecorder permissions | Known issue | Runtime permissions may need manual grant. |
| Root hiding | Research | See `ROOT_DETECTION_AUDIT.md` and `MODULE_COMPATIBILITY.md`. |

## Backup / rollback principles

- Keep original boot/kernel, vendor, system, and `/data/adb/modules` backups before flashing or patching.
- Do not write to `modemst`, `persist`, NV, or calibration partitions.
- KernelSU module recovery: boot into recovery/TWRP or safe mode and remove/disable the offending directory under `/data/adb/modules/`.
