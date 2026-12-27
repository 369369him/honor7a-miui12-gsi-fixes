#!/system/bin/sh
# Phase B2: rebuild the complete arm64 ART boot image into staging only.
# Final install path is NOT written here. Staging root:
#   /data/local/tmp/boot_rebuild_20261225/new
# Canonical invocation adapted from Soong java/dexpreopt_bootjars.go
# (LineageOS 17.1) with device resource limits (-j2, Xms64m, Xmx512m)
# and mini-debug-info only (final stripped artifacts keep only .gnu_debugdata).
set -u
BASE=/data/local/tmp/boot_rebuild_20261225
NEW=$BASE/new
LOG=$NEW/logs
if [ -e "$NEW" ]; then
  echo "REFUSE: $NEW already exists"
  exit 91
fi
mkdir -p "$NEW/candidate/arm64" "$LOG" || exit 92

cleanup() {
  touch "$LOG/stop_monitor" 2>/dev/null
  if [ -n "${LOGCAT_PID:-}" ]; then
    kill "$LOGCAT_PID" 2>/dev/null
  fi
}
trap cleanup EXIT HUP INT TERM

echo "PHASE=B2 START $(date '+%F %T %z')"
{
  echo "start_local=$(date '+%F %T %z')"
  echo "start_epoch=$(date +%s)"
  echo "uptime=$(cut -d' ' -f1 /proc/uptime)"
  echo "uname=$(uname -a)"
  echo "boot_completed=$(getprop sys.boot_completed)"
  echo "loadavg=$(cat /proc/loadavg)"
  grep -E '^(MemTotal|MemFree|MemAvailable|Buffers|Cached|SwapTotal|SwapFree|SReclaimable|Shmem):' /proc/meminfo
  echo "df_data=$(df -k /data | tail -n 1)"
  echo "battery_temp_raw=$(cat /sys/class/power_supply/battery/temp 2>/dev/null)"
  echo "xo_therm=$(cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null)"
  echo "tsens0=$(cat /sys/class/thermal/thermal_zone2/temp 2>/dev/null)"
  echo "probe_status=$(diag_logctl status 2>/dev/null | head -n 1)"
  echo "dex2oat_sha256=$(sha256sum /apex/com.android.runtime/bin/dex2oat | cut -d' ' -f1)"
  echo "telephony_jar_sha256=$(sha256sum /system/framework/telephony-common.jar | cut -d' ' -f1)"
  echo "system_mount=$(grep ' /system ' /proc/mounts | cut -d' ' -f4)"
} > "$LOG/pre_state.txt"

# Live capture of dex2oat's Android log messages.
/system/bin/logcat -v threadtime -s dex2oat:I dex2oat:W dex2oat:E > "$LOG/dex2oat.logcat.txt" 2>&1 &
LOGCAT_PID=$!

# Resource sampler: one TSV row every ~5 s until dex2oat exits.
(
  printf 'epoch\tuptime\tmem_avail_kb\tmem_free_kb\tswap_free_kb\tdex_vm_rss_kb\tdex_vm_hwm_kb\tdex_vm_swap_kb\tloadavg\tbatt_temp\txo_therm\ttsens0\n' > "$LOG/resource_samples.tsv"
  while [ ! -f "$LOG/stop_monitor" ]; do
    PID=$(cat "$LOG/dex.pid" 2>/dev/null)
    MEM=$(awk '/^MemAvailable:/{a=$2} /^MemFree:/{f=$2} /^SwapFree:/{s=$2} END{printf "%s\t%s\t%s", a, f, s}' /proc/meminfo)
    if [ -n "$PID" ] && [ -r "/proc/$PID/status" ]; then
      RSTAT=$(awk '/^VmRSS:/{r=$2} /^VmHWM:/{h=$2} /^VmSwap:/{s=$2} END{printf "%s\t%s\t%s", r, h, s}' "/proc/$PID/status")
    else
      RSTAT=$(printf -- '-\t-\t-')
    fi
    LOAD=$(awk '{printf "%s,%s,%s", $1, $2, $3}' /proc/loadavg)
    BATT=$(cat /sys/class/power_supply/battery/temp 2>/dev/null || echo -)
    XO=$(cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null || echo -)
    TS=$(cat /sys/class/thermal/thermal_zone2/temp 2>/dev/null || echo -)
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(date +%s)" "$(cut -d' ' -f1 /proc/uptime)" "$MEM" "$RSTAT" "$LOAD" "$BATT" "$XO" "$TS" >> "$LOG/resource_samples.tsv"
    sleep 5
  done
) &
MON_PID=$!

