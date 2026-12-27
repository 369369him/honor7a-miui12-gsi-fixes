# Honor7A Hostapd HIDL Bridge Build Notes

## What this module does

`honor7a_hostapd_bridge` registers the phh TrebleApp `Hostapd` HIDL stub as `android.hardware.wifi.hostapd@1.0::IHostapd/default`, so the MIUI Android 10 framework can use the vendor's legacy `/vendor/bin/hostapd` through a VINTF declaration.

It is one part of the hotspot fix. The complete working hotspot setup also requires the patched `wifi-service.jar` v6 (not redistributed here).

## Files included in this repository

```text
tools/hotspot_bridge/module.prop                # v3 module metadata
tools/hotspot_bridge/service.sh                 # late_start supervisor launcher
tools/hotspot_bridge/supervise.sh               # app_process64 keepalive loop
tools/hotspot_bridge/HostapdMain.smali          # minimal Java entry smali
tools/hotspot_bridge/HostapdMain.dex            # assembled 952-byte DEX
tools/hotspot_bridge/HostapdClientMain.smali    # diagnostic client
tools/hotspot_bridge/manifest_wifi_hostapd.xml  # VINTF framework fragment
tools/hotspot_bridge/deploy_hostapd_bridge.sh   # deployment script
tools/hotspot_bridge/hostapd_test.conf          # test AP config (placeholder password)
```

## External files not redistributed

| File | SHA-256 | How to obtain |
|---|---|---|
| `TrebleApp.apk` | `0efbfd58076690146f201cb58710e4dcc5ed84e938f387274be431f61df92fce` | Extract `/priv-app/TrebleApp/TrebleApp.apk` from AndyYan LOS17.1 `treble_arm64_avS` GSI. See `docs/EXTERNAL_BINARY_PROVENANCE.md`. |
| `TrebleApp.racefix.apk` | `3886cc6faef3efa37da2c2340450941ca1cb35b8a041b4d818efdc428818374f` | Derived from `TrebleApp.apk`; patched to stop/wait for stale init hostapd before HIDL `addAccessPoint`. Not uploaded as a third-party derivative APK. |
| `wifi-service.v6.jar` | `83717e231d4953185dc68a9d85058cd7bdef8a10d1a886219b20ffca96e63328` | Patched MIUI framework jar; not redistributed. See `docs/HOTSPOT_V6_PATCH_NOTES.md`. |

## Rebuilding `HostapdMain.dex`

From `HostapdMain.smali` using `smali-2.5.2.jar`:

```bash
java -jar smali-2.5.2.jar a -a 29 HostapdMain.smali -o HostapdMain.dex
```

Expected SHA-256:

```text
e4513011967d24fe3b875e8508d854850e2c996360903a6509f649a8dbd26ee3
```

## Runtime classpath used by `supervise.sh`

```text
$MODDIR/HostapdMain.dex
$MODDIR/TrebleApp.apk
/system/framework/wifi-service.jar
/system/framework/android.hidl.base-V1.0-java.jar
/system/framework/android.hidl.manager-V1.0-java.jar
```

Entry point:

```text
com.honor7a.hostapdbridge.HostapdMain
```

Basic bridge startup command:

```sh
app_process64 -Djava.class.path="$CP" /system/bin com.honor7a.hostapdbridge.HostapdMain
```

## VINTF fragment

`manifest_wifi_hostapd.xml` SHA-256:

```text
0e50bd2ce9c48b4c3d0841fa8c58f3fd0883f0a5d6ec5c63e3a1a7eaa05eb584
```

Install path:

```text
/system/etc/vintf/manifest/manifest_wifi_hostapd.xml
```

SELinux label:

```text
u:object_r:system_file:s0
```

## Verification

After installing the module, VINTF fragment, and patched `wifi-service.jar` v6:

```bash
lshal | grep -i hostapd
dumpsys wifi | grep -iE "SoftAp|hostapd|Failure"
```

Expected service:

```text
android.hardware.wifi.hostapd@1.0::IHostapd/default
```
