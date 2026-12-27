#!/usr/bin/env bash
# 荣耀 7A (AUM-AL00) V3（BakaSU rc3 + SUSFS P0 + 单个 M4 子项）刷机 + 实机验证
# 用法（Git Bash 或 WSL bash 均可）：
#   bash kernel-build/7a/verify_v3.sh <enable_log|spoof_cmdline|sus_map|sus_mount|open_redirect> [--noflash]
# 说明：每次刷入一个 feature 的 V3 镜像，先跑与 V2 相同的 23+ 项 P0 回归，再跑该 feature 的专项断言。
set -uo pipefail
# Git Bash(MSYS) 下禁止把 /data/local/tmp/... 这类设备路径转换成 Windows 路径（adb push 目标会被转坏）
export MSYS_NO_PATHCONV=1
export MSYS2_ARG_CONV_EXCL='*'

FEATURE=""
NOFLASH=0
for a in "$@"; do
  case "$a" in
    --noflash) NOFLASH=1 ;;
    enable_log|spoof_cmdline|sus_map|sus_mount|open_redirect|all) FEATURE="$a" ;;
    *) echo "未知参数: $a"; exit 2 ;;
  esac
done
if [ -z "$FEATURE" ]; then
  echo "用法: verify_v3.sh <enable_log|spoof_cmdline|sus_map|sus_mount|open_redirect|all> [--noflash]"
  exit 2
fi

M4_LIST="CONFIG_KSU_SUSFS_ENABLE_LOG CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG CONFIG_KSU_SUSFS_SUS_MAP CONFIG_KSU_SUSFS_SUS_MOUNT CONFIG_KSU_SUSFS_OPEN_REDIRECT"
case "$FEATURE" in
  enable_log)     M4_OPT=CONFIG_KSU_SUSFS_ENABLE_LOG ;;
  spoof_cmdline)  M4_OPT=CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG ;;
  sus_map)        M4_OPT=CONFIG_KSU_SUSFS_SUS_MAP ;;
  sus_mount)      M4_OPT=CONFIG_KSU_SUSFS_SUS_MOUNT ;;
  open_redirect)  M4_OPT=CONFIG_KSU_SUSFS_OPEN_REDIRECT ;;
  all)            M4_OPT="ALL-5-M4" ;;
esac

case "$(uname -r)" in
  *icrosoft*|*WSL*) ROOT=<USER_HOME>/WorkBuddy/2026-12-16-20-17-14 ;;
  *)                ROOT=<USER_HOME>/WorkBuddy/2026-12-16-20-17-14 ;;
esac

ADB="$ROOT/tools/platform-tools/adb.exe"
FB="$ROOT/tools/platform-tools/fastboot.exe"
IMG="$ROOT/kernel-build/7a/out/kernel_p41_7a_ksu_v3_$FEATURE.img"
V2IMG="$ROOT/kernel-build/7a/out/kernel_p41_7a_ksu_v2_susfs_p0.img"
V1IMG="$ROOT/kernel-build/7a/out/kernel_p41_7a_ksu_v1.img"
ORIG="$ROOT/tools/root/kernel_p41_orig.img"

PASS=0; FAIL=0
ok() { echo "  [PASS] $*"; PASS=$((PASS+1)); }
ng() { echo "  [FAIL] $*"; FAIL=$((FAIL+1)); }
die() { echo; echo "!! $*"; exit 1; }
trim() { printf '%s' "$1" | tr -d ' \r\n'; }
getv() { printf '%s\n' "$1" | tr -d '\r' | sed -n "s/^$2=//p" | head -1; }
# 去掉每次开机都会变化的 bootloader 计时 token（sbl1_boottime=/lk_boottime= 等）再比较 cmdline
norm_cmd() { printf '%s' "$1" | sed -E 's/([a-z0-9_]*boottime)=[0-9]+/\1=*/g' | tr -s ' '; }

[ -f "$IMG" ] || die "找不到 V3 $FEATURE 镜像: $IMG"
[ -f "$FB" ] || die "找不到 fastboot: $FB"

# ---- 探测 adb 端口（默认 5037 或 60254） ----
ADB_PORT=""
if ! "$ADB" devices 2>/dev/null | grep -qw device; then
  if "$ADB" -P 60254 devices 2>/dev/null | grep -qw device; then
    ADB_PORT="-P 60254"
  else
    echo "== adb devices =="; "$ADB" devices 2>&1
    die "没有检测到 adb 设备。请解锁手机、确认 USB 调试已开、数据线已连接。"
  fi
fi
echo "adb 参数: '${ADB_PORT:-默认 5037}'  feature=$FEATURE ($M4_OPT)"

# adb 端口在不同开机/重新枚举后可能在 5037 与 60254 之间切换，每次调用前探测并自动切换
fix_port() {
  "$ADB" $ADB_PORT shell true >/dev/null 2>&1 && return 0
  local alt
  if [ "$ADB_PORT" = "-P 60254" ]; then alt=""; else alt="-P 60254"; fi
  if "$ADB" $alt shell true >/dev/null 2>&1; then ADB_PORT="$alt"; return 0; fi
  return 1
}
rsu() { fix_port; "$ADB" $ADB_PORT shell "su -c \"$1\"" 2>&1 | tr -d '\r'; }
shs() { fix_port; "$ADB" $ADB_PORT shell "$1" 2>&1 | tr -d '\r'; }

wait_boot() {
  local i st alt
  for i in $(seq 1 80); do
    st=$("$ADB" $ADB_PORT shell getprop sys.boot_completed 2>/dev/null | tr -d '\r\n ')
    if [ "$st" = "1" ]; then return 0; fi
    if [ "$ADB_PORT" = "-P 60254" ]; then alt=""; else alt="-P 60254"; fi
    st=$("$ADB" $alt shell getprop sys.boot_completed 2>/dev/null | tr -d '\r\n ')
    if [ "$st" = "1" ]; then ADB_PORT="$alt"; return 0; fi
    sleep 3
  done
  return 1
}
wait_su() {
  local i
  for i in $(seq 1 30); do
    if rsu "id" 2>/dev/null | grep -q "uid=0"; then return 0; fi
    sleep 2
  done
  return 1
}
reboot_wait() {
  fix_port
  "$ADB" $ADB_PORT reboot >/dev/null 2>&1 || true
  sleep 5
  wait_boot
}

# ---- 0. 刷机前状态 ----
echo
echo "===== 0. 刷机前状态 ====="
echo "当前 uname: $(rsu 'uname -a')"
OLD_SHA=$(rsu "dd if=/dev/block/platform/soc/7824900.sdhci/by-name/kernel bs=1M 2>/dev/null | sha256sum" | awk '{print $1}')
IMG_SHA=$(sha256sum "$IMG" 2>/dev/null | awk '{print $1}')
echo "当前 p41 sha256: ${OLD_SHA:-未知}"
echo "V3 $FEATURE 镜像 sha256: $IMG_SHA"

