#!/system/bin/sh
# Root-cause A2 low-risk experiment, attempt 2 on the actually-loaded
# /vendor/default.prop (its unique ro.logdumpd.enabled=0 is visible in getprop).
# Adds only ro.logd.kernel=false; system/build.prop was restored to original.
set -u
DB=/data/local/tmp/p1a_fix_20261225
ORIG=$DB/vendor.default.prop.orig
NEWSRC=/data/local/tmp/p1a_fix_vendor_default.prop.new
TEMP=/vendor/default.prop.new
LIVE=/vendor/default.prop
OLD_SHA=a07b1b10b27ec6d07ea96d25633c8da1e4ddf4a055b22eecd71d79fc7f072580
NEW_SHA=786e2fb9551a9bc93cfb89dc57623a9cd6906dc35f642f6623b295725c2e0edf
CTX=u:object_r:vendor_file:s0
PHASE=PRECHECK
SWAPPED=0

rollback_live() {
  echo "ROLLBACK: restoring original /vendor/default.prop"
  if [ ! -f "$ORIG" ]; then echo "CRITICAL: original backup missing"; return 1; fi
  [ "$(sha256sum "$ORIG" | cut -d' ' -f1)" = "$OLD_SHA" ] || { echo "CRITICAL: backup hash mismatch"; return 1; }
  cp "$ORIG" "$TEMP" || { echo "CRITICAL: cp backup to temp failed"; return 1; }
  chown root:root "$TEMP" && chmod 0600 "$TEMP" && chcon "$CTX" "$TEMP" || { echo "CRITICAL: temp metadata failed"; return 1; }
  mv -f "$TEMP" "$LIVE" || { echo "CRITICAL: restore rename failed"; return 1; }
  sync
  echo "ROLLBACK_DONE live vendor/default.prop sha=$(sha256sum "$LIVE" | cut -d' ' -f1)"
  return 0
}

die() {
  echo "ERROR[$PHASE]: $1"
  if [ "$SWAPPED" -eq 1 ]; then rollback_live; echo "RESULT=FAILED_ROLLED_BACK"; exit 2; fi
  rm -f "$TEMP"
  sync
  mount -o remount,ro /vendor 2>/dev/null
  echo "RESULT=FAILED_BEFORE_CHANGE phase=$PHASE"
  exit 1
}

echo "=== P1A A2-U VENDOR APPLY $(date '+%F %T %z') ==="
[ "$(id -u)" = 0 ] || die "not uid0"
[ -f "$LIVE" ] && [ -f "$ORIG" ] && [ -f "$NEWSRC" ] || die "missing live/orig/new source"
[ ! -e "$TEMP" ] || die "$TEMP already exists"
[ "$(sha256sum "$LIVE" | cut -d' ' -f1)" = "$OLD_SHA" ] || die "live vendor/default.prop is not expected original"
[ "$(sha256sum "$ORIG" | cut -d' ' -f1)" = "$OLD_SHA" ] || die "backup hash mismatch"
[ "$(sha256sum "$NEWSRC" | cut -d' ' -f1)" = "$NEW_SHA" ] || die "new staging hash mismatch"
[ "$(stat -c '%a %u:%g' "$LIVE")" = "600 0:0" ] || die "unexpected original mode/owner"
[ "$(ls -lZ "$LIVE" | awk '{print $5}')" = "$CTX" ] || die "unexpected original SELinux label"
grep -q '^ro\.logd\.kernel=' "$LIVE" && die "original already contains ro.logd.kernel"
tail -n 1 "$NEWSRC" | grep -qx 'ro\.logd\.kernel=false' || die "new file tail missing expected property"
echo "precheck OK: original sha=$OLD_SHA mode=0600 root:root label=$CTX; new sha=$NEW_SHA size=$(wc -c < "$NEWSRC" | tr -d ' ')"

PHASE=REMOUNT_RW
mount -o remount,rw /vendor || die "remount rw /vendor failed"
grep ' /vendor ' /proc/mounts | grep -q ' rw,' || die "/vendor not rw"
echo "/vendor rw: $(grep ' /vendor ' /proc/mounts | cut -d' ' -f4)"

PHASE=BUILD_TEMP
cp "$NEWSRC" "$TEMP" || die "cp new to /vendor temp failed"
chown root:root "$TEMP" || die "chown temp failed"
chmod 0600 "$TEMP" || die "chmod temp failed"
chcon "$CTX" "$TEMP" || die "chcon temp failed"
[ "$(sha256sum "$TEMP" | cut -d' ' -f1)" = "$NEW_SHA" ] || die "temp hash mismatch"
[ "$(stat -c '%a %u:%g' "$TEMP")" = "600 0:0" ] || die "temp mode/owner mismatch"
[ "$(ls -lZ "$TEMP" | awk '{print $5}')" = "$CTX" ] || die "temp label mismatch"
cmp -s "$TEMP" "$NEWSRC" || die "temp cmp mismatch"
ORIG_SIZE=$(wc -c < "$ORIG" | tr -d ' ')
head -c "$ORIG_SIZE" "$TEMP" > "$DB/vendor_prefix.check" || die "cannot extract prefix for comparison"
if ! cmp -s "$ORIG" "$DB/vendor_prefix.check"; then rm -f "$DB/vendor_prefix.check"; die "original prefix bytes changed in new file"; fi
rm -f "$DB/vendor_prefix.check"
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
echo "active /vendor/default.prop verified: sha=$NEW_SHA size=$(stat -c %s "$LIVE") mode=0600 root:root label=$CTX; backup sha=$OLD_SHA"

PHASE=FINALIZE
sync
mount -o remount,ro /vendor || die "remount ro /vendor failed"
grep ' /vendor ' /proc/mounts | grep -q ' rw,' && die "/vendor still rw"
echo "/vendor ro: $(grep ' /vendor ' /proc/mounts | cut -d' ' -f4)"
echo "RESULT=VENDOR_INSTALLED_PENDING_REBOOT $(date '+%F %T %z')"
exit 0
