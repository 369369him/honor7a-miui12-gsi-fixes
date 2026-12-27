#!/system/bin/sh
# Deploy v2 wifi-service.jar (legacy wlan0 fallback + non-empty default SSID).
set -u
STAGED=/data/local/tmp/wifi-service.v6.jar
LIVE=/system/framework/wifi-service.jar
TMP=/system/framework/wifi-service.jar.v2.tmp
BACK=/data/local/tmp/hotspot_fix_backups
NEWSHA=83717e231d4953185dc68a9d85058cd7bdef8a10d1a886219b20ffca96e63328
OLDSHA=addd1c6a406d955cbe548d83da12e44d39054aef788a269ecf06c817694016fe
ORIGSHA=e1e946ce46f53bb20e10ac441e4268866e605695c78ff8a517f9074f085cfad6
echo "=== install wifi-service v6 $(date '+%F %T %z') ==="
[ "$(id -u)" = 0 ] || exit 1
[ "$(sha256sum "$STAGED" | cut -d' ' -f1)" = "$NEWSHA" ] || { echo FAIL staged_hash; exit 1; }
[ "$(sha256sum "$LIVE" | cut -d' ' -f1)" = "$OLDSHA" ] || { echo FAIL unexpected_live_hash; exit 1; }
[ "$(sha256sum "$BACK/wifi-service.jar.before_legacy_patch" | cut -d' ' -f1)" = "$ORIGSHA" ] || { echo FAIL original_backup; exit 1; }
cp -p "$LIVE" "$BACK/wifi-service.jar.v3_before_v6" || exit 1
sync
[ ! -e "$TMP" ] || { echo FAIL temp_exists; exit 1; }
mount -o remount,rw /system || { echo FAIL remount_rw; exit 1; }
grep ' /system ' /proc/mounts | grep -q ' rw,' || { mount -o remount,ro /system; exit 2; }
if cp "$STAGED" "$TMP" && chown root:root "$TMP" && chmod 0644 "$TMP" && chcon u:object_r:system_file:s0 "$TMP" && cmp -s "$STAGED" "$TMP"; then
    sync
    if mv -f "$TMP" "$LIVE"; then
        sync
        echo JAR_V6_INSTALLED
        ls -lZ "$LIVE"
        sha256sum "$LIVE"
        [ "$(sha256sum "$LIVE" | cut -d' ' -f1)" = "$NEWSHA" ] || { echo FAIL live_hash; mount -o remount,ro /system; exit 3; }
        [ "$(stat -c '%a %u:%g' "$LIVE")" = "644 0:0" ] || { echo FAIL live_meta; mount -o remount,ro /system; exit 3; }
    else
        echo FAIL rename; rm -f "$TMP"; mount -o remount,ro /system; exit 4
    fi
else
    echo FAIL staging_or_verify; rm -f "$TMP"; mount -o remount,ro /system; exit 5
fi
mount -o remount,ro /system || { echo FAIL remount_ro; exit 6; }
grep ' /system ' /proc/mounts | head -n1
for f in /data/dalvik-cache/arm64/system@framework@wifi-service.jar@classes.dex /data/dalvik-cache/arm64/system@framework@wifi-service.jar@classes.vdex; do
    if [ -e "$f" ]; then rm -f "$f" && echo "removed_cache $f"; fi
done
sync
exit 0