if [ "$NOFLASH" = "0" ]; then
  echo
  echo "===== 1. 刷入 V3 $FEATURE 镜像（fastboot flash kernel） ====="
  fix_port
  "$ADB" $ADB_PORT reboot bootloader 2>&1 | tr -d '\r'
  FOUND=0
  for i in $(seq 1 40); do
    if "$FB" devices 2>/dev/null | grep -q fastboot; then FOUND=1; break; fi
    sleep 2
  done
  [ "$FOUND" = "1" ] || die "40 次轮询未看到 fastboot 设备；确认手机已进 fastboot（音量下+电源）。"
  "$FB" devices
  "$FB" flash kernel "$IMG" || die "fastboot flash kernel 失败！可用原厂回来: $FB flash kernel \"$ORIG\""
  "$FB" reboot
  echo "等待系统开机（最多 240 秒）..."
  if ! wait_boot; then
    echo "!! 240 秒内未检测到 sys.boot_completed=1。"
    echo "!! 若确实变砖：关机后音量下+电源进 fastboot，执行："
    echo "   \"$FB\" flash kernel \"$V2IMG\" && \"$FB\" reboot"
    exit 1
  fi
  echo "系统已开机。"
  sleep 5
fi

echo
echo "等待 su 就绪（最多 60 秒）..."
wait_su || die "su 不可用（等待超时）"

# ---- 2. 基础验证 ----
echo
echo "===== 2. 开机 / root / 运行镜像检查 ====="
UA=$(rsu "uname -a")
echo "uname -a: $UA"
case "$UA" in
  *"3.18.66-g966d209"*"aarch64"*) ok "内核版本串为原厂 3.18.66-g966d209 aarch64" ;;
  *) ng "内核版本串异常" ;;
esac

CUR_SHA=$(rsu "dd if=/dev/block/platform/soc/7824900.sdhci/by-name/kernel bs=1M 2>/dev/null | sha256sum" | awk '{print $1}')
echo "运行中 p41 sha256: ${CUR_SHA:-未知}"
[ "$CUR_SHA" = "$IMG_SHA" ] && ok "p41 运行镜像与 V3 $FEATURE 镜像一致" || ng "p41 镜像不一致（期望 $IMG_SHA，实际 $CUR_SHA）"

IDOUT=$(rsu "id")
echo "su -c id: $IDOUT"
case "$IDOUT" in *"uid=0"*) ok "su 可用（uid=0）" ;; *) ng "su 不可用" ;; esac
CTX=$(rsu "cat /proc/self/attr/current")
echo "su 上下文: $CTX"
case "$CTX" in *"ksu"*) ok "su 上下文为 ksu 域" ;; *) ng "su 上下文不是 ksu 域" ;; esac
SHID=$(shs "id; cat /proc/self/attr/current")
echo "adb shell 身份: $(printf '%s' "$SHID" | tr '\n' ' ')"
case "$SHID" in *"uid=2000"*"shell"*) ok "adb shell 为非 ksu 域（uid=2000/shell）" ;; *) ng "adb shell 身份异常: $SHID" ;; esac

# ---- 3. ksud susfs show / enabled_features ----
echo
echo "===== 3. ksud susfs show ====="
KSUD=""
for c in /data/adb/ksud /data/adb/ksu/bin/ksud; do
  fix_port
  if "$ADB" $ADB_PORT shell "su -c 'test -x $c'" >/dev/null 2>&1; then KSUD="$c"; break; fi
done
[ -n "$KSUD" ] || die "找不到可执行的 ksud（/data/adb/ksud 或 /data/adb/ksu/bin/ksud）"
echo "ksud: $KSUD"

VER=$(rsu "$KSUD susfs show version")
echo "show version: $VER"
case "$VER" in v2.4.0*) ok "SUSFS 版本 v2.4.0" ;; *) ng "show version 异常: $VER" ;; esac

VAR=$(rsu "$KSUD susfs show variant")
echo "show variant: $VAR"
case "$VAR" in *NON-GKI*) ok "variant=NON-GKI" ;; *) ng "show variant 异常: $VAR" ;; esac

FEAT=$(rsu "$KSUD susfs show enabled_features")
echo "show enabled_features:"; echo "$FEAT" | sed 's/^/    /'
for f in CONFIG_KSU_SUSFS_SUS_PATH CONFIG_KSU_SUSFS_SUS_KSTAT CONFIG_KSU_SUSFS_SPOOF_UNAME CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS; do
  case "$FEAT" in *"$f"*) ok "enabled_features 含 $f" ;; *) ng "enabled_features 缺 $f" ;; esac
done
if [ "$FEATURE" = "all" ]; then
  for f in $M4_LIST; do
    case "$FEAT" in *"$f"*) ok "enabled_features 含 $f" ;; *) ng "enabled_features 缺 $f" ;; esac
  done
  NF=$(printf '%s\n' "$FEAT" | grep -o 'CONFIG_KSU_SUSFS_[A-Z_]*' | sort -u | grep -c . || true)
  [ "${NF:-0}" = "9" ] && ok "enabled_features 恰为 9 项（4 P0 + 5 M4 全开）" || ng "enabled_features 项数异常: ${NF:-0}（期望 9）"
else
case "$FEAT" in
  *"$M4_OPT"*) ok "enabled_features 含 $M4_OPT（V3 $FEATURE）" ;;
  *) ng "enabled_features 缺 $M4_OPT（V3 $FEATURE）" ;;
esac
for f in $M4_LIST; do
  if [ "$f" != "$M4_OPT" ]; then
    case "$FEAT" in *"$f"*) ng "V3 $FEATURE 不应启用 $f" ;; *) ok "V3 $FEATURE 未启用 $f" ;; esac
  fi
done
NF=$(printf '%s\n' "$FEAT" | grep -o 'CONFIG_KSU_SUSFS_[A-Z_]*' | sort -u | grep -c . || true)
[ "${NF:-0}" = "5" ] && ok "enabled_features 恰为 5 项（4 P0 + $FEATURE）" || ng "enabled_features 项数异常: ${NF:-0}（期望 5）"
fi

# ---- 4. kallsyms 隐藏 ----
echo
echo "===== 4. /proc/kallsyms 符号隐藏 ====="
TOTAL=$(trim "$(rsu 'wc -l < /proc/kallsyms')")
OKSYM=$(trim "$(rsu 'grep -c commit_creds /proc/kallsyms')")
HID=$(trim "$(rsu "grep -cE 'ksu_|susfs_|ksud|kernelsu_|escape_to_root|escape_with_root|setup_ksu_cred' /proc/kallsyms")")
echo "kallsyms 总行数=$TOTAL  含commit_creds行数=$OKSYM  命中ksu/susfs模式行数=$HID"
case "$TOTAL" in ''|*[!0-9]*) ng "无法读取 /proc/kallsyms 行数" ;; *) [ "$TOTAL" -gt 1000 ] && ok "kallsyms 可读（$TOTAL 行）" || ng "kallsyms 行数异常($TOTAL)" ;; esac
case "$OKSYM" in ''|*[!0-9]*) ng "commit_creds 计数异常" ;; *) [ "$OKSYM" -ge 1 ] && ok "正常符号仍存在（commit_creds=$OKSYM）" || ng "commit_creds 不见了" ;; esac
[ "$HID" = "0" ] && ok "ksu_/susfs_/ksud 符号已全部隐藏" || ng "仍有 $HID 个 ksu/susfs 相关符号可见"

