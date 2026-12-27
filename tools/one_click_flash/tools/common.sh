#!/sbin/sh
# Honor7A one-click common helpers

set -e

DEV=/dev/block/mmcblk0
BY=/dev/block/platform/soc/7824900.sdhci/by-name
ALT_BY=/dev/block/bootdevice/by-name
DATA_END_TARGET=""

if [ ! -d "$BY" ] && [ -d "$ALT_BY" ]; then
    BY="$ALT_BY"
fi

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[0;33m'
RESET='\033[0m'

log() { echo "[Honor7A] $*"; }
warn() { echo "${YELLOW}[WARN] $*${RESET}"; }
die() { echo "${RED}[ERROR] $*${RESET}" >&2; exit 1; }
ok() { echo "${GREEN}[OK] $*${RESET}"; }

need_cmd() {
    command -v "$1" >/dev/null 2>&1 || die "missing command: $1"
}

need_block() {
    local name="$1"
    [ -e "$BY/$name" ] || die "block device not found: $BY/$name"
}

strip_s() {
    echo "$1" | tr -d 's'
}

parted_print() {
    parted -s "$DEV" unit s print
}

part_start() {
    local num="$1"
    parted_print | awk -v n="$num" '$1==n {print $2; exit}' | tr -d 's'
}

part_end() {
    local num="$1"
    parted_print | awk -v n="$num" '$1==n {print $3; exit}' | tr -d 's'
}

total_sectors() {
    local bytes
    bytes=$(blockdev --getsize64 "$DEV")
    echo $((bytes / 512))
}

verify_layout() {
    need_cmd parted
    need_cmd blockdev

    local total
    total=$(total_sectors)
    log "total sectors=$total"

    [ "$total" -ge 21491679 ] || die "eMMC too small for Honor7A 16GB/32GB layout"
    need_block system
    need_block userdata
    need_block kernel
    need_block ramdisk
    need_block recovery_ramdisk
    need_block vendor

    local s54_start s54_end s55_start s55_end
    s54_start=$(part_start 54)
    s54_end=$(part_end 54)
    s55_start=$(part_start 55)
    s55_end=$(part_end 55)

    log "p54 system:    $s54_start - $s54_end"
    log "p55 userdata:  $s55_start - $s55_end"

    [ "$s54_start" = "3670016" ] || die "unexpected system start: $s54_start (expected 3670016)"
    [ "$s55_end" -le "$total" ] || die "userdata end beyond device size"
    [ "$s55_end" -ge 21491679 ] || die "userdata end too small; not a supported 16GB/32GB layout"

    DATA_END_TARGET="$s55_end"
    log "detected userdata end target=$DATA_END_TARGET"

    local data_sectors_after=$((s55_end - 12058625))
    [ "$data_sectors_after" -ge 8388608 ] || die "not enough space left for 4GiB system + userdata"

    if [ "$s54_end" = "12058624" ] && [ "$s55_start" = "12058625" ]; then
        log "system already expanded to 4GiB layout"
        return 0
    fi

    log "system not expanded yet; expansion needed"
    return 1
}

stream_flash() {
    local zip_path="$1"
    local inner="$2"
    local target="$3"
    local label="$4"

    log "flashing $label: $inner -> $target"
    unzip -p "$zip_path" "$inner" | dd of="$target" bs=4M
    sync
    ok "flashed $label"
}

stream_flash_optional() {
    local zip_path="$1"
    local inner="$2"
    local target="$3"
    local label="$4"

    if unzip -l "$zip_path" | awk '{print $4}' | grep -Fqx "$inner"; then
        stream_flash "$zip_path" "$inner" "$target" "$label"
    else
        warn "optional image not present, skipped: $inner"
    fi
}
