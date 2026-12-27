#!/system/bin/sh
# KernelSU module late_start entry point.
# Detach a supervisor in its own session so the official phh Hostapd HIDL stub
# stays registered, and is automatically restarted if the runtime ever exits.
MODDIR=/data/adb/modules/honor7a_hostapd_bridge
RUNDIR=/data/local/tmp/hostapd_bridge
LOG=$RUNDIR/bridge.log
PIDFILE=$RUNDIR/bridge.pid
SUPPID=$RUNDIR/supervisor.pid

mkdir -p "$RUNDIR" || exit 1

# Healthy only if the stored PID is still our HostapdMain app_process.
if [ -r "$PIDFILE" ]; then
    OLDPID=$(cat "$PIDFILE" 2>/dev/null)
    if [ -n "$OLDPID" ] && [ -r "/proc/$OLDPID/cmdline" ] && tr '\000' ' ' < "/proc/$OLDPID/cmdline" 2>/dev/null | grep -q 'honor7a.hostapdbridge.HostapdMain'; then
        exit 0
    fi
fi

# Avoid duplicate supervisors if this script is invoked again.
if [ -r "$SUPPID" ]; then
    OLDS=$(cat "$SUPPID" 2>/dev/null)
    if [ -n "$OLDS" ] && [ -r "/proc/$OLDS/cmdline" ] && tr '\000' ' ' < "/proc/$OLDS/cmdline" 2>/dev/null | grep -q 'supervise.sh'; then
        exit 0
    fi
fi

rm -f "$PIDFILE"
echo "$(date '+%F %T %z') starting supervisor" >> "$LOG"
setsid "$MODDIR/supervise.sh" < /dev/null >> "$LOG" 2>&1 &
echo "$!" > "$SUPPID"
exit 0
