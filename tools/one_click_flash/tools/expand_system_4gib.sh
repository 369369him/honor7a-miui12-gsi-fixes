#!/sbin/sh
# 自动扩容 p54 system 到 4GiB，并重建 p55 userdata 为 f2fs。
# 仅在检测到本机 32GB AUM-AL00 布局时执行；否则拒绝。

set -e
. "$(dirname "$0")/common.sh"

MARK_DIR="${MARK_DIR:-/external_sd/Honor7A_OneClick}"
BACK_ROOT="${BACK_ROOT:-/external_sd/Honor7A_OneClick}"

log "=== Honor7A system expansion ==="
warn "This will DELETE and RECREATE p54 system and p55 userdata."
warn "Internal storage / /data WILL BE WIPED."

[ -f "$MARK_DIR/CONFIRM_WIPE_DATA" ] || die "missing $MARK_DIR/CONFIRM_WIPE_DATA; aborting to prevent accidental wipe"

if verify_layout; then
    ok "system already expanded; no partition table change needed"
    exit 0
fi

need_cmd parted
need_cmd blockdev
need_cmd dd
need_cmd sync
command -v mke2fs >/dev/null 2>&1 || command -v mkfs.ext4 >/dev/null 2>&1 || die "missing mke2fs/mkfs.ext4 in recovery"
command -v make_f2fs >/dev/null 2>&1 || command -v mkfs.f2fs >/dev/null 2>&1 || die "missing make_f2fs/mkfs.f2fs in recovery"

TS=$(date +%Y%m%d_%H%M%S 2>/dev/null || echo unknown)
BACK="$BACK_ROOT/backup_$TS"
mkdir -p "$BACK" || die "cannot create backup dir: $BACK"

log "backing up GPT and critical partitions to $BACK"
dd if="$DEV" of="$BACK/gpt_primary.bin" bs=512 count=34
TOTAL=$(total_sectors)
dd if="$DEV" of="$BACK/gpt_backup.bin" bs=512 skip=$((TOTAL - 34)) count=34

for part in kernel ramdisk recovery_ramdisk vendor system; do
    log "backup $part"
    dd if="$BY/$part" of="$BACK/$part.img" bs=4M
done
sync
ok "backup complete"

umount /system 2>/dev/null || true
umount /data 2>/dev/null || true

log "recreating p54/p55"
parted -s "$DEV" unit s rm 54
parted -s "$DEV" unit s rm 55
parted -s "$DEV" unit s mkpart system ext4 3670016 12058624
[ -n "$DATA_END_TARGET" ] || die "DATA_END_TARGET not set; aborting"
parted -s "$DEV" unit s mkpart userdata ext4 12058625 "$DATA_END_TARGET"
parted -s "$DEV" unit s name 54 system
parted -s "$DEV" unit s name 55 userdata
sync
blockdev --rereadpt "$DEV" 2>/dev/null || true
sleep 2

parted_print

log "formatting system as ext4"
if command -v mke2fs >/dev/null 2>&1; then
    mke2fs -t ext4 -b 4096 -L system "$BY/system"
else
    mkfs.ext4 -b 4096 -L system "$BY/system"
fi

log "formatting userdata as f2fs"
if command -v make_f2fs >/dev/null 2>&1; then
    make_f2fs -l userdata "$BY/userdata"
else
    mkfs.f2fs -l userdata "$BY/userdata"
fi

sync
ok "partition expansion complete"
