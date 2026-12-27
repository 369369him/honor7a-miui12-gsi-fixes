#!/system/bin/sh
# Phase D installer: staged, verified, rollback-capable replacement of the arm64
# ART boot image. Writes /system ONLY after C1/C2 passed. Keeps the old arm64
# directory on /system as a rename-back backup until final acceptance.
set -u
BASE=/data/local/tmp/boot_rebuild_20261225
CAN=$BASE/new/candidate
SRC=$CAN/arm64
FW=/system/framework
NEWDIR=$FW/arm64.new
OLDDIR=$FW/arm64.pre_rebuild_20261225
NEWVDEX=$FW/boot-telephony-common.vdex
CTX=u:object_r:system_file:s0
PHASE=PRECHECK
SWAPPED=0

rollback_swap() {
  echo "ROLLBACK: restoring original arm64 directory"
  if [ -d "$FW/arm64" ] && [ ! -L "$FW/arm64" ]; then
    mv "$FW/arm64" "$NEWDIR" || { echo "CRITICAL: cannot move new dir aside"; return 1; }
  fi
  if [ -d "$OLDDIR" ]; then
    mv "$OLDDIR" "$FW/arm64" || { echo "CRITICAL: cannot restore old dir"; return 1; }
  else
    echo "CRITICAL: old backup dir missing"
    return 1
  fi
  rm -f "$NEWVDEX"
  sync
  echo "ROLLBACK_DONE original arm64 restored; new dir preserved at $NEWDIR for diagnosis; telephony top-level vdex removed"
  return 0
}

die() {
  echo "ERROR[$PHASE]: $1"
  if [ "$SWAPPED" -eq 1 ]; then
    rollback_swap
    echo "RESULT=FAILED_AFTER_SWAP_ROLLED_BACK phase=$PHASE"
    exit 2
  fi
  if [ "$PHASE" = "COPYING" ]; then
    echo "Cleaning incomplete staged /system files only: $NEWDIR and $NEWVDEX"
    rm -rf "$NEWDIR"
    rm -f "$NEWVDEX"
    sync
  fi
  echo "RESULT=FAILED phase=$PHASE"
  exit 1
}

echo "=== D INSTALL START $(date '+%F %T %z') ==="
echo "uid=$(id -u) uptime=$(cut -d' ' -f1 /proc/uptime)"
echo "boot_completed=$(getprop sys.boot_completed)"

# ---------- PRECHECK ----------
[ "$(id -u)" = "0" ] || die "not uid 0"
[ -d "$FW/arm64" ] || die "live arm64 dir missing"
[ ! -L "$FW/arm64" ] || die "live arm64 is a symlink"
[ -d "$SRC" ] || die "staging candidate arm64 dir missing"
[ -f "$CAN/boot-telephony-common.vdex" ] || die "staging telephony top-level vdex missing"
[ ! -e "$NEWDIR" ] || die "$NEWDIR already exists"
[ ! -e "$OLDDIR" ] || die "$OLDDIR already exists"
[ ! -e "$NEWVDEX" ] || die "$NEWVDEX already exists"
[ -f "$SRC/boot.art" ] || die "unexpected staged layout"
[ -f "$SRC/boot.oat" ] || die "unexpected staged layout"

