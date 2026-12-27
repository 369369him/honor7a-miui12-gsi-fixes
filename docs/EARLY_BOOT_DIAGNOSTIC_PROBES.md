# Early Boot Diagnostic Probes (hvprobe / lcdump)

## Purpose

During early MIUI GSI boot failures, normal ADB/logcat was unavailable. Two gated boot probes were used to capture `dmesg`, `logcat`, `getprop`, `ps`, `/proc`, `lshal`, and mount/SELinux state into `/data/local/tmp/`.

## SELinux domain design

`hvsh` is a copy of `/system/bin/sh` labeled `u:object_r:dumpstate_exec:s0`. When init executes it, the type transition enters `u:r:dumpstate:s0` as root. This domain had:

```text
syslog_read
kmsg_device read/open
shell_exec execute_no_trans
shell_data_file read/write/create
domain read of /proc/<pid>
```

`lcdump` ran in `u:r:shell:s0` and captured logcat buffers and general status. Shell's `dmesg` was restricted, which is why the root/dumpstate probe was needed.

## Gating

Both scripts now start with a flag gate:

```text
/data/local/tmp/diag_logging.enabled exists -> collect
absent                                    -> sleep 300 idle loop
```

Control tool: `tools/diagctl/diag_logctl` (`on`, `off`, `status`, `restart`). When off, init may still show `init.svc.lcdump=running` / `init.svc.hvprobe=running` as idle gate shells; `mode=OFF` and `last_lcdump_tick` are the real indicators.

## Why original scripts were not blindly deleted

They contain historical early-boot diagnostics needed for recovery if a future boot fails. The gate makes them safe to leave installed while avoiding continuous CPU/IO overhead.

## Relationship to P1

These probes were **not** the cause of `logd.klogd` 100% CPU or `Jit thread pool syscall 283` floods. P1 root cause analysis is documented in `docs/HISTORY_TIMELINE.md`; final kernel fix is `tools/kernel/p1a_kernel.patch`.
