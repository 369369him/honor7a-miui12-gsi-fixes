#!/sbin/sh
# Detect model/RAM/storage and select profile env.

set -e
. "$(dirname "$0")/common.sh"

MARK_DIR="${MARK_DIR:-/external_sd/Honor7A_OneClick}"
PROFILE_DIR="$TMP/profiles"

RO_MODEL=""
RO_DEVICE=""
RO_OEM=""

read_prop() {
    local key="$1"
    local file=""
    for file in /vendor/build.prop /system/build.prop; do
        if [ -r "$file" ]; then
            grep -m1 "^${key}=" "$file" 2>/dev/null | cut -d= -f2- || true
            return 0
        fi
    done
    getprop "$key" 2>/dev/null || true
}

RO_MODEL=$(read_prop ro.product.vendor.model)
[ -n "$RO_MODEL" ] || RO_MODEL=$(read_prop ro.product.model)
RO_DEVICE=$(read_prop ro.product.vendor.device)
[ -n "$RO_DEVICE" ] || RO_DEVICE=$(read_prop ro.product.device)
RO_OEM=$(read_prop ro.hw.oemName)

MEM_KB=$(awk '/MemTotal:/ {print $2; exit}' /proc/meminfo 2>/dev/null || echo 0)
TOTAL=$(total_sectors)
DATA_END_GB=$((TOTAL * 512 / 1024 / 1024 / 1024))

log "detected model=$RO_MODEL device=$RO_DEVICE oem=$RO_OEM"
log "detected MemTotal=${MEM_KB}kB total_nand=${DATA_END_GB}GiB"

FORCE_PROFILE=""
if [ -f "$MARK_DIR/FORCE_PROFILE" ]; then
    FORCE_PROFILE=$(cat "$MARK_DIR/FORCE_PROFILE" | tr -d '\r\n ')
fi

select_profile() {
    local f
    for f in "$PROFILE_DIR"/*.env; do
        [ -f "$f" ] || continue
        . "$f"
        if [ -n "$FORCE_PROFILE" ] && [ "$FORCE_PROFILE" != "$PROFILE_ID" ]; then
            continue
        fi
        case "$STORAGE_CLASS" in
            32G) [ "$DATA_END_GB" -ge 28 ] || continue ;;
            16G) [ "$DATA_END_GB" -ge 13 ] && [ "$DATA_END_GB" -lt 28 ] || continue ;;
            *) continue ;;
        esac
        if [ "$MEM_KB" -ge "$RAM_MIN_KB" ] && [ "$MEM_KB" -le "$RAM_MAX_KB" ]; then
            if [ -z "$RO_MODEL" ] || echo "$RO_MODEL" | grep -q "$MODEL_MATCH"; then
                SELECTED_PROFILE="$PROFILE_ID"
                return 0
            fi
        fi
    done
    return 1
}

if select_profile; then
    ok "selected profile=$SELECTED_PROFILE"
else
    die "no matching profile; do not guess. Check model/RAM/storage or set FORCE_PROFILE only after verification."
fi
