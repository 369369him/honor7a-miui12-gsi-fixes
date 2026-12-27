#!/system/bin/sh
# Deploy VINTF hostapd framework declaration + KernelSU hostapd bridge module.
# Every write target is verified; system remount is restored to ro even on error.
set -u
S=/data/local/tmp/hostapd_deploy
MOD=/data/adb/modules/honor7a_hostapd_bridge
VF=/system/etc/vintf/manifest/manifest_wifi_hostapd.xml
TMP=/system/etc/vintf/manifest/manifest_wifi_hostapd.xml.tmp
RC=0

echo "=== deploy module $(date '+%F %T %z') ==="
mkdir -p "$MOD" || exit 1
for f in module.prop service.sh HostapdMain.dex TrebleApp.apk; do
    cp "$S/$f" "$MOD/$f" || { echo "FAIL copy $f"; exit 1; }
done
chown root:root "$MOD" "$MOD"/* && chmod 0755 "$MOD" "$MOD/service.sh" && chmod 0644 "$MOD/module.prop" "$MOD/HostapdMain.dex" "$MOD/TrebleApp.apk"
sync
echo "MODULE_FILES:"
ls -laZ "$MOD"
sha256sum "$MOD/module.prop" "$MOD/service.sh" "$MOD/HostapdMain.dex" "$MOD/TrebleApp.apk"

echo "=== deploy VINTF fragment ==="
if [ -e "$VF" ] || [ -e "$TMP" ]; then
    echo "FAIL target or temp already exists; refusing to overwrite"
    exit 2
fi
mount -o remount,rw /system || { echo "FAIL remount rw"; exit 3; }
if ! grep ' /system ' /proc/mounts | grep -q ' rw,'; then
    echo "FAIL system not rw after remount"
    mount -o remount,ro /system
    exit 4
fi
TARGET_WRITTEN=0
cleanup() {
    if [ "$TARGET_WRITTEN" = 1 ]; then
        mount -o remount,ro /system
    fi
}
if cp "$S/manifest_wifi_hostapd.xml" "$TMP" && chown root:root "$TMP" && chmod 0644 "$TMP" && chcon u:object_r:system_file:s0 "$TMP" && cmp -s "$S/manifest_wifi_hostapd.xml" "$TMP"; then
    sync
    if mv -f "$TMP" "$VF"; then
        TARGET_WRITTEN=1
        sync
        echo "FRAGMENT_INSTALLED:"
        ls -lZ "$VF"
        sha256sum "$VF" /system/etc/vintf/manifest.xml
    else
        echo "FAIL rename fragment"
        RC=5
    fi
else
    echo "FAIL stage/verify temp fragment"
    rm -f "$TMP"
    RC=5
fi
mount -o remount,ro /system || { echo "FAIL remount ro"; RC=6; }
if grep ' /system ' /proc/mounts | grep -q ' rw,'; then echo "FAIL system still rw"; RC=7; fi
grep ' /system ' /proc/mounts | head -n 1
echo "DEPLOY_RC=$RC"
exit $RC