# ---- 5. spoof_uname ----
echo
echo "===== 5. spoof_uname ====="
R0=$(rsu "uname -r"); V0=$(rsu "uname -v")
echo "原始 uname -r: $R0"
echo "原始 uname -v: $V0"
rsu "$KSUD susfs set_uname 6.1.99-susfstest 4.19.1-susfstest" >/dev/null
R1=$(rsu "uname -r"); V1=$(rsu "uname -v")
echo "伪造后 uname -r: $R1"
echo "伪造后 uname -v: $V1"
if [ "$R1" = "6.1.99-susfstest" ] && [ "$V1" = "4.19.1-susfstest" ]; then
  ok "uname -r/-v 被按参数顺序伪造（-r=参数1, -v=参数2）"
elif [ "$R1" = "4.19.1-susfstest" ] && [ "$V1" = "6.1.99-susfstest" ]; then
  ok "uname 被伪造（CLI 参数顺序相反: -r=参数2, -v=参数1）"
else
  ng "uname 伪造未生效: -r=$R1 -v=$V1"
fi
rsu "$KSUD susfs set_uname default default" >/dev/null
R2=$(rsu "uname -r"); V2=$(rsu "uname -v")
echo "恢复后 uname -r: $R2"
[ "$R2" = "$R0" ] && [ "$V2" = "$V0" ] && ok "set_uname default default 恢复原厂串" || ng "默认恢复失败 ($R2 / $V2)"

# ---- 6. sus_path ----
echo
echo "===== 6. sus_path（对 app uid 隐藏路径） ====="
rsu "rm -rf /data/local/tmp/sus_hide" >/dev/null
rsu "mkdir -p /data/local/tmp/sus_hide" >/dev/null
rsu "printf hidden_ok > /data/local/tmp/sus_hide/file" >/dev/null
rsu "chmod 755 /data/local/tmp/sus_hide /data/local/tmp/sus_hide/file" >/dev/null
echo "add_sus_path 返回: [$(rsu "$KSUD susfs add_sus_path /data/local/tmp/sus_hide")]"

APPUID=$(trim "$(rsu "su 10123 -c 'id -u'")")
[ "$APPUID" = "10123" ] || APPUID=$(trim "$(rsu "su -c 'id -u' 10123")")
echo "app 测试进程 (su 10123) uid=$APPUID"
if [ "$APPUID" != "10123" ]; then
  ng "无法用 su 10123 切到 app uid（跳过 sus_path/sus_kstat 的 app 侧验证）"
else
  RCAT=$(rsu "cat /data/local/tmp/sus_hide/file")
  [ "$RCAT" = "hidden_ok" ] && ok "root 仍能看到被隐藏路径" || ng "root 读取异常: $RCAT"
  ALS=$(rsu "su 10123 -c 'ls /data/local/tmp/sus_hide 2>&1'")
  echo "app ls 结果: $ALS"
  case "$ALS" in *"No such file"*) ok "app uid 无法列举被隐藏目录" ;; *) ng "app uid 仍能看到目录: $ALS" ;; esac
  ACAT=$(rsu "su 10123 -c 'cat /data/local/tmp/sus_hide/file 2>&1'")
  echo "app cat 结果: $ACAT"
  case "$ACAT" in *"No such file"*) ok "app uid 无法读取被隐藏文件" ;; *) ng "app uid 仍能读取文件: $ACAT" ;; esac

  # ---- 7. sus_kstat ----
  echo
  echo "===== 7. sus_kstat（app 看到旧 inode 号，root 看到新 inode 号） ====="
  rsu "rm -f /data/local/tmp/ksfile /data/local/tmp/ksb" >/dev/null
  rsu "printf AAAAAAAAAA > /data/local/tmp/ksfile" >/dev/null
  rsu "printf BBBBBBBBBB > /data/local/tmp/ksb" >/dev/null
  rsu "chmod 644 /data/local/tmp/ksfile /data/local/tmp/ksb" >/dev/null
  ino_of() { local o; o=$(rsu "$1"); echo "$o" | awk '{print $1}'; }
  INA=$(ino_of "ls -i /data/local/tmp/ksfile")
  INB=$(ino_of "ls -i /data/local/tmp/ksb")
  echo "原文件 inode=$INA  替换文件 inode=$INB"
  echo "add_sus_kstat 返回: [$(rsu "$KSUD susfs add_sus_kstat /data/local/tmp/ksfile")]"
  rsu "mv -f /data/local/tmp/ksb /data/local/tmp/ksfile" >/dev/null
  echo "update_sus_kstat 返回: [$(rsu "$KSUD susfs update_sus_kstat /data/local/tmp/ksfile")]"
  INROOT=$(ino_of "ls -i /data/local/tmp/ksfile")
  INAPP=$(ino_of "su 10123 -c 'ls -i /data/local/tmp/ksfile'")
  echo "root 看到的 inode=$INROOT（期望 $INB）"
  echo "app  看到的 inode=$INAPP（期望 $INA）"
  [ "$INROOT" = "$INB" ] && ok "root 看到真实新 inode" || ng "root inode 异常: $INROOT != $INB"
  if [ "$INAPP" = "$INA" ] && [ "$INA" != "$INB" ]; then
    ok "app 看到被伪造的旧 inode（sus_kstat 生效）"
  else
    ng "app inode 伪造未生效: $INAPP（期望 $INA）"
  fi
fi

# =====================================================================
# 8. M4 专项验证
# =====================================================================
case "$FEATURE" in

