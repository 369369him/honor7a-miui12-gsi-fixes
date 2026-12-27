#!/system/bin/sh
# Full A1+A2 kernel acceptance: restore factory /vendor/default.prop so logd starts
# its normal klogd thread. The patched kernel must let logd.klogd read /proc/kmsg,
# consume logs, and sleep instead of spinning.
set -u
ORIG=/data/local/tmp/p1a_fix_20261225/vendor.default.prop.orig
LIVE=/vendor/default.prop
TEMP=/vendor/default.prop.restore
OLD=a07b1b10b27ec6d07ea96d25633c8da1e4ddf4a055b22eecd71d79fc7f072580
A2U=786e2fb9551a9bc93cfb89dc57623a9cd6906dc35f642f6623b295725c2e0edf
CTX=u:object_r:vendor_file:s0
echo "=== RESTORE FACTORY vendor/default.prop $(date '+%F %T %z') ==="
[ "$(id -u)" = 0 ] || { echo FAIL:not_root; exit 1; }
[ ! -e "$TEMP" ] || { echo FAIL:temp_exists; exit 1; }
[ "$(sha256sum "$ORIG" | cut -d' ' -f1)" = "$OLD" ] || { echo FAIL:backup_hash; exit 1; }
CUR=$(sha256sum "$LIVE" | cut -d' ' -f1)
[ "$CUR" = "$A2U" ] || { echo FAIL:live_not_expected_a2u current=$CUR; exit 1; }
mount -o remount,rw /vendor || { echo FAIL:remount_rw; exit 1; }
grep ' /vendor ' /proc/mounts | grep -q ' rw,' || { echo FAIL:not_rw; mount -o remount,ro /vendor; exit 1; }
cp "$ORIG" "$TEMP" || { echo FAIL:copy_temp; mount -o remount,ro /vendor; exit 1; }
chown root:root "$TEMP" && chmod 0600 "$TEMP" && chcon "$CTX" "$TEMP" || { echo FAIL:temp_meta; rm -f "$TEMP"; mount -o remount,ro /vendor; exit 1; }
[ "$(sha256sum "$TEMP" | cut -d' ' -f1)" = "$OLD" ] || { echo FAIL:temp_hash; rm -f "$TEMP"; mount -o remount,ro /vendor; exit 1; }
cmp -s "$ORIG" "$TEMP" || { echo FAIL:temp_cmp; rm -f "$TEMP"; mount -o remount,ro /vendor; exit 1; }
mv -f "$TEMP" "$LIVE" || { echo FAIL:rename; rm -f "$TEMP"; mount -o remount,ro /vendor; exit 1; }
sync
[ "$(sha256sum "$LIVE" | cut -d' ' -f1)" = "$OLD" ] || { echo FAIL:live_hash_after_restore; exit 1; }
[ "$(stat -c '%a %u:%g' "$LIVE")" = "600 0:0" ] || { echo FAIL:live_meta_after_restore; exit 1; }
[ "$(ls -lZ "$LIVE" | awk '{print $5}')" = "$CTX" ] || { echo FAIL:live_label_after_restore; exit 1; }
mount -o remount,ro /vendor || { echo FAIL:remount_ro; exit 1; }
grep ' /vendor ' /proc/mounts | grep -q ' rw,' && { echo FAIL:still_rw; exit 1; }
echo "LIVE sha=$(sha256sum "$LIVE" | cut -d' ' -f1) size=$(stat -c %s "$LIVE") mode=$(stat -c '%a %u:%g' "$LIVE") label=$(ls -lZ "$LIVE" | awk '{print $5}')"
echo "RESULT=FACTORY_VENDOR_PROP_RESTORED_RO $(date '+%F %T %z')"
exit 0
