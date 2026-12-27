# USB, SELinux, and Recovery Lessons

## USB enumeration

The factory `persist.sys.usb.config` contained:

```text
hisuite,mtp,mass_storage,adb,hdb
```

Depending on USB function selection, Windows could enumerate the device as HiSuite `VID_12D1&PID_107D` instead of ADB mode. This is not necessarily a dead ADB interface; check Windows PnP VID/PID and `adb devices` on all active ADB server ports (5037, 60254, 40368, 40369 have appeared historically).

## Recovery cmdline pitfall

The Qiku/TWRP ramdisk extracted from `123云盘.zip` had only:

```text
buildvariant=eng
```

Recovery boot fell back to eRecovery until p43 header cmdline was completed with hardware/bootdevice fields:

```text
androidboot.hardware=qcom
androidboot.bootdevice=7824900.sdhci
```

TWRP ramdisk payload itself was unchanged.

## EMUI recovery auto-restore

The Coolapk Honor 7A toolbox author warned that EMUI can automatically restore stock recovery after booting into the system unless the restore file is removed or blocked. This is a plausible reason a previously flashed TWRP appeared to disappear.

## SELinux boot chain

- Early `.config` lacked `CONFIG_SECURITY_SELINUX_DEVELOP` and `CONFIG_SECURITY_SELINUX_BOOTPARAM`.
- `sdfix4` enabled those options but user-space still switched to Enforcing.
- `sdfix5` forced `sel_write_enforce()` to keep runtime Permissive.
- KernelSU had a `selinux_hide` feature (`fake_status enforcing=1`) that can make detection views differ from real status; be careful not to confuse this with real Enforcing.
- `p1a` later fixed `logd.klogd` `/proc/kmsg` access and removed the need for `ro.logd.kernel=false`.

## Recovery entry

```text
Power off → unplug USB → hold Power + Volume Up → release on HONOR / "booting now"
```

With USB plugged in, Power + Volume Up may enter eRecovery instead. eRecovery exposes USB mass storage only; it does not provide `adb` or `fastboot`.