all)
  echo
  echo "===== 8. 合并版（9 项全开）专项验证：5 项 M4 同时启用下逐项过一遍 ====="

  # ---- 8.1 enable_log ----
  C0=$(trim "$(rsu "dmesg | grep -Fc 'susfs:['")")
  echo "8.1 enable_log: 开启前 dmesg 'susfs:[' 行数=${C0:-空}"
  case "$C0" in ''|*[!0-9]*) ng "无法统计 susfs 日志行数" ;; 0) ok "默认静默（开启前 0 行）" ;; *) ng "开启前已有 $C0 行 SUSFS 日志" ;; esac
  rsu "$KSUD susfs enable_log 1" >/dev/null
  rsu "$KSUD susfs set_uname 6.1.99-logtest 4.19.1-logtest" >/dev/null
  C1=$(trim "$(rsu "dmesg | grep -Fc 'susfs:['")")
  rsu "$KSUD susfs enable_log 0" >/dev/null
  rsu "$KSUD susfs set_uname default default" >/dev/null
  C2=$(trim "$(rsu "dmesg | grep -Fc 'susfs:['")")
  rsu "$KSUD susfs set_uname 6.1.99-logtest 4.19.1-logtest" >/dev/null
  C3=$(trim "$(rsu "dmesg | grep -Fc 'susfs:['")")
  rsu "$KSUD susfs set_uname default default" >/dev/null
  echo "  enable_log=1 后=$C1  关闭基线=$C2  再触发=$C3"
  [ "${C1:-0}" -gt "${C0:-0}" ] 2>/dev/null && ok "enable_log 1 后产生日志（$C0 → $C1）" || ng "enable_log 1 未产生日志"
  [ "${C3:-0}" = "${C2:-0}" ] && ok "enable_log 0 后不再产生日志" || ng "enable_log 0 后仍在产生日志"

  # ---- 8.2 spoof_cmdline ----
  BASE_CMD=$(rsu "cat /proc/cmdline")
  ORIG_R=$(rsu "uname -r")
  rsu "rm -f /data/local/tmp/fake_cmdline" >/dev/null
  rsu "echo androidboot.fake=1 console=ttyMSM0,115200n8 > /data/local/tmp/fake_cmdline; chmod 644 /data/local/tmp/fake_cmdline" >/dev/null
  echo "8.2 spoof_cmdline: set 返回 [$(rsu "$KSUD susfs set_cmdline_or_bootconfig /data/local/tmp/fake_cmdline")]"
  FAKE=$(rsu "cat /proc/cmdline")
  [ "$FAKE" = "androidboot.fake=1 console=ttyMSM0,115200n8" ] && ok "cmdline 伪造生效" || ng "cmdline 伪造失败: $FAKE"
  [ "$(rsu 'uname -r')" = "$ORIG_R" ] && ok "cmdline 伪造期间 uname -r 不变" || ng "uname -r 被改变"
  SHCM=$(shs "cat /proc/cmdline 2>&1")
  case "$SHCM" in *denied*|*not\ permitted*|*Permission*) ok "shell 读 /proc/cmdline 仍被拒" ;; *) ng "shell 读 cmdline 异常: $SHCM" ;; esac

  # ---- 8.3 sus_map ----
  HELPER="$ROOT/kernel-build/7a/out/maps_probe"
  if [ -f "$HELPER" ]; then
    fix_port
    "$ADB" $ADB_PORT push "$HELPER" /data/local/tmp/maps_probe >/dev/null 2>&1 || ng "adb push maps_probe 失败"
    "$ADB" $ADB_PORT shell "chmod 755 /data/local/tmp/maps_probe" >/dev/null 2>&1
    rsu "rm -f /data/local/tmp/susmap_test.bin" >/dev/null
    rsu "dd if=/dev/zero of=/data/local/tmp/susmap_test.bin bs=4096 count=1 2>/dev/null; chmod 644 /data/local/tmp/susmap_test.bin" >/dev/null
    PROBE="/data/local/tmp/maps_probe /data/local/tmp/susmap_test.bin"
    AH0=$(getv "$(rsu "su 10123 -c '$PROBE'")" MAP_HIT_COUNT)
    RH0=$(getv "$(rsu "$PROBE")" MAP_HIT_COUNT)
    echo "8.3 sus_map: 基线 app hit=${AH0:-空} root hit=${RH0:-空}; add_sus_map 返回 [$(rsu "$KSUD susfs add_sus_map /data/local/tmp/susmap_test.bin")]"
    APP2=$(rsu "su 10123 -c '$PROBE'")
    AH1=$(getv "$APP2" MAP_HIT_COUNT); AT1=$(getv "$APP2" MAPS_TOTAL_LINES)
    RH1=$(getv "$(rsu "$PROBE")" MAP_HIT_COUNT)
    echo "  标记后 app hit=${AH1:-空} total=${AT1:-空} root hit=${RH1:-空}"
    [ "${AH0:-0}" -ge 1 ] && ok "基线 app 可见映射（hit=$AH0）" || ng "基线 app 未见测试文件"
    [ "$AH1" = "0" ] && [ "${AT1:-0}" -ge 4 ] && ok "标记后 app maps 隐藏且其余正常（hit=0 total=$AT1）" || ng "sus_map 隐藏失败: $APP2"
    [ "${RH1:-0}" -ge 1 ] && ok "root 仍可见（hit=$RH1）" || ng "root 被误隐藏"
    [ "$(trim "$(rsu "su 10123 -c 'grep -Fc susmap_test.bin /proc/self/smaps'")")" = "0" ] && ok "app smaps 亦隐藏" || ng "app smaps 仍有测试文件"
  else
    ng "缺少 maps_probe（7a/out/maps_probe）"
  fi

  # ---- 8.4 sus_mount ----
  MNT=/data/local/tmp/susmnt; SRC=/data/local/tmp/susmnt_src
  rsu "umount $MNT 2>/dev/null; umount $SRC 2>/dev/null; rm -rf $MNT $SRC; mkdir -p $MNT $SRC" >/dev/null
  MODE=""
  MOUT=$(rsu "mount --bind $SRC $MNT 2>&1; echo rc=\$?")
  case "$MOUT" in *rc=0*) MODE=bind ;; esac
  if [ -z "$MODE" ]; then
    MOUT=$(rsu "mount -t tmpfs none $MNT 2>&1; echo rc=\$?")
    case "$MOUT" in *rc=0*) MODE=tmpfs ;; esac
  fi
  echo "8.4 sus_mount: 挂载方式=${MODE:-失败}"
  if [ -n "$MODE" ]; then
    rsu "chmod 777 $SRC 2>/dev/null; echo probe > $MNT/probe_file; chmod 777 $MNT; chmod 666 $MNT/probe_file" >/dev/null
    MID=$(printf '%s\n' "$(rsu "grep -F ' $MNT ' /proc/self/mountinfo")" | awk '{print $1}' | head -1)
    NMAX=$(rsu "cat /proc/self/mountinfo" | awk '$1 < 2000000000 { if ($1+0 > m) m = $1+0 } END { print m+0 }')
    echo "  假 mnt_id=${MID:-空} 普通挂载 max=${NMAX:-空}"
    [ "${MID:-0}" -ge 2000000000 ] 2>/dev/null && ok "su 域挂载获假 mnt_id=$MID" || ng "sus 挂载 mnt_id 异常: $MID"
    [ "${NMAX:-999999}" -lt 10000 ] && ok "普通挂载 mnt_id 正常（max=$NMAX）" || ng "普通挂载 mnt_id 被拉高（$NMAX）"
    rsu "$KSUD susfs hide_sus_mnts_for_non_su_procs 1" >/dev/null
    H1=$(trim "$(shs "grep -Fc ' $MNT ' /proc/self/mountinfo")")
    H2=$(trim "$(shs "grep -Fc ' $MNT ' /proc/self/mounts")")
    H3=$(trim "$(shs "grep -Fc ' $MNT ' /proc/self/mountstats 2>/dev/null")")
    HS=$(rsu "grep -F ' $MNT ' /proc/self/mountinfo")
    echo "  开关=1: shell mountinfo=$H1 mounts=$H2 mountstats=$H3, su 可见=$([ -n "$HS" ] && echo yes || echo no)"
    [ "$H1" = "0" ] && [ "$H2" = "0" ] && [ "$H3" = "0" ] && ok "开关=1 后 shell 三处均看不到 sus 挂载" || ng "shell 仍可见 sus 挂载（$H1/$H2/$H3）"
    [ -n "$HS" ] && ok "su 仍能看到 sus 挂载" || ng "su 也看不到 sus 挂载"
    FD_OUT=$(shs "sh -c 'exec 3<$MNT/probe_file; cat /proc/\$\$/fdinfo/3' 2>&1")
    FID=$(printf '%s\n' "$FD_OUT" | awk -F'\t' '/^mnt_id:/{print $2}' | head -1)
    if [ -n "$FID" ] && [ "$FID" -lt 2000000000 ] 2>/dev/null; then ok "非 ksu 进程 fdinfo 不暴露假 id（mnt_id=$FID）"; else ng "fdinfo 检查失败: [$FD_OUT]"; fi
    rsu "$KSUD susfs hide_sus_mnts_for_non_su_procs 0" >/dev/null
    H4=$(trim "$(shs "grep -Fc ' $MNT ' /proc/self/mountinfo")")
    [ "${H4:-0}" -ge 1 ] && ok "开关=0 后 shell 恢复可见" || ng "开关=0 后 shell 仍不可见"
    rsu "umount $MNT 2>/dev/null; rm -rf $MNT $SRC" >/dev/null
  else
    ng "挂载失败: $MOUT"
  fi

  # ---- 8.5 open_redirect ----
  T=/data/local/tmp/or_target.txt; R=/data/local/tmp/or_redir.txt
  rsu "printf 'ORIGINAL_CONTENT\n' > $T; printf 'REDIRECTED_CONTENT\n' > $R; chmod 644 $T $R" >/dev/null
  echo "8.5 open_redirect: add(scheme 2) 返回 [$(rsu "$KSUD susfs add_open_redirect $T $R 2")]"
  SH2=$(shs "cat $T"); SU2=$(rsu "cat $T")
  [ "$SH2" = "REDIRECTED_CONTENT" ] && [ "$SU2" = "ORIGINAL_CONTENT" ] && ok "scheme 2: shell 重定向 / su 不命中" || ng "scheme 2 异常: shell=[$SH2] su=[$SU2]"
  echo "  add(scheme 0 覆盖) 返回 [$(rsu "$KSUD susfs add_open_redirect $T $R 0")]"
  SH0=$(shs "cat $T"); SU0=$(rsu "cat $T")
  [ "$SH0" = "REDIRECTED_CONTENT" ] && [ "$SU0" = "REDIRECTED_CONTENT" ] && ok "scheme 0 覆盖后 shell/su 均重定向" || ng "scheme 0 异常: shell=[$SH0] su=[$SU0]"

  # ---- 8.6 重启后 9 项保持 + 各状态复位 ----
  echo "重启验证 9 项全开状态与各状态复位..."
  if reboot_wait && wait_su; then
    FEAT2=$(rsu "$KSUD susfs show enabled_features")
    MISS=""
    for f in CONFIG_KSU_SUSFS_SUS_PATH CONFIG_KSU_SUSFS_SUS_KSTAT CONFIG_KSU_SUSFS_SPOOF_UNAME CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS $M4_LIST; do
      case "$FEAT2" in *"$f"*) ;; *) MISS="$MISS $f" ;; esac
    done
    [ -z "$MISS" ] && ok "重启后 9 项仍全部启用" || ng "重启后缺少:$MISS"
    AFT=$(rsu "cat /proc/cmdline")
    [ "$(norm_cmd "$AFT")" = "$(norm_cmd "$BASE_CMD")" ] && ok "重启后 cmdline 恢复原串" || ng "重启后 cmdline 未恢复（长度 ${#AFT}）"
    SH3=$(shs "cat $T")
    [ "$SH3" = "ORIGINAL_CONTENT" ] && ok "重启后 open_redirect 表清空、target 恢复原内容" || ng "重启后仍被重定向: $SH3"
    RE_MAX=$(rsu "cat /proc/self/mountinfo" | awk '$1 < 2000000000 { if ($1+0 > m) m = $1+0 } END { print m+0 }')
    RE_CNT=$(trim "$(rsu "grep -Fc susmnt /proc/self/mountinfo")")
    [ "${RE_MAX:-999999}" -lt 10000 ] && ok "重启后普通挂载 mnt_id 正常（max=$RE_MAX）" || ng "重启后普通挂载异常（$RE_MAX）"
    [ "$RE_CNT" = "0" ] && ok "重启后 susmnt 挂载与开关复位" || ng "重启后仍有 susmnt（$RE_CNT）"
    OOPS=$(rsu "dmesg | grep -E 'Unable to handle kernel|Internal error: Oops|Kernel panic - not syncing|kernel BUG at|Oops: [0-9]' | head -3")
    [ -z "$OOPS" ] && ok "重启后 dmesg 无致命内核错误" || ng "dmesg 发现异常: $OOPS"
  else
    ng "重启或等待开机/su 超时"
  fi
  rsu "rm -rf $T $R /data/local/tmp/fake_cmdline /data/local/tmp/susmap_test.bin /data/local/tmp/maps_probe" >/dev/null
  ;;

