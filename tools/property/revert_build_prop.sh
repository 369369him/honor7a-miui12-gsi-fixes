#!/system/bin/sh
# Restore original /system/build.prop after the ineffective appended-property trial.
set -u
DB=/data/local/tmp/p1a_fix_20261225
ORIG=$DB/build.prop.orig
LIVE=/system/build.prop
TEMP=/system/build.prop.restore
OLD=24c92c9f30422efb26e45edafcb655ddce75562e1da6b6e44fbc4e0253111ab1
CTX=u:object_r:system_file:s0
echo "=== RESTORE build.prop $(date '+%F %T %z') ==="
[ "$(id -u)" = 0 ] || { echo FAIL:not_root; exit 1; }
[ ! -e "$TEMP" ] || { echo FAIL:temp_exists; exit 1; }
[ "$(sha256sum "$ORIG" | cut -d' ' -f1)" = "$OLD" ] || { echo FAIL:backup_hash; exit 1; }
mount -o remount,rw /system || { echo FAIL:remount_rw; exit 1; }
cp "$ORIG" "$TEMP" || { echo FAIL:copy_temp; exit 1; }
chown root:root "$TEMP" && chmod 0600 "$TEMP" && chcon "$CTX" "$TEMP" || { echo FAIL:temp_meta; rm -f "$TEMP"; mount -o remount,ro /system; exit 1; }
[ "$(sha256sum "$TEMP" | cut -d' ' -f1)" = "$OLD" ] || { echo FAIL:temp_hash; rm -f "$TEMP"; mount -o remount,ro /system; exit 1; }
cmp -s "$ORIG" "$TEMP" || { echo FAIL:temp_cmp; rm -f "$TEMP"; mount -o remount,ro /system; exit 1; }
mv -f "$TEMP" "$LIVE" || { echo FAIL:rename; rm -f "$TEMP"; mount -o remount,ro /system; exit 1; }
sync
[ "$(sha256sum "$LIVE" | cut -d' ' -f1)" = "$OLD" ] || { echo FAIL:live_hash_after_restore; exit 1; }
[ "$(stat -c '%a %u:%g' "$LIVE")" = "600 0:0" ] || { echo FAIL:live_meta_after_restore; exit 1; }
[ "$(ls -lZ "$LIVE" | awk '{print $5}')" = "$CTX" ] || { echo FAIL:live_label_after_restore; exit 1; }
mount -o remount,ro /system || { echo FAIL:remount_ro; exit 1; }
grep ' /system ' /proc/mounts | grep -q ' rw,' && { echo FAIL:still_rw; exit 1; }
echo "LIVE sha=$(sha256sum "$LIVE" | cut -d' ' -f1) size=$(stat -c %s "$LIVE") mode=$(stat -c '%a %u:%g' "$LIVE") label=$(ls -lZ "$LIVE" | awk '{print $5}')"
echo "RESULT=RESTORED_ORIGINAL_RO $(date '+%F %T %z')"
exit 0
