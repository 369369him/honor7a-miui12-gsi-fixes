# Hotspot v6 Patch Notes

## Problem chain

The EMUI8 vendor had only legacy `/vendor/bin/hostapd`, no `android.hardware.wifi.hostapd@1.0::IHostapd/default` HIDL service. The MIUI Android 10 framework required that HIDL service and then tried to create a virtual AP interface through the vendor HAL, which failed with `Failed to create AP iface`.

## Three-part fix

1. KernelSU module `honor7a_hostapd_bridge` registers the phh `Hostapd` HIDL stub.
2. `/system/etc/vintf/manifest/manifest_wifi_hostapd.xml` declares the framework HIDL dependency.
3. Patched `wifi-service.jar` makes the framework reuse `wlan0` for legacy AP mode and fixes the rapid-restart race.

## `wifi-service.jar` lineage

| Version | SHA-256 | Notes |
|---|---|---|
| Before hotspot patch | `e1e946ce46f53bb20e10ac441e4268866e605695c78ff8a517f9074f085cfad6` | Generic WPA/WPA2 cipher-mask fix version. |
| v3 | `add1c6a406d955cbe548d83da12e44d39054aef788a269ecf06c817694016fe` | `createApIface` → `wlan0` fallback; empty SSID → `Honor 7A`; teardown calls `onSoftApInterfaceDestroyed`. First full AP success. |
| v6 | `83717e231d4953185dc68a9d85058cd7bdef8a10d1a886219b20ffca96e63328` | Adds rapid-restart race fix for password change / immediate reopen. Final user-verified version. |

The final `wifi-service.v6.jar` binary is **not** uploaded because it is a patched proprietary MIUI framework jar. `tools/wifi/deploy_wifi_service_v6.sh` verifies the expected hash and installs it only if the staged hash matches.

## Rapid-restart race

Observed failure before v6:

```text
hostapd AP-ENABLED, but a late (~7s) old STA destroyed callback arrives after HIDL add returns
→ client mode / AP backend torn down
→ no IP / no DHCP
```

Final v6, together with the derived `TrebleApp.racefix.apk` (`3886cc6f…8374f`), waits for stale `init hostapd` to stop before `addAccessPoint`, avoiding the stale callback teardown.

## User verification

- Another phone connected to the hotspot and reached the internet.
- Editing the hotspot password while active caused a clean restart; the other phone reconnected and still reached the internet.
- Client connection and internet access were verified by the user.

## Rollback

1. Disable/remove `/data/adb/modules/honor7a_hostapd_bridge`.
2. Remove `/system/etc/vintf/manifest/manifest_wifi_hostapd.xml`.
3. Restore the prior `wifi-service.jar` from a verified backup and remove dalvik-cache entries:
   ```text
   /data/dalvik-cache/arm64/system@framework@wifi-service.jar@classes.dex
   /data/dalvik-cache/arm64/system@framework@wifi-service.jar@classes.vdex
   ```
4. Reboot.