enable_log)
  echo
  echo "===== 8. M4 enable_log 专项验证 ====="
  C0=$(trim "$(rsu "dmesg | grep -Fc 'susfs:['")")
  echo "enable_log 之前 dmesg 中 'susfs:[' 行数: ${C0:-空}"
  case "$C0" in ''|*[!0-9]*) ng "无法统计 susfs 日志行数" ;; 0) ok "开启前无 SUSFS 运行期日志（默认静默）" ;; *) ng "开启前已有 $C0 行 SUSFS 运行期日志（应默认关闭）" ;; esac
  echo "enable_log 1 返回: [$(rsu "$KSUD susfs enable_log 1")]"
  rsu "$KSUD susfs set_uname 6.1.99-logtest 4.19.1-logtest" >/dev/null
  rsu "$KSUD susfs set_uname default default" >/dev/null
  C1=$(trim "$(rsu "dmesg | grep -Fc 'susfs:['")")
  echo "触发后 'susfs:[' 行数: ${C1:-空}"
  case "$C1" in ''|*[!0-9]*) ng "无法统计 susfs 日志行数" ;; *) [ "$C1" -ge 1 ] && ok "enable_log 1 后产生 SUSFS 日志（$C1 行）" || ng "enable_log 1 后仍无 SUSFS 日志" ;; esac
  HASU=$(trim "$(rsu "dmesg | grep -F 'susfs:[' | grep -c 'susfs_set_uname'")")
  [ "${HASU:-0}" -ge 1 ] && ok "日志包含 susfs_set_uname 触发记录" || ng "未看到 susfs_set_uname 日志"
  echo "enable_log 0 返回: [$(rsu "$KSUD susfs enable_log 0")]"
  C2=$(trim "$(rsu "dmesg | grep -Fc 'susfs:['")")
  rsu "$KSUD susfs set_uname 6.1.99-logtest2 4.19.1-logtest2" >/dev/null
  rsu "$KSUD susfs set_uname default default" >/dev/null
  C3=$(trim "$(rsu "dmesg | grep -Fc 'susfs:['")")
  echo "关闭后基线=$C2  再触发后=$C3"
  if [ -n "$C2" ] && [ "$C2" = "$C3" ]; then
    ok "enable_log 0 后不再产生 SUSFS 日志"
  else
    ng "enable_log 0 后日志仍变化（$C2 -> $C3）"
  fi
  SHLOG=$(shs "dmesg 2>&1 | head -1")
  case "$SHLOG" in
    *Permission\ denied*|*not\ permitted*|*Permission*|*klogctl*) ok "adb shell 仍无法读取 dmesg（权限未变）" ;;
    *) ng "adb shell dmesg 未被拒绝: $SHLOG" ;;
  esac
  ;;