echo "DEX2OAT_LAUNCH $(date '+%F %T %z')"
START=$(date +%s)

# Canonical 21-entry boot classpath order from the original boot.oat KVS.
# All inputs are the live read-only system jars; telephony-common.jar is patched v3.
/apex/com.android.runtime/bin/dex2oat \
  --avoid-storing-invocation \
  --runtime-arg -Xms64m \
  --runtime-arg -Xmx512m \
  --image-classes=/system/etc/preloaded-classes \
  --dirty-image-objects=/system/etc/dirty-image-objects \
  --dex-file=/apex/com.android.runtime/javalib/core-oj.jar \
  --dex-location=/apex/com.android.runtime/javalib/core-oj.jar \
  --dex-file=/apex/com.android.runtime/javalib/core-libart.jar \
  --dex-location=/apex/com.android.runtime/javalib/core-libart.jar \
  --dex-file=/apex/com.android.runtime/javalib/okhttp.jar \
  --dex-location=/apex/com.android.runtime/javalib/okhttp.jar \
  --dex-file=/apex/com.android.runtime/javalib/bouncycastle.jar \
  --dex-location=/apex/com.android.runtime/javalib/bouncycastle.jar \
  --dex-file=/apex/com.android.runtime/javalib/apache-xml.jar \
  --dex-location=/apex/com.android.runtime/javalib/apache-xml.jar \
  --dex-file=/system/framework/QPerformance.jar \
  --dex-location=/system/framework/QPerformance.jar \
  --dex-file=/system/framework/UxPerformance.jar \
  --dex-location=/system/framework/UxPerformance.jar \
  --dex-file=/system/framework/framework.jar \
  --dex-location=/system/framework/framework.jar \
  --dex-file=/system/framework/ext.jar \
  --dex-location=/system/framework/ext.jar \
  --dex-file=/system/framework/telephony-common.jar \
  --dex-location=/system/framework/telephony-common.jar \
  --dex-file=/system/framework/voip-common.jar \
  --dex-location=/system/framework/voip-common.jar \
  --dex-file=/system/framework/ims-common.jar \
  --dex-location=/system/framework/ims-common.jar \
  --dex-file=/system/framework/miuisdk@boot.jar \
  --dex-location=/system/framework/miuisdk@boot.jar \
  --dex-file=/system/framework/miuisystemsdk@boot.jar \
  --dex-location=/system/framework/miuisystemsdk@boot.jar \
  --dex-file=/system/framework/android.test.base.jar \
  --dex-location=/system/framework/android.test.base.jar \
  --dex-file=/system/framework/tcmiface.jar \
  --dex-location=/system/framework/tcmiface.jar \
  --dex-file=/system/framework/WfdCommon.jar \
  --dex-location=/system/framework/WfdCommon.jar \
  --dex-file=/system/framework/telephony-ext.jar \
  --dex-location=/system/framework/telephony-ext.jar \
  --dex-file=/system/framework/com.qualcomm.qti.camera.jar \
  --dex-location=/system/framework/com.qualcomm.qti.camera.jar \
  --dex-file=/system/framework/qcom.fmradio.jar \
  --dex-location=/system/framework/qcom.fmradio.jar \
  --dex-file=/system/framework/com.nxp.nfc.nq.jar \
  --dex-location=/system/framework/com.nxp.nfc.nq.jar \
  --generate-mini-debug-info \
  --generate-build-id \
  --oat-file="$NEW/candidate/arm64/boot.oat" \
  --oat-location=/system/framework/arm64/boot.oat \
  --image="$NEW/candidate/arm64/boot.art" \
  --image-format=uncompressed \
  --base=0x70000000 \
  --instruction-set=arm64 \
  --instruction-set-variant=generic \
  --instruction-set-features=default \
  --android-root=/system \
  --no-inline-from=core-oj.jar \
  --compiler-filter=speed \
  --abort-on-hard-verifier-error \
  -j2 \
  > "$LOG/dex2oat.stdout_stderr.txt" 2>&1 &
DEX_PID=$!
echo "$DEX_PID" > "$LOG/dex.pid"
wait "$DEX_PID"
RC=$?
END=$(date +%s)
ELAPSED=$((END - START))

# Stop sampler and logcat capture, then wait for the sampler to flush its last row.
touch "$LOG/stop_monitor"
wait "$MON_PID" 2>/dev/null
kill "$LOGCAT_PID" 2>/dev/null
wait "$LOGCAT_PID" 2>/dev/null
LOGCAT_PID=

