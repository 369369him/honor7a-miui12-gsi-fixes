#!/sbin/sh
# Profile-aware framework runner. Without images, it validates and refuses to flash.

set -e
. "$(dirname "$0")/common.sh"

ZIP="$1"
TMP="$2"
. "$TMP/config/package.conf"
. "$TMP/tools/detect_profile.sh"

MARK_DIR="${MARK_DIR:-/external_sd/Honor7A_OneClick}"

ROM="${ROM:-$ROM_DEFAULT}"
KERNEL="${KERNEL:-$KERNEL_DEFAULT}"
WIPE="${WIPE:-YES}"
DRY_RUN="${DRY_RUN:-0}"

if [ -f "$MARK_DIR/ROM" ]; then ROM=$(cat "$MARK_DIR/ROM" | tr -d '\r\n '); fi
if [ -f "$MARK_DIR/KERNEL" ]; then KERNEL=$(cat "$MARK_DIR/KERNEL" | tr -d '\r\n '); fi
if [ -f "$MARK_DIR/WIPE" ]; then WIPE=$(cat "$MARK_DIR/WIPE" | tr -d '\r\n '); fi
if [ -f "$MARK_DIR/DRY_RUN" ]; then DRY_RUN=1; fi

log "package=$PACKAGE_NAME mode=$PACKAGE_MODE profile=$SELECTED_PROFILE"
log "ROM=$ROM KERNEL=$KERNEL WIPE=$WIPE DRY_RUN=$DRY_RUN"

case "$ROM" in
    miui12|los17) ;;
    *) die "unknown ROM: $ROM" ;;
esac

case "$KERNEL" in
    p1a|v3all|factory) ;;
    *) die "unknown KERNEL: $KERNEL" ;;
esac

verify_layout || true

if [ "$DRY_RUN" = "1" ]; then
    ok "dry-run complete; no partition was modified"
    exit 0
fi

if [ "$PACKAGE_MODE" = "FRAMEWORK_ONLY" ]; then
    die "this is a framework-only package; add verified images and change PACKAGE_MODE before flashing"
fi

if [ "$WIPE" = "YES" ]; then
    [ -f "$MARK_DIR/CONFIRM_WIPE_DATA" ] || die "missing $MARK_DIR/CONFIRM_WIPE_DATA"
fi

if [ "$WIPE" = "YES" ] && [ "$EXPAND_SYSTEM" = "YES" ]; then
    sh "$TMP/tools/expand_system_4gib.sh"
fi

SYS_IMG="images/${ROM}/${SELECTED_PROFILE}/system.img.raw"
KERNEL_IMG="images/kernels/${KERNEL}.img"
VENDOR_IMG="images/vendor/${SELECTED_PROFILE}/vendor.img"
RAMDISK_IMG="images/ramdisk/${SELECTED_PROFILE}/ramdisk.img"

zip_has() {
    unzip -l "$ZIP" | awk '{print $4}' | grep -Fqx "$1"
}

zip_has "$SYS_IMG" || die "missing required system image in ZIP: $SYS_IMG"
zip_has "$KERNEL_IMG" || die "missing required kernel image in ZIP: $KERNEL_IMG"

stream_flash "$ZIP" "$SYS_IMG" "$BY/system" "system"
stream_flash "$ZIP" "$KERNEL_IMG" "$BY/kernel" "kernel"
stream_flash_optional "$ZIP" "$VENDOR_IMG" "$BY/vendor" "vendor"
stream_flash_optional "$ZIP" "$RAMDISK_IMG" "$BY/ramdisk" "ramdisk"

if command -v e2fsck >/dev/null 2>&1 && command -v resize2fs >/dev/null 2>&1; then
    e2fsck -fy "$BY/system" || true
    resize2fs "$BY/system" || warn "resize2fs failed; image may still boot with unused space"
fi

ok "flash complete"