spoof_cmdline)
  echo
  echo "===== 8. M4 spoof_cmdline 专项验证 ====="
  BASE_CMD=$(rsu "cat /proc/cmdline")
  echo "原 cmdline 长度=${#BASE_CMD}，开头: $(printf '%s' "$BASE_CMD" | cut -c1-90)"
  [ -n "$BASE_CMD" ] && ok "读取到原 /proc/cmdline" || ng "无法读取原 /proc/cmdline"
  ORIG_R=$(rsu "uname -r")
  rsu "rm -f /data/local/tmp/fake_cmdline" >/dev/null
  rsu "echo androidboot.fake=1 console=ttyMSM0,115200n8 > /data/local/tmp/fake_cmdline" >/dev/null
  rsu "chmod 644 /data/local/tmp/fake_cmdline" >/dev/null
  echo "set_cmdline_or_bootconfig 返回: [$(rsu "$KSUD susfs set_cmdline_or_bootconfig /data/local/tmp/fake_cmdline")]"
  FAKE=$(rsu "cat /proc/cmdline")
  echo "设置后 cmdline: [$FAKE]"
  [ "$FAKE" = "androidboot.fake=1 console=ttyMSM0,115200n8" ] && ok "cmdline 已被伪造为指定内容" || ng "cmdline 伪造失败: $FAKE"
  [ "$(rsu 'uname -r')" = "$ORIG_R" ] && ok "uname -r 未受影响" || ng "uname -r 被意外改变"
  SHCM=$(shs "cat /proc/cmdline 2>&1")
  case "$SHCM" in *Permission\ denied*|*not\ permitted*|*Permission*) ok "adb shell 读 /proc/cmdline 仍被拒" ;; *) ng "adb shell 读 cmdline 异常: $SHCM" ;; esac
  echo "重启以验证 cmdline 恢复..."
  if reboot_wait && wait_su; then
    FEAT2=$(rsu "$KSUD susfs show enabled_features")
    case "$FEAT2" in *"$M4_OPT"*) ok "重启后仍为 V3 $FEATURE（enabled_features 含 $M4_OPT）" ;; *) ng "重启后 enabled_features 异常" ;; esac
    AFTER=$(rsu "cat /proc/cmdline")
    if [ "$(norm_cmd "$AFTER")" = "$(norm_cmd "$BASE_CMD")" ]; then
      ok "重启后 /proc/cmdline 恢复原串（忽略每次开机变化的 *boottime 计时 token）"
    else
      echo "  重启前: $(printf '%s' "$BASE_CMD" | cut -c1-120)"
      echo "  重启后: $(printf '%s' "$AFTER" | cut -c1-120)"
      ng "重启后 cmdline 未恢复（长度 ${#AFTER}）"
    fi
    rsu "rm -f /data/local/tmp/fake_cmdline" >/dev/null
  else
    ng "重启或等待开机/su 超时"
  fi
  ;;

sus_map)
  echo
  echo "===== 8. M4 sus_map 专项验证（方案 B：uid-only 资格宏） ====="
  HELPER="$ROOT/kernel-build/7a/out/maps_probe"
  if [ ! -f "$HELPER" ]; then
    ng "缺少本地探针 maps_probe（$HELPER 不存在，WSL 里可能未编译成功）"
  else
    fix_port
    "$ADB" $ADB_PORT push "$HELPER" /data/local/tmp/maps_probe >/dev/null 2>&1 || ng "adb push maps_probe 失败"
    "$ADB" $ADB_PORT shell "chmod 755 /data/local/tmp/maps_probe" >/dev/null 2>&1
    rsu "rm -f /data/local/tmp/susmap_test.bin" >/dev/null
    rsu "dd if=/dev/zero of=/data/local/tmp/susmap_test.bin bs=4096 count=1 2>/dev/null" >/dev/null
    rsu "chmod 644 /data/local/tmp/susmap_test.bin" >/dev/null
    PROBE="/data/local/tmp/maps_probe /data/local/tmp/susmap_test.bin"
    ROOT_OUT=$(rsu "$PROBE")
    APP_OUT=$(rsu "su 10123 -c '$PROBE'")
    RH=$(getv "$ROOT_OUT" MAP_HIT_COUNT)
    AH=$(getv "$APP_OUT" MAP_HIT_COUNT)
    AT=$(getv "$APP_OUT" MAPS_TOTAL_LINES)
    echo "基线探针: root(uid0) hit=${RH:-空}  app(uid10123) hit=${AH:-空} total=${AT:-空}"
    case "$RH" in ''|*[!0-9]*) ng "root 探针输出异常: $ROOT_OUT" ;; *) [ "$RH" -ge 1 ] && ok "基线 root 的 maps 可见 susmap_test.bin" || ng "基线 root 的 maps 未见测试文件（探针异常）" ;; esac
    case "$AH" in ''|*[!0-9]*) ng "app 探针输出异常: $APP_OUT" ;; *) [ "$AH" -ge 1 ] && ok "基线 app(uid10123) 的 maps 可见 susmap_test.bin" || ng "基线 app 的 maps 未见测试文件（探针异常）" ;; esac
    case "$AT" in ''|*[!0-9]*) ng "app 探针总行数异常" ;; *) [ "$AT" -ge 4 ] && ok "app 探针 maps 非空（$AT 行）" || ng "app 探针 maps 行数过少($AT)" ;; esac
    echo "add_sus_map 返回: [$(rsu "$KSUD susfs add_sus_map /data/local/tmp/susmap_test.bin")]"
    APP_OUT2=$(rsu "su 10123 -c '$PROBE'")
    ROOT_OUT2=$(rsu "$PROBE")
    AH2=$(getv "$APP_OUT2" MAP_HIT_COUNT)
    AT2=$(getv "$APP_OUT2" MAPS_TOTAL_LINES)
    RH2=$(getv "$ROOT_OUT2" MAP_HIT_COUNT)
    echo "标记后探针: root hit=${RH2:-空}  app hit=${AH2:-空} total=${AT2:-空}"
    if [ "$AH2" = "0" ] && [ "${AT2:-0}" -ge 4 ] && [ "${AT2:-0}" -lt "${AT:-0}" ]; then
      ok "app(uid10123) 的 maps 中 susmap_test.bin 已隐藏且其余 maps 正常（$AT2 行）"
    else
      ng "app maps 隐藏失败: hit=${AH2:-空} total=${AT2:-空}; 输出: $APP_OUT2"
    fi
    case "$RH2" in ''|*[!0-9]*) ng "root 复测输出异常" ;; *) [ "$RH2" -ge 1 ] && ok "root(uid0) 的 maps 不受影响（仍可见）" || ng "root 的 maps 被误隐藏" ;; esac
    # smaps 也走 show_smap 早退
    SMAPS_HIT=$(trim "$(rsu "su 10123 -c 'grep -Fc susmap_test.bin /proc/self/smaps'")")
    [ "$SMAPS_HIT" = "0" ] && ok "app 的 /proc/self/smaps 也不含测试文件（show_smap 早退生效）" || ng "app smaps 仍含测试文件（$SMAPS_HIT）"
    rsu "rm -f /data/local/tmp/susmap_test.bin" >/dev/null
    echo "提示：sus_map 标记在内核内存，重启后清空。"
  fi
  ;;

