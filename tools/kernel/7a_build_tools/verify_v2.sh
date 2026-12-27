#!/usr/bin/env bash
# 荣耀 7A (AUM-AL00) V2 (BakaSU rc3 + SUSFS v2.4.0 P0) 刷机 + 实机验证
# 用法（Git Bash 或 WSL bash 均可）：
#   bash kernel-build/7a/verify_v2.sh            # 刷入 V2 镜像并跑全部验证
#   bash kernel-build/7a/verify_v2.sh --noflash  # 不刷机，只跑验证
# 前置：手机开机、已开 USB 调试并连着电脑；当前为 V1（root 可用）
set -uo pipefail

case "$(uname -r)" in
  *icrosoft*|*WSL*) ROOT=<WORK_ROOT> ;;
  *)                ROOT=<WORK_ROOT> ;;
esac

ADB="$ROOT/tools/platform-tools/adb.exe"
FB="$ROOT/tools/platform-tools/fastboot.exe"
IMG="$ROOT/kernel-build/7a/out/kernel_p41_7a_ksu_v2_susfs_p0.img"
V1IMG="$ROOT/kernel-build/7a/out/kernel_p41_7a_ksu_v1.img"
ORIG="$ROOT/tools/root/kernel_p41_orig.img"

NOFLASH=0
[ "${1:-}" = "--noflash" ] && NOFLASH=1

PASS=0; FAIL=0
ok() { echo "  [PASS] $*"; PASS=$((PASS+1)); }
ng() { echo "  [FAIL] $*"; FAIL=$((FAIL+1)); }
die() { echo; echo "!! $*"; exit 1; }

[ -f "$IMG" ] || die "找不到 V2 镜像: $IMG"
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
echo "adb 参数: '${ADB_PORT:-默认 5037}'"

rsu() { "$ADB" $ADB_PORT shell "su -c \"$1\"" 2>&1 | tr -d '\r'; }

# ---- 0. 刷机前状态 ----
echo
echo "===== 0. 刷机前（当前 V1） ====="
echo "当前 uname: $(rsu "uname -a")"
echo "当前 p41 sha256: $(rsu "dd if=/dev/block/platform/soc/7824900.sdhci/by-name/kernel bs=1M 2>/dev/null | sha256sum")"
V1_SHA=$(sha256sum "$V1IMG" 2>/dev/null | awk '{print $1}')
echo "V1 镜像 sha256:  ${V1_SHA:-（缺 $V1IMG）}"
echo "V2 镜像 sha256:  $(sha256sum "$IMG" | awk '{print $1}')"

if [ "$NOFLASH" = "0" ]; then
  echo
  echo "===== 1. 刷入 V2 镜像（fastboot flash kernel） ====="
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
  echo "等待系统开机（最多 180 秒）..."
  BOOTED=0
  for i in $(seq 1 60); do
    st=$("$ADB" $ADB_PORT shell getprop sys.boot_completed 2>/dev/null | tr -d '\r\n ')
    if [ "$st" = "1" ]; then BOOTED=1; break; fi
    if [ "$ADB_PORT" = "-P 60254" ]; then ALT=""; else ALT="-P 60254"; fi
    st=$("$ADB" $ALT shell getprop sys.boot_completed 2>/dev/null | tr -d '\r\n ')
    if [ "$st" = "1" ]; then BOOTED=1; ADB_PORT="$ALT"; break; fi
    sleep 3
  done
  if [ "$BOOTED" != "1" ]; then
    echo "!! 180 秒内未检测到 sys.boot_completed=1。"
    echo "!! 若确实变砖：关机后音量下+电源进 fastboot，执行："
    echo "   \"$FB\" flash kernel \"$ORIG\" && \"$FB\" reboot"
    exit 1
  fi
  echo "系统已开机。"
  sleep 5
fi

echo
echo "等待 su 就绪（最多 40 秒）..."
for i in $(seq 1 20); do
  if rsu "id" 2>/dev/null | grep -q "uid=0"; then break; fi
  sleep 2
done

# ---- 2. 基础验证 ----
echo
echo "===== 2. 开机 / root 基础检查 ====="
UA=$(rsu "uname -a")
echo "uname -a: $UA"
case "$UA" in
  *"3.18.66-g966d209"*"aarch64"*) ok "内核版本串为原厂 3.18.66-g966d209 aarch64" ;;
  *) ng "内核版本串异常" ;;
esac

IDOUT=$(rsu "id")
echo "su -c id: $IDOUT"
case "$IDOUT" in
  *"uid=0"*) ok "su 可用（uid=0）" ;;
  *) ng "su 不可用" ;;
esac
CTX=$(rsu "cat /proc/self/attr/current")
echo "su 上下文: $CTX"
case "$CTX" in
  *"ksu"*) ok "su 上下文为 ksu 域" ;;
  *) ng "su 上下文不是 ksu 域" ;;
esac

# ---- 3. ksud susfs show ----
echo
echo "===== 3. ksud susfs show ====="
KSUD=""
for c in /data/adb/ksud /data/adb/ksu/bin/ksud; do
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
for f in CONFIG_KSU_SUSFS_SUS_MOUNT CONFIG_KSU_SUSFS_OPEN_REDIRECT CONFIG_KSU_SUSFS_SUS_MAP CONFIG_KSU_SUSFS_ENABLE_LOG; do
  case "$FEAT" in *"$f"*) ng "P0 不应启用 $f" ;; *) ok "P0 未启用 $f" ;; esac
done

# ---- 4. kallsyms 隐藏 ----
echo
echo "===== 4. /proc/kallsyms 符号隐藏 ====="
TOTAL=$(rsu "wc -l < /proc/kallsyms" | tr -d ' \r\n')
OKSYM=$(rsu "grep -c commit_creds /proc/kallsyms" | tr -d ' \r\n')
HID=$(rsu "grep -cE 'ksu_|susfs_|ksud|kernelsu_|escape_to_root|escape_with_root|setup_ksu_cred' /proc/kallsyms" | tr -d ' \r\n')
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

APPUID=$(rsu "su 10123 -c 'id -u'")
[ "$APPUID" = "10123" ] || APPUID=$(rsu "su -c 'id -u' 10123")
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

echo
echo "===== 结果：PASS=$PASS  FAIL=$FAIL ====="
echo "提示：sus_path/sus_kstat 标记只在内核内存中，重启手机即恢复；测试文件留在 /data/local/tmp/ 可手动删。"
echo "回滚到 V1 ： fastboot flash kernel \"$V1IMG\""
echo "回滚到原厂： fastboot flash kernel \"$ORIG\""
[ "$FAIL" = "0" ]
