#!/system/bin/sh
# Full kernel-fix verification: measure logd.klogd ticks/context switches over 15s,
# check /proc/stat, kernel logcat records, and two dmesg snapshots.
DB=/data/local/tmp/p1a_kernel_20261226
L=$(pidof logd)
echo "logd_pid=$L thread_count=$(ls /proc/$L/task | wc -l) klogd_tids=$(grep -l '^logd.klogd$' /proc/$L/task/*/comm 2>/dev/null | wc -l)"
snap() {
  echo "=== $1 epoch=$(date +%s) uptime=$(cut -d' ' -f1 /proc/uptime) loadavg=$(cat /proc/loadavg)"
  for t in /proc/$L/task/*; do
    tid=$(basename "$t")
    comm=$(cat "$t/comm" 2>/dev/null)
    vals=$(awk '{print $3, $12, $13, $14+$15}' "$t/stat" 2>/dev/null)
    echo "TID:$tid NAME:$comm STATE_VCSW_NVCSW_TICKS:$vals"
  done
  echo -n "PROCSTAT:"; head -n 1 /proc/stat
  echo "KCAT_LINES:$(logcat -d -b kernel 2>/dev/null | wc -l)"
}
snap BEFORE
dmesg > "$DB/dmesg_factory_prop_t0.txt" 2>/dev/null; chmod 0644 "$DB/dmesg_factory_prop_t0.txt"
sleep 15
snap AFTER
dmesg > "$DB/dmesg_factory_prop_t1.txt" 2>/dev/null; chmod 0644 "$DB/dmesg_factory_prop_t1.txt"
wc -l "$DB/dmesg_factory_prop_t0.txt" "$DB/dmesg_factory_prop_t1.txt"
echo DONE
