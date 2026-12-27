diag_logctl：早期开机诊断日志工具开关（2026-12-25 建立）
============================================================

当前默认状态：OFF（不采集日志）。

用途
----
保留早期救砖时的两套日志探针，不再随开机无条件狂写日志：
  lcdump  : /system/bin/lcdump.sh (v30 gated, uid shell) -> /data/local/tmp/lcdump 与 /data/local/tmp/hist/<boot_id>
  hvprobe : /system/bin/hvsh /system/bin/hvprobe.sh (v19 gated, root/dumpstate) -> /data/local/tmp/hvprobe

开关命令（需要 root；ADB 端口可能是 5037 或 60254，以 adb devices 为准）
---------------------------------------------------------------------
  adb -P <port> shell su 0 diag_logctl status    # 查看模式、服务状态、最后 tick
  adb -P <port> shell su 0 diag_logctl on        # 开启：立即开始，且重启后仍自动采集
  adb -P <port> shell su 0 diag_logctl off       # 关闭：立即停止，且重启后保持不采集
  adb -P <port> shell su 0 diag_logctl restart   # 已开启时重启采集进程

典型用法：怀疑下次开机有问题时，先 `su 0 diag_logctl on`，再重启；采集完后务必 `su 0 diag_logctl off`。
采集时日志量/IO/CPU 开销较大，不建议长期开着。

实现
----
  /system/bin/diag_logctl                     开关脚本（root:root 0755 system_file）
  /data/local/tmp/diag_logging.enabled       存在=ENABLED；不存在=OFF（root:root 0644 shell_data_file）
  两套原始脚本开头已加闸门：flag 不存在时进入 `sleep 300` 待机循环，不读日志、不写输出；循环内也会检查 flag。
  启用后完全执行原 v30/v19 采集逻辑（仅多一行 flag 检查）。
  /init.rc 中的 lcdump 与 /system/etc/init/hvprobe.rc 未改；因 /init.rc 在只读 rootfs，关闭时服务会由 init 拉起为待机 shell，这是正常现象。
  执行 `diag_logctl off` 会同时 ctl.stop 两个服务；重启后若未再次 off，可能看到两个 `sleep 300` 待机进程（init.svc.*=running 但 mode=OFF，不采集）。
  `diag_logctl status` 的 mode=OFF/ENABLED 是实际采集依据；last tick 的 uptime 可判断是否还在写日志。

备份（本目录）
--------------
  lcdump.sh.v30.orig   原始脚本，SHA256 4f743ff87a38a2a123cae09263b43050ceb01457fde447ec80a2172437d0c6d1
  hvprobe.sh.v19.orig  原始脚本，SHA256 90f7843a8f80a7d26e0296fc0621830d441833573570276699f37833c1daa81d
  hvprobe.rc.orig      原始 rc，SHA256 e59a4afc8926e5b5c9789bdb2e7dad42457158b96f5809963d1f924fe2d5840d
  hvsh.bin             原始 root probe 用 sh，SHA256 8e5054de413b5089d1423702b3be6039d80019be94ee26b4c2e1092d5b098f96
  init.rc.with_debug_dump  /init.rc 原始备份（含 v7 DEBUG DUMP 段，未修改），SHA256 539235e33be4e1e184949e0beae9be3fb1a04d4438d33855e2196ca958cd6003
  PC 对应备份：honor7a-fixes/work/diagctl/original/；开关源文件：honor7a-fixes/work/diagctl/

当前 gated 文件
---------------
  /system/bin/lcdump.sh   SHA256 858a6d71291bfb57ad74b50f9cae85e743964032bd341a04b2fa0a24cdb96cce  root:root 0755 system_file
  /system/bin/hvprobe.sh  SHA256 7511721def448e02843d1067cde634e242b87519ab9b5dda3ea6d553e21caf45  root:root 0755 dumpstate_exec
  /system/bin/diag_logctl SHA256 e609ac0ef88ea3053a44061c3b1d42b75d19a36bfde6f1518adb9218b003b997  root:root 0755 system_file

回滚到原始“开机即采集”
-----------------------
  su 0 mount -o remount,rw /system
  su 0 sh -c 'cat /data/local/tmp/diag_tools_backup_20261225/lcdump.sh.v30.orig > /system/bin/lcdump.sh; chown root:root /system/bin/lcdump.sh; chmod 0755 /system/bin/lcdump.sh; chcon u:object_r:system_file:s0 /system/bin/lcdump.sh'
  su 0 sh -c 'cat /data/local/tmp/diag_tools_backup_20261225/hvprobe.sh.v19.orig > /system/bin/hvprobe.sh; chown root:root /system/bin/hvprobe.sh; chmod 0755 /system/bin/hvprobe.sh; chcon u:object_r:dumpstate_exec:s0 /system/bin/hvprobe.sh'
  su 0 rm -f /system/bin/diag_logctl /data/local/tmp/diag_logging.enabled
  su 0 mount -o remount,ro /system; su 0 sync
  重启后原始探针会恢复为每次开机自动采集。