echo "DEX2OAT_EXIT rc=$RC elapsed=${ELAPSED}s at $(date '+%F %T %z')"
{
  echo "exit_code=$RC"
  echo "elapsed_seconds=$ELAPSED"
  echo "end_local=$(date '+%F %T %z')"
  echo "end_epoch=$END"
  grep -E '^(MemTotal|MemFree|MemAvailable|Buffers|Cached|SwapTotal|SwapFree|SReclaimable|Shmem):' /proc/meminfo
  echo "loadavg=$(cat /proc/loadavg)"
  echo "df_data=$(df -k /data | tail -n 1)"
  echo "battery_temp_raw=$(cat /sys/class/power_supply/battery/temp 2>/dev/null)"
  echo "xo_therm=$(cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null)"
  echo "tsens0=$(cat /sys/class/thermal/thermal_zone2/temp 2>/dev/null)"
} > "$LOG/post_state.txt"

if [ "$RC" -ne 0 ]; then
  echo "RESULT=FAILED rc=$RC elapsed=${ELAPSED}s (staging only; /system untouched)"
  echo "RESULT=FAILED rc=$RC elapsed=${ELAPSED}s" > "$LOG/result.txt"
  echo "--- outputs on failure ---"
  ls -l "$NEW/candidate/arm64" 2>/dev/null | head -n 80
  echo "--- stdout/stderr tail ---"
  tail -n 20 "$LOG/dex2oat.stdout_stderr.txt" 2>/dev/null
  echo "--- logcat tail ---"
  tail -n 25 "$LOG/dex2oat.logcat.txt" 2>/dev/null
  exit "$RC"
fi

cd "$NEW/candidate/arm64" || exit 93
N_ART=$(ls -1 boot*.art 2>/dev/null | wc -l | tr -d ' ')
N_OAT=$(ls -1 boot*.oat 2>/dev/null | wc -l | tr -d ' ')
N_VDEX=$(ls -1 boot*.vdex 2>/dev/null | wc -l | tr -d ' ')
echo "RAW_COUNTS art=$N_ART oat=$N_OAT vdex=$N_VDEX"
if [ "$N_ART" -ne 21 ] || [ "$N_OAT" -ne 21 ] || [ "$N_VDEX" -ne 21 ]; then
  echo "RESULT=FAILED unexpected output counts art=$N_ART oat=$N_OAT vdex=$N_VDEX"
  echo "RESULT=FAILED unexpected output counts art=$N_ART oat=$N_OAT vdex=$N_VDEX" > "$LOG/result.txt"
  exit 94
fi

# Mirror installed layout: real vdex files at candidate/ top level, relative
# symlinks ../boot*.vdex inside candidate/arm64.
for v in boot*.vdex; do
  if [ ! -f "$v" ] || [ -L "$v" ]; then
    echo "RESULT=FAILED unexpected vdex entry $v"
    echo "RESULT=FAILED unexpected vdex entry $v" > "$LOG/result.txt"
    exit 95
  fi
  mv "$v" "$NEW/candidate/$v" || exit 96
  ln -s "../$v" "$v" || exit 97
done
cd "$NEW/candidate" || exit 98
N_TOPVDEX=$(ls -1 boot*.vdex 2>/dev/null | wc -l | tr -d ' ')
N_LINKS=$(find arm64 -maxdepth 1 -type l -name 'boot*.vdex' | wc -l | tr -d ' ')
echo "FINAL_COUNTS top_vdex=$N_TOPVDEX arm64_symlinks=$N_LINKS"
if [ "$N_TOPVDEX" -ne 21 ] || [ "$N_LINKS" -ne 21 ]; then
  echo "RESULT=FAILED final layout top_vdex=$N_TOPVDEX links=$N_LINKS"
  echo "RESULT=FAILED final layout top_vdex=$N_TOPVDEX links=$N_LINKS" > "$LOG/result.txt"
  exit 99
fi

find . -type f | sort | while IFS= read -r f; do sha256sum "$f"; done > "$LOG/candidate_sha256.txt"
find . -type l | sort | while IFS= read -r f; do printf '%s -> %s\n' "$f" "$(readlink "$f")"; done > "$LOG/candidate_symlinks.txt"
ls -laR . > "$LOG/candidate_ls.txt" 2>&1
du -sk "$NEW/candidate" > "$LOG/candidate_du.txt" 2>&1
echo "RESULT=SUCCESS rc=0 elapsed=${ELAPSED}s"
echo "RESULT=SUCCESS rc=0 elapsed=${ELAPSED}s" > "$LOG/result.txt"
echo "PHASE=B2 DONE $(date '+%F %T %z')"
