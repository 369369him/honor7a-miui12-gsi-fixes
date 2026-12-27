#!/system/bin/sh
# Detached supervisor run in its own session by service.sh.
# Keeps one unmodified official phh Hostapd HIDL stub process alive.
MODDIR=/data/adb/modules/honor7a_hostapd_bridge
RUNDIR=/data/local/tmp/hostapd_bridge
LOG=$RUNDIR/bridge.log
PIDFILE=$RUNDIR/bridge.pid
CP="$MODDIR/HostapdMain.dex:$MODDIR/TrebleApp.apk:/system/framework/wifi-service.jar:/system/framework/android.hidl.base-V1.0-java.jar:/system/framework/android.hidl.manager-V1.0-java.jar"

echo "supervisor started pid=$$ $(date '+%F %T %z')" >> "$LOG"
cd "$RUNDIR" || exit 1
while true; do
    app_process64 -Djava.class.path="$CP" /system/bin com.honor7a.hostapdbridge.HostapdMain < /dev/null >> "$LOG" 2>&1 &
    BP=$!
    echo "$BP" > "$PIDFILE"
    echo "bridge started pid=$BP $(date '+%F %T %z')" >> "$LOG"
    wait "$BP"
    RC=$?
    echo "bridge exited pid=$BP rc=$RC $(date '+%F %T %z'); restarting" >> "$LOG"
    sleep 2
done