SRC_ART=$(ls -1 "$SRC"/boot*.art | wc -l | tr -d ' ')
SRC_OAT=$(ls -1 "$SRC"/boot*.oat | wc -l | tr -d ' ')
SRC_LINKS=$(find "$SRC" -maxdepth 1 -type l -name 'boot*.vdex' | wc -l | tr -d ' ')
echo "staging counts art=$SRC_ART oat=$SRC_OAT vdex_links=$SRC_LINKS"
[ "$SRC_ART" = 21 ] && [ "$SRC_OAT" = 21 ] && [ "$SRC_LINKS" = 21 ] || die "unexpected staging counts"
echo "staging boot.art sha256=$(sha256sum "$SRC/boot.art" | cut -d' ' -f1)"
echo "staging telephony art sha256=$(sha256sum "$SRC/boot-telephony-common.art" | cut -d' ' -f1)"
echo "staging telephony oat sha256=$(sha256sum "$SRC/boot-telephony-common.oat" | cut -d' ' -f1)"
echo "staging telephony vdex sha256=$(sha256sum "$CAN/boot-telephony-common.vdex" | cut -d' ' -f1)"
# Rollback archive integrity (authoritative original backup).
[ "$(sha256sum "$BASE/backup_current.tar" | cut -d' ' -f1)" = "9e700beac706c073ad6b26cec808f177bd42a72b93d9c600ced53311e2ded681" ] || die "backup archive hash mismatch"
[ "$(sha256sum "$BASE/backup_current/arm64/boot.art" | cut -d' ' -f1)" = "3f10ad52c563515c134da1f8b4a37440aef0caacd9031dc6545c5e62a2b0a5f7" ] || die "backup boot.art hash mismatch"
echo "original backup integrity: OK"
# Existing top-level vdex (20 original files) must already equal candidate copies;
# only the previously missing telephony vdex needs to be added.
KEEP_OK=1
for f in "$CAN"/boot*.vdex; do
  n=$(basename "$f")
  [ "$n" = "boot-telephony-common.vdex" ] && continue
  a=$(sha256sum "$f" | cut -d' ' -f1)
  b=$(sha256sum "$FW/$n" 2>/dev/null | cut -d' ' -f1)
  if [ "$a" != "$b" ]; then echo "MISMATCH existing top-level vdex: $n"; KEEP_OK=0; fi
done
[ "$KEEP_OK" = 1 ] || die "existing top-level vdex differs from candidate"
echo "20 existing top-level vdex are byte-identical to candidate: OK (kept untouched)"

PHASE=REMOUNT_RW
mount -o remount,rw /system || die "remount rw failed"
if ! grep ' /system ' /proc/mounts | grep -q ' rw,'; then die "/system not rw after remount"; fi
echo "/system remounted rw: $(grep ' /system ' /proc/mounts | cut -d' ' -f4)"

# ---------- BUILD NEW DIRECTORY (live arm64 untouched) ----------
PHASE=COPYING
mkdir "$NEWDIR" || die "mkdir $NEWDIR failed"
chmod 0755 "$NEWDIR" || die "chmod newdir failed"
chown root:root "$NEWDIR" || die "chown newdir failed"
for f in "$SRC"/boot*.art "$SRC"/boot*.oat; do
  cp "$f" "$NEWDIR/" || die "copy failed: $(basename "$f")"
done
for f in "$SRC"/boot*.vdex; do
  n=$(basename "$f")
  ln -s "../$n" "$NEWDIR/$n" || die "ln failed: $n"
done
cp "$CAN/boot-telephony-common.vdex" "$NEWVDEX" || die "copy telephony top-level vdex failed"
chmod 0644 "$NEWDIR"/boot*.art "$NEWDIR"/boot*.oat "$NEWVDEX" || die "chmod files failed"
chown root:root "$NEWDIR"/boot*.art "$NEWDIR"/boot*.oat "$NEWVDEX" || die "chown files failed"
chcon -R "$CTX" "$NEWDIR" || die "chcon dir failed"
chcon -h "$CTX" "$NEWDIR"/boot*.vdex || die "chcon symlinks failed"
chcon "$CTX" "$NEWVDEX" || die "chcon top vdex failed"
echo "staged files copied; verifying before swap"

T_ART=$(ls -1 "$NEWDIR"/boot*.art | wc -l | tr -d ' ')
T_OAT=$(ls -1 "$NEWDIR"/boot*.oat | wc -l | tr -d ' ')
T_LINKS=$(find "$NEWDIR" -maxdepth 1 -type l -name 'boot*.vdex' | wc -l | tr -d ' ')
[ "$T_ART" = 21 ] && [ "$T_OAT" = 21 ] && [ "$T_LINKS" = 21 ] || die "staged counts art=$T_ART oat=$T_OAT links=$T_LINKS"
for f in "$SRC"/boot*.art "$SRC"/boot*.oat; do
  n=$(basename "$f")
  cmp -s "$f" "$NEWDIR/$n" || die "staged cmp mismatch: $n"
  [ "$(stat -c '%a %u:%g' "$NEWDIR/$n")" = "644 0:0" ] || die "staged mode/owner mismatch: $n"
  [ "$(ls -lZ "$NEWDIR/$n" | awk '{print $5}')" = "$CTX" ] || die "staged label mismatch: $n"
