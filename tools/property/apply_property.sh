#!/system/bin/sh
# Root-cause A2 low-risk experiment: disable futile logd klogd polling by setting
# the AOSP-documented ro.logd.kernel=false property in /system/build.prop.
# Preserves the original file byte-for-byte as build.prop.orig in staging and PC.
set -u
DB=/data/local/tmp/p1a_fix_20261225
ORIG=$DB/build.prop.orig
NEWSRC=/data/local/tmp/p1a_fix_build.prop.new
TEMP=/system/build.prop.new
LIVE=/system/build.prop
OLD_SHA=24c92c9f30422efb26e45edafcb655ddce75562e1da6b6e44fbc4e0253111ab1
NEW_SHA=3e9e4a1086248f6a4e2739a13ecf513c799e82e7db1f5a93bff840b4be9d9e84
CTX=u:object_r:system_file:s0
PHASE=PRECHECK
SWAPPED=0

rollback_live() {
  echo "ROLLBACK: restoring original /system/build.prop"
  if [ ! -f "$ORIG" ]; then echo "CRITICAL: original backup missing"; return 1; fi
  [ "$(sha256sum "$ORIG" | cut -d' ' -f1)" = "$OLD_SHA" ] || { echo "CRITICAL: backup hash mismatch"; return 1; }
  cp "$ORIG" "$TEMP" || { echo "CRITICAL: cp backup to temp failed"; return 1; }
  chown root:root "$TEMP" && chmod 0600 "$TEMP" && chcon "$CTX" "$TEMP" || { echo "CRITICAL: temp metadata failed"; return 1; }
  mv -f "$TEMP" "$LIVE" || { echo "CRITICAL: restore rename failed"; return 1; }
  sync
  echo "ROLLBACK_DONE live build.prop sha=$(sha256sum "$LIVE" | cut -d' ' -f1)"
  return 0
}

die() {
  echo "ERROR[$PHASE]: $1"
  if [ "$SWAPPED" -eq 1 ]; then rollback_live; echo "RESULT=FAILED_ROLLED_BACK"; exit 2; fi
  rm -f "$TEMP"
  sync
  mount -o remount,ro /system 2>/dev/null
  echo "RESULT=FAILED_BEFORE_CHANGE phase=$PHASE"
  exit 1
}

echo "=== P1A A2-U APPLY $(date '+%F %T %z') ==="
[ "$(id -u)" = 0 ] || die "not uid0"
[ -f "$LIVE" ] && [ -f "$ORIG" ] && [ -f "$NEWSRC" ] || die "missing live/orig/new source"
[ ! -e "$TEMP" ] || die "$TEMP already exists"
[ "$(sha256sum "$LIVE" | cut -d' ' -f1)" = "$OLD_SHA" ] || die "live build.prop is not expected original"
[ "$(sha256sum "$ORIG" | cut -d' ' -f1)" = "$OLD_SHA" ] || die "backup build.prop hash mismatch"
[ "$(sha256sum "$NEWSRC" | cut -d' ' -f1)" = "$NEW_SHA" ] || die "new build.prop staging hash mismatch"
[ "$(stat -c '%a %u:%g' "$LIVE")" = "600 0:0" ] || die "unexpected original mode/owner"
[ "$(ls -lZ "$LIVE" | awk '{print $5}')" = "$CTX" ] || die "unexpected original SELinux label"
grep -q '^ro\.logd\.kernel=' "$LIVE" && die "original already contains ro.logd.kernel"
tail -n 1 "$NEWSRC" | grep -qx 'ro\.logd\.kernel=false' || die "new file tail missing expected property"
echo "precheck OK: original sha=$OLD_SHA mode=0600 root:root label=$CTX; new sha=$NEW_SHA size=$(wc -c < "$NEWSRC" | tr -d ' ')"

PHASE=REMOUNT_RW
mount -o remount,rw /system || die "remount rw failed"
grep ' /system ' /proc/mounts | grep -q ' rw,' || die "/system not rw"
echo "/system rw: $(grep ' /system ' /proc/mounts | cut -d' ' -f4)"

PHASE=BUILD_TEMP
cp "$NEWSRC" "$TEMP" || die "cp new to /system temp failed"
chown root:root "$TEMP" || die "chown temp failed"
chmod 0600 "$TEMP" || die "chmod temp failed"
chcon "$CTX" "$TEMP" || die "chcon temp failed"
[ "$(sha256sum "$TEMP" | cut -d' ' -f1)" = "$NEW_SHA" ] || die "temp hash mismatch"
[ "$(stat -c '%a %u:%g' "$TEMP")" = "600 0:0" ] || die "temp mode/owner mismatch"
[ "$(ls -lZ "$TEMP" | awk '{print $5}')" = "$CTX" ] || die "temp label mismatch"
cmp -s "$TEMP" "$NEWSRC" || die "temp cmp mismatch"
# Prove prefix is byte-identical to original and only the appended line differs.
ORIG_SIZE=$(wc -c < "$ORIG" | tr -d ' ')
head -c "$ORIG_SIZE" "$TEMP" > "$DB/prop_prefix.check" || die "cannot extract prefix for comparison"
if ! cmp -s "$ORIG" "$DB/prop_prefix.check"; then rm -f "$DB/prop_prefix.check"; die "original prefix bytes changed in new file"; fi
rm -f "$DB/prop_prefix.check"
echo "temp verified: sha=$NEW_SHA mode=0600 root:root label=$CTX; first $ORIG_SIZE bytes identical to original"

PHASE=SWAP
sync
mv -f "$TEMP" "$LIVE" || die "replace rename failed"
SWAPPED=1
PHASE=VERIFY
[ "$(sha256sum "$LIVE" | cut -d' ' -f1)" = "$NEW_SHA" ] || die "live new hash mismatch"
[ "$(stat -c '%a %u:%g' "$LIVE")" = "600 0:0" ] || die "live new mode/owner mismatch"
[ "$(ls -lZ "$LIVE" | awk '{print $5}')" = "$CTX" ] || die "live new label mismatch"
cmp -s "$LIVE" "$NEWSRC" || die "live new cmp mismatch"
[ "$(sha256sum "$ORIG" | cut -d' ' -f1)" = "$OLD_SHA" ] || die "backup changed unexpectedly"
echo "active /system/build.prop verified: sha=$NEW_SHA size=$(stat -c %s "$LIVE") mode=0600 root:root label=$CTX; backup sha=$OLD_SHA"

PHASE=FINALIZE
sync
mount -o remount,ro /system || die "remount ro failed"
grep ' /system ' /proc/mounts | grep -q ' rw,' && die "/system still rw"
echo "/system ro: $(grep ' /system ' /proc/mounts | cut -d' ' -f4)"
echo "RESULT=INSTALLED_PENDING_REBOOT $(date '+%F %T %z')"
exit 0