sus_mount)
  echo
  echo "===== 8. M4 sus_mount 专项验证 ====="
  MNT=/data/local/tmp/susmnt
  SRC=/data/local/tmp/susmnt_src
  rsu "umount $MNT 2>/dev/null; umount $SRC 2>/dev/null; rm -rf $MNT $SRC; mkdir -p $MNT $SRC; echo hi > $SRC/hello" >/dev/null
  MOUNT_MODE=""
  # 优先 bind：源文件在 /data/local/tmp（shell_data_file），shell 域能直接打开，便于验证 fdinfo；
  # tmpfs 挂载的文件在 shell 域会被 SELinux 拒绝打开（之前踩过），仅作回退。
  MOUT=$(rsu "mount --bind $SRC $MNT 2>&1; echo rc=\$?")
  echo "bind 挂载结果: $(printf '%s' "$MOUT" | tr '\n' ' ')"
  case "$MOUT" in *rc=0*) MOUNT_MODE=bind ;; esac
  if [ -z "$MOUNT_MODE" ]; then
    MOUT=$(rsu "mount -t tmpfs none $MNT 2>&1; echo rc=\$?")
    echo "tmpfs 挂载结果: $(printf '%s' "$MOUT" | tr '\n' ' ')"
    case "$MOUT" in *rc=0*) MOUNT_MODE=tmpfs ;; esac
  fi
  if [ -z "$MOUNT_MODE" ]; then
    ng "su 域下 tmpfs/bind 挂载均失败，无法继续 SUS_MOUNT 验证"
    rsu "rm -rf $MNT $SRC" >/dev/null
  else
    echo "挂载方式: $MOUNT_MODE"
    rsu "chmod 777 $SRC 2>/dev/null; echo probe > $MNT/probe_file; chmod 777 $MNT; chmod 666 $MNT/probe_file" >/dev/null
    SU_MI=$(rsu "grep -F ' $MNT ' /proc/self/mountinfo")
    echo "su 视角 mountinfo: $SU_MI"
    MID=$(printf '%s\n' "$SU_MI" | awk '{print $1}' | head -1)
    echo "sus 挂载 mnt_id=$MID"
    case "$MID" in ''|*[!0-9]*) ng "未取到 sus 挂载 mnt_id" ;; *) [ "$MID" -ge 2000000000 ] && ok "su 域挂载获得假 mnt_id（$MID >= 2000000000）" || ng "sus 挂载 mnt_id 不是假 id: $MID" ;; esac
    SU_ALL=$(rsu "cat /proc/self/mountinfo")
    NORM_CNT=$(printf '%s\n' "$SU_ALL" | awk '$1 < 2000000000 { c++ } END { print c+0 }')
    NORM_MAX=$(printf '%s\n' "$SU_ALL" | awk '$1 < 2000000000 { if ($1+0 > m) m = $1+0 } END { print m+0 }')
    echo "普通挂载 id 数=$NORM_CNT 最大普通 id=$NORM_MAX"
    if [ "${NORM_CNT:-0}" -ge 40 ] && [ "${NORM_MAX:-999999}" -lt 10000 ]; then
      ok "普通系统挂载 mnt_id 未被假 id 拉高（count=$NORM_CNT max=$NORM_MAX）"
    else
      ng "普通系统挂载 mnt_id 异常（count=$NORM_CNT max=$NORM_MAX）"
    fi

    # 开关默认 0：shell（非 ksu 域）仍可见
    SH_MI0=$(trim "$(shs "grep -Fc ' $MNT ' /proc/self/mountinfo")")
    SH_MO0=$(trim "$(shs "grep -Fc ' $MNT ' /proc/self/mounts")")
    echo "开关=0 时 shell 视角: mountinfo=$SH_MI0 mounts=$SH_MO0"
    case "$SH_MI0" in ''|*[!0-9]*) ng "shell 无法读取 mountinfo" ;; *) [ "$SH_MI0" -ge 1 ] && ok "默认开关=0：shell 仍能看到 sus 挂载（mountinfo）" || ng "默认开关=0 时 shell 看不到 sus 挂载" ;; esac

    echo "hide_sus_mnts_for_non_su_procs 1 返回: [$(rsu "$KSUD susfs hide_sus_mnts_for_non_su_procs 1")]"
    SH_MI1=$(trim "$(shs "grep -Fc ' $MNT ' /proc/self/mountinfo")")
    SH_MO1=$(trim "$(shs "grep -Fc ' $MNT ' /proc/self/mounts")")
    SH_MS1=$(trim "$(shs "grep -Fc ' $MNT ' /proc/self/mountstats 2>/dev/null")")
    echo "开关=1 时 shell 视角: mountinfo=$SH_MI1 mounts=$SH_MO1 mountstats=$SH_MS1"
    [ "$SH_MI1" = "0" ] && ok "开关=1：shell 在 /proc/self/mountinfo 看不到 sus 挂载" || ng "shell mountinfo 仍可见（$SH_MI1）"
    [ "$SH_MO1" = "0" ] && ok "开关=1：shell 在 /proc/self/mounts 看不到 sus 挂载" || ng "shell mounts 仍可见（$SH_MO1）"
    [ "$SH_MS1" = "0" ] && ok "开关=1：shell 在 /proc/self/mountstats 看不到 sus 挂载" || ng "shell mountstats 仍可见（$SH_MS1）"
    SU_MI1=$(rsu "grep -F ' $MNT ' /proc/self/mountinfo")
    [ -n "$SU_MI1" ] && ok "开关=1：su（ksu 域）仍能看到 sus 挂载" || ng "开关=1 时 su 也看不到 sus 挂载"

    # fdinfo 泄漏检查（非 ksu 域读取者）
    # 注意：Android mksh 给重定向 fd 设了 CLOEXEC，cat 子进程看不到 fd3，要读 shell 自己的 /proc/$$/fdinfo/3
    FD_OUT=$(shs "sh -c 'exec 3<$MNT/probe_file; cat /proc/\$\$/fdinfo/3' 2>&1")
    FID=$(printf '%s\n' "$FD_OUT" | awk -F'\t' '/^mnt_id:/{print $2}' | head -1)
    echo "shell 进程 fdinfo mnt_id=${FID:-无}; 输出: $(printf '%s' "$FD_OUT" | tr '\n' ' ' | cut -c1-140)"
    if [ -z "$FID" ]; then
      ng "shell 进程 fdinfo 探测失败（可能 SELinux 不允许 shell 打开 tmpfs 文件）"
    elif [ "$FID" -lt 2000000000 ] 2>/dev/null; then
      ok "非 ksu 进程 fdinfo 不再暴露假 mnt_id（mnt_id=$FID）"
    else
      ng "非 ksu 进程 fdinfo 仍暴露假 mnt_id=$FID"
    fi

    echo "hide_sus_mnts_for_non_su_procs 0 返回: [$(rsu "$KSUD susfs hide_sus_mnts_for_non_su_procs 0")]"
    SH_MI2=$(trim "$(shs "grep -Fc ' $MNT ' /proc/self/mountinfo")")
    [ "$SH_MI2" -ge 1 ] 2>/dev/null && ok "开关=0：shell 又能看到 sus 挂载（双向有效）" || ng "开关=0 后 shell 仍看不到 sus 挂载（$SH_MI2）"

    rsu "umount $MNT 2>/dev/null" >/dev/null
    rsu "rm -rf $MNT $SRC" >/dev/null
    LEFT=$(trim "$(rsu "grep -Fc ' $MNT ' /proc/self/mountinfo")")
    [ "$LEFT" = "0" ] && ok "清理后无残留 susmnt 挂载" || ng "清理后仍有 susmnt 挂载（$LEFT）"

    echo "重启验证稳定性与复位..."
    if reboot_wait && wait_su; then
      FEAT2=$(rsu "$KSUD susfs show enabled_features")
      case "$FEAT2" in *"$M4_OPT"*) ok "重启后仍为 V3 $FEATURE" ;; *) ng "重启后 enabled_features 异常" ;; esac
      RE_MAX=$(rsu "cat /proc/self/mountinfo" | awk '$1 < 2000000000 { if ($1+0 > m) m = $1+0 } END { print m+0 }')
      RE_CNT=$(trim "$(rsu "grep -Fc susmnt /proc/self/mountinfo")")
      echo "重启后普通挂载最大 id=$RE_MAX，susmnt 命中=$RE_CNT"
      [ "${RE_MAX:-999999}" -lt 10000 ] && ok "重启后普通挂载 mnt_id 正常（max=$RE_MAX）" || ng "重启后普通挂载 mnt_id 异常（max=$RE_MAX）"
      [ "$RE_CNT" = "0" ] && ok "重启后 susmnt 挂载与开关已复位" || ng "重启后仍见 susmnt（$RE_CNT）"
      # 只看致命内核错误；原厂 3.18 自带的开机 WARN（fingerprint_probe 无效 GPIO、kgsl debugfs、subsystem_restart 等）不算
      OOPS=$(rsu "dmesg | grep -E 'Unable to handle kernel|Internal error: Oops|Kernel panic - not syncing|kernel BUG at|Oops: [0-9]' | head -3")
      [ -z "$OOPS" ] && ok "重启后 dmesg 无致命内核错误（vendor 自带开机 WARN 已排除）" || ng "dmesg 发现异常: $OOPS"
    else
      ng "重启或等待开机/su 超时"
    fi
  fi
  ;;