done
for f in "$SRC"/boot*.vdex; do
  n=$(basename "$f")
  [ -L "$NEWDIR/$n" ] || die "staged entry not symlink: $n"
  [ "$(readlink "$NEWDIR/$n")" = "../$n" ] || die "staged symlink target wrong: $n"
  [ -f "$NEWDIR/$n" ] || die "staged symlink does not resolve: $n"
  [ "$(ls -lZ "$NEWDIR/$n" | awk '{print $5}')" = "$CTX" ] || die "staged symlink label mismatch: $n"
done
cmp -s "$CAN/boot-telephony-common.vdex" "$NEWVDEX" || die "telephony top vdex cmp mismatch"
[ "$(stat -c '%a %u:%g' "$NEWVDEX")" = "644 0:0" ] || die "top vdex mode/owner mismatch"
[ "$(ls -lZ "$NEWVDEX" | awk '{print $5}')" = "$CTX" ] || die "top vdex label mismatch"
[ "$(stat -c '%a %u:%g' "$NEWDIR")" = "755 0:0" ] || die "newdir mode/owner mismatch"
[ "$(ls -ldZ "$NEWDIR" | awk '{print $5}')" = "$CTX" ] || die "newdir label mismatch"
echo "pre-swap verification: 42 regular files byte-identical + modes/owners/labels OK; 21 symlinks resolve with expected targets and labels; telephony vdex OK"

# ---------- SWAP ----------
PHASE=SWAP
sync
mv "$FW/arm64" "$OLDDIR" || die "cannot move old arm64 dir aside"
if ! mv "$NEWDIR" "$FW/arm64"; then
  echo "second rename failed; restoring old dir"
  mv "$OLDDIR" "$FW/arm64"
  PHASE=COPYING
  die "cannot activate new arm64 dir"
fi
SWAPPED=1
PHASE=LIVE_NEW
echo "swap completed: new dir is active; old dir kept at $OLDDIR"

# Verify active installed artifacts against candidate; rollback on any mismatch.
for f in "$SRC"/boot*.art "$SRC"/boot*.oat; do
  n=$(basename "$f")
  [ -f "$FW/arm64/$n" ] || die "installed file missing or not regular: $n"
  cmp -s "$f" "$FW/arm64/$n" || die "installed cmp mismatch: $n"
  [ "$(stat -c '%a %u:%g' "$FW/arm64/$n")" = "644 0:0" ] || die "installed mode/owner mismatch: $n"
  [ "$(ls -lZ "$FW/arm64/$n" | awk '{print $5}')" = "$CTX" ] || die "installed label mismatch: $n"
done
for f in "$SRC"/boot*.vdex; do
  n=$(basename "$f")
  [ -L "$FW/arm64/$n" ] || die "installed vdex not symlink: $n"
  [ "$(readlink "$FW/arm64/$n")" = "../$n" ] || die "installed vdex symlink target wrong: $n"
  [ -f "$FW/arm64/$n" ] || die "installed vdex symlink unresolved: $n"
done
cmp -s "$CAN/boot-telephony-common.vdex" "$FW/boot-telephony-common.vdex" || die "installed top telephony vdex mismatch"
[ "$(stat -c '%a %u:%g' "$FW/arm64")" = "755 0:0" ] || die "installed arm64 dir mode/owner mismatch"
[ "$(ls -ldZ "$FW/arm64" | awk '{print $5}')" = "$CTX" ] || die "installed arm64 dir label mismatch"
echo "active installed artifacts verified against candidate: 42/42 regular files + 21/21 symlinks + telephony top-level vdex OK"

# Record post-install state while still rw; read-only operations only below.
PHASE=FINALIZE
sync
mount -o remount,ro /system || die "remount ro failed"
if grep ' /system ' /proc/mounts | grep -q ' rw,'; then die "/system still rw after remount ro"; fi
echo "/system remounted ro: $(grep ' /system ' /proc/mounts | cut -d' ' -f4)"
echo "old original dir preserved at: $OLDDIR"
echo "installed active file count: art=$(ls -1 "$FW/arm64"/boot*.art | wc -l | tr -d ' ') oat=$(ls -1 "$FW/arm64"/boot*.oat | wc -l | tr -d ' ') vdex_links=$(find "$FW/arm64" -maxdepth 1 -type l -name 'boot*.vdex' | wc -l | tr -d ' ')"
echo "top-level boot vdex count: $(ls -1 "$FW"/boot*.vdex | wc -l | tr -d ' ')"
echo "RESULT=INSTALLED_PENDING_REBOOT $(date '+%F %T %z')"
exit 0
