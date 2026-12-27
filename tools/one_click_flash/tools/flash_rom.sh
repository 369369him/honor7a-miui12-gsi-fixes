#!/sbin/sh
# Flash selected ROM + kernel + optional ramdisk/vendor from the TWRP zip.

set -e
. "$(dirname "$0")/common.sh"

ZIP="$1"
TMP="$2"

MARK_DIR="${MARK_DIR:-/external_sd/Honor7A_OneClick}"
DEFAULT_CONF="$TMP/config/default.conf"

ROM=""
KERNEL=""
WIPE="YES"

[ -f "$DEFAULT_CONF" ] && . "$DEFAULT_CONF"

if [ -f "$MARK_DIR/ROM" ]; then
    ROM=$(cat "$MARK_DIR/ROM" | tr -d '\r\n ')
fi
if [ -f "$MARK_DIR/KERNEL" ]; then
    KERNEL=$(cat "$MARK_DIR/KERNEL" | tr -d '\r\n ')
fi
if [ -f "$MARK_DIR/WIPE" ]; then
    WIPE=$(cat "$MARK_DIR/WIPE" | tr -d '\r\n ')
fi

ROM="${ROM:-miui12}"
KERNEL="${KERNEL:-p1a}"

log "ROM=$ROM KERNEL=$KERNEL WIPE=$WIPE"

case "$ROM" in
    miui12)
        SYS_IMG="roms/miui12/system.img.raw"
        VENDOR_IMG="vendor/vendor_miui_current.img"
        RAMDISK_IMG="ramdisk/ramdisk_miui.img"
        ;;
    los17)
        SYS_IMG="roms/los17/system.img.raw"
        VENDOR_IMG="vendor/vendor_los17.img"
        RAMDISK_IMG="ramdisk/ramdisk_los17.img"
        ;;
    *)
        die "unknown ROM selection: $ROM (use miui12 or los17)"
        ;;
esac

case "$KERNEL" in
    p1a)
        KERNEL_IMG="kernels/p41_p1a.img"
        ;;
    v3all)
        KERNEL_IMG="kernels/p41_v3_all.img"
        ;;
    factory)
        KERNEL_IMG="kernels/p41_factory.img"
        ;;
    *)
        die "unknown KERNEL selection: $KERNEL (use p1a, v3all, factory)"
        ;;
esac

if [ "$WIPE" = "YES" ]; then
    [ -f "$MARK_DIR/CONFIRM_WIPE_DATA" ] || die "missing $MARK_DIR/CONFIRM_WIPE_DATA; refusing to wipe"
    sh "$TMP/tools/expand_system_4gib.sh"
else
    log "WIPE=NO, skipping expansion and data wipe"
fi

stream_flash "$ZIP" "$SYS_IMG" "$BY/system" "system"
stream_flash "$ZIP" "$KERNEL_IMG" "$BY/kernel" "kernel"

stream_flash_optional "$ZIP" "$VENDOR_IMG" "$BY/vendor" "vendor"
stream_flash_optional "$ZIP" "$RAMDISK_IMG" "$BY/ramdisk" "ramdisk"

if command -v e2fsck >/dev/null 2>&1 && command -v resize2fs >/dev/null 2>&1; then
    log "checking and resizing system ext4"
    e2fsck -fy "$BY/system" || true
    resize2fs "$BY/system" || warn "resize2fs failed; system may still boot with unused space"
else
    warn "e2fsck/resize2fs missing; system image size remains as flashed"
fi

sync
ok "flash complete"
log "Reboot into system now. First boot may take 5-15 minutes."