open_redirect)
  echo
  echo "===== 8. M4 open_redirect 专项验证（scheme 2 / 0） ====="
  T=/data/local/tmp/or_target.txt
  R=/data/local/tmp/or_redir.txt
  rsu "rm -f $T $R" >/dev/null
  rsu "printf 'ORIGINAL_CONTENT\n' > $T; printf 'REDIRECTED_CONTENT\n' > $R; chmod 644 $T $R" >/dev/null
  B_SH=$(shs "cat $T")
  B_SU=$(rsu "cat $T")
  echo "基线: shell=[$B_SH] su=[$B_SU]"
  [ "$B_SH" = "ORIGINAL_CONTENT" ] && ok "基线 shell 读到原内容" || ng "基线 shell 读取异常: $B_SH"
  [ "$B_SU" = "ORIGINAL_CONTENT" ] && ok "基线 su 读到原内容" || ng "基线 su 读取异常: $B_SU"
  echo "add_open_redirect(scheme 2) 返回: [$(rsu "$KSUD susfs add_open_redirect $T $R 2")]"
  SH2=$(shs "cat $T")
  SU2=$(rsu "cat $T")
  echo "scheme 2: shell=[$SH2] su=[$SU2]"
  [ "$SH2" = "REDIRECTED_CONTENT" ] && ok "scheme 2：非 su 域（shell）打开 target 被重定向" || ng "scheme 2 shell 未重定向: $SH2"
  [ "$SU2" = "ORIGINAL_CONTENT" ] && ok "scheme 2：su（ksu 域）仍读到原内容（不命中）" || ng "scheme 2 su 被意外重定向: $SU2"
  echo "add_open_redirect(scheme 0，覆盖同目标项) 返回: [$(rsu "$KSUD susfs add_open_redirect $T $R 0")]"
  SH0=$(shs "cat $T")
  SU0=$(rsu "cat $T")
  echo "scheme 0: shell=[$SH0] su=[$SU0]"
  [ "$SH0" = "REDIRECTED_CONTENT" ] && ok "scheme 0：shell 打开 target 被重定向" || ng "scheme 0 shell 未重定向: $SH0"
  [ "$SU0" = "REDIRECTED_CONTENT" ] && ok "scheme 0：su(uid0<10000) 也命中重定向（替换旧表项生效）" || ng "scheme 0 su 未重定向: $SU0"
  # 其它系统打开路径回归（重定向期间）
  UNAME_OK=$(rsu "uname -r")
  [ -n "$UNAME_OK" ] && ok "重定向激活期间 su/uname 正常" || ng "重定向期间 su 命令异常"
  echo "重启以验证重定向表清空..."
  if reboot_wait && wait_su; then
    FEAT2=$(rsu "$KSUD susfs show enabled_features")
    case "$FEAT2" in *"$M4_OPT"*) ok "重启后仍为 V3 $FEATURE" ;; *) ng "重启后 enabled_features 异常" ;; esac
    SH3=$(shs "cat $T")
    echo "重启后 shell=[$SH3]"
    [ "$SH3" = "ORIGINAL_CONTENT" ] && ok "重启后重定向表清空，target 恢复原内容" || ng "重启后仍被重定向: $SH3"
    rsu "rm -f $T $R" >/dev/null
  else
    ng "重启或等待开机/su 超时"
  fi
  ;;

esac

echo
echo "===== 结果：feature=$FEATURE  PASS=$PASS  FAIL=$FAIL ====="
echo "回滚到 V2： \"$FB\" flash kernel \"$V2IMG\""
echo "回滚到 V1： \"$FB\" flash kernel \"$V1IMG\""
echo "回滚原厂 ： \"$FB\" flash kernel \"$ORIG\""
[ "$FAIL" = "0" ]
