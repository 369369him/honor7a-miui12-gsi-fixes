#!/usr/bin/env bash
# 荣耀 7A (AUM-AL00) V2：BakaSU rc3 + 3.18 手动 hook + SUSFS v2.4.0 P0 兼容层
#   P0 = sus_path / sus_kstat / spoof_uname / hide ksu&susfs symbols
# 在 WSL(Ubuntu 22.04) 中运行；前置：已完成 V1 构建（~/kernsrc、工具链、~/7a_stock_config 就绪）
set -uo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)   # .../kernel-build/7a
K=$(cd "$HERE/.." && pwd)             # .../kernel-build
C=$(cd "$K/.." && pwd)                # .../工作目录
LOG=$K/logs/stage2.log
mkdir -p "$K/logs" "$HERE/out"
exec > >(tee "$LOG") 2>&1

say() { echo; echo "===== [$(date +%F' '%T)] $* ====="; }
fail() { echo; echo "!!!! FAIL: $* !!!!"; echo "STAGE2_FAIL: $*" > "$K/logs/stage2.status"; exit 1; }
ok() { echo "  [OK] $*"; }

KSRC="$HOME/kernsrc"
KSU="$KSRC/KernelSU"
OUT="$HOME/kbuild-7a-v2"
TC="$HOME/aarch64-linux-android-4.9"
TCBIN="$TC/prebuilt/linux-x86_64/bin"
OBJDUMP="$TCBIN/aarch64-linux-android-objdump"
NM="$TCBIN/aarch64-linux-android-nm"
rm -f "$K/logs/stage2.status"

say "0. 环境自检"
[ -f "$KSRC/Makefile" ] || fail "~/kernsrc 不存在（先跑 V1 / run_v1.sh）"
[ -x "$TCBIN/aarch64-linux-android-gcc" ] || fail "工具链不存在: $TCBIN"
[ -f "$HOME/7a_stock_config" ] || fail "缺少 ~/7a_stock_config"
grep -q '^SUBLEVEL = 66$' "$KSRC/Makefile" || fail "源码不是 3.18.66"
[ -d "$KSU/kernel" ] || fail "KernelSU 源码不存在: $KSU"
"$TCBIN/aarch64-linux-android-gcc" --version | head -1
python3 --version
nproc

say "1. KernelSU 钉到 v4.2.0-rc3（KSU_VERSION 必须 = 35171）"
cd "$KSU" || fail "进不去 $KSU"
git checkout -q -f v4.2.0-rc3 || fail "git checkout v4.2.0-rc3 失败"
CNT=$(git rev-list --count HEAD)
VER=$((30000 + CNT + 700))
echo "KSU commits=$CNT  KSU_VERSION=$VER  describe=$(git describe --tags 2>/dev/null || true)"
[ "$CNT" = "4471" ] || fail "KSU commit 数 $CNT（期望 4471）"
[ "$VER" = "35171" ] || fail "KSU_VERSION $VER（期望 35171）"
ok "KSU v4.2.0-rc3 / 35171"

say "2. 接入 KernelSU + manual hook + SUSFS P0 兼容层"
python3 "$HERE/tools/fix_flask.py" "$KSU" || fail "fix_flask 失败"
python3 "$HERE/tools/wire_ksu_7a.py" "$KSRC" || fail "wire_ksu_7a 失败"
python3 "$HERE/tools/ksu_insert.py" "$KSRC" || fail "ksu_insert 失败"
python3 "$HERE/tools/ksu_exec_hook_fix.py" "$KSRC" || fail "ksu_exec_hook_fix 失败"
python3 "$HERE/tools/fix_cfi_plugin.py" "$KSRC" || fail "fix_cfi_plugin 失败"
python3 "$HERE/tools/fix_hz_300.py" "$KSRC" || fail "fix_hz_300 失败"
python3 "$HERE/tools/m3_susfs_p0.py" "$KSRC" || fail "m3_susfs_p0 失败（锚点见上方输出）"

say "3. 生成 V2 .config（全量干净编译目录 $OUT）"
rm -rf "$OUT"; mkdir -p "$OUT"
cp "$HOME/7a_stock_config" "$OUT/.config"
python3 "$HERE/tools/make_config_v2.py" "$OUT/.config" || fail "make_config_v2 失败"

export ARCH=arm64 SUBARCH=arm64
export CROSS_COMPILE="$TCBIN/aarch64-linux-android-"
export KBUILD_BUILD_USER=android
export KBUILD_BUILD_HOST=localhost
export KBUILD_BUILD_VERSION=1
export KBUILD_BUILD_TIMESTAMP="Wed Dec 5 21:36:33 CST 2018"

cd "$KSRC" || fail "进不去 $KSRC"
make O="$OUT" CC="$TCBIN/aarch64-linux-android-gcc" olddefconfig > "$K/logs/olddefconfig-v2.log" 2>&1 || fail "olddefconfig 失败（见 logs/olddefconfig-v2.log）"

say "4. 配置断言（olddefconfig 之后）"
BAD=0
assert_y() { grep -qE "^CONFIG_$1=y" "$OUT/.config" && echo "  [OK]   $1=y" || { echo "  [FAIL] $1 期望 =y"; BAD=1; }; }
assert_n() {
  if grep -qE "^CONFIG_$1=[ym]" "$OUT/.config"; then
    echo "  [FAIL] $1 仍在开启"; BAD=1
  else
    echo "  [OK]   $1 未开启"
  fi
}
assert_eq() { grep -q "^CONFIG_$1=$2\$" "$OUT/.config" && echo "  [OK]   $1=$2" || { echo "  [FAIL] $1 期望 =$2"; BAD=1; }; }
assert_y KSU
assert_y KSU_MANUAL_HOOK
assert_y KSU_MANUAL_HOOK_AUTO_SETUID_HOOK
assert_y KSU_MANUAL_HOOK_AUTO_INITRC_HOOK
assert_y KSU_MANUAL_HOOK_AUTO_INPUT_HOOK
assert_y KSU_MULTI_MANAGER_SUPPORT
assert_y KALLSYMS
assert_y KALLSYMS_ALL
assert_y PRONTO_WLAN
assert_y HUAWEI_WIFI_BUILTIN
assert_y KSU_SUSFS
assert_y KSU_SUSFS_SUS_PATH
assert_y KSU_SUSFS_SUS_KSTAT
assert_y KSU_SUSFS_SPOOF_UNAME
assert_y KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS
assert_eq HZ 300
assert_n KSU_TRACEPOINT_HOOK
assert_n KSU_SUSFS_SUS_MOUNT
assert_n KSU_SUSFS_ENABLE_LOG
assert_n KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG
assert_n KSU_SUSFS_OPEN_REDIRECT
assert_n KSU_SUSFS_SUS_MAP
assert_n HUAWEI_CFI
assert_n MODULE_SIG_FORCE
grep -E '^(CONFIG_LOCALVERSION=|CONFIG_KSU=|CONFIG_KSU_MANUAL_HOOK=|CONFIG_KSU_SUSFS=|CONFIG_KSU_SUSFS_SUS_PATH=|CONFIG_KSU_SUSFS_SUS_KSTAT=|CONFIG_KSU_SUSFS_SPOOF_UNAME=|CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS=|CONFIG_KSU_SUSFS_SUS_MOUNT=|CONFIG_KSU_SUSFS_ENABLE_LOG=)' "$OUT/.config"
grep -E 'is not set$' "$OUT/.config" | grep -E 'KSU_SUSFS_(SUS_MOUNT|ENABLE_LOG|SPOOF_CMDLINE_OR_BOOTCONFIG|OPEN_REDIRECT|SUS_MAP)' || true
[ "$BAD" = "0" ] || fail "配置断言失败"
ok "配置断言全部通过"

say "5. 编译 Image.gz（GCC 4.9，全量）"
BUILD_LOG="$K/logs/build-v2.log"
make O="$OUT" -j"$(nproc)" \
  CC="$TCBIN/aarch64-linux-android-gcc" \
  HOSTCFLAGS="-Wall -Wmissing-prototypes -Wstrict-prototypes -O2 -fomit-frame-pointer -fcommon" \
  CONFIG_QCOM_TDLS=y CONFIG_MDNS_OFFLOAD_SUPPORT=y \
  CONFIG_PRIMA_WLAN_LFR_MBB=y CONFIG_NO_ERROR_ON_MISMATCH=y \
  Image.gz 2>&1 | tee "$BUILD_LOG"
rc=${PIPESTATUS[0]}
[ "$rc" = "0" ] || fail "编译失败 rc=$rc（见 logs/build-v2.log，搜 error:）"
ok "编译完成"

say "6. 产物检查"
IMG="$OUT/arch/arm64/boot/Image.gz"
[ -f "$IMG" ] || fail "没有 $IMG"
ls -la "$IMG" "$OUT/arch/arm64/boot/Image" "$OUT/vmlinux" "$OUT/System.map" 2>/dev/null || true
python3 - "$IMG" <<'PY' || exit 1
import sys, zlib
d = open(sys.argv[1], "rb").read()
o = zlib.decompressobj(16 + zlib.MAX_WBITS)
raw = o.decompress(d)
assert o.eof and len(d) - len(o.unused_data) == len(d), "不是单个完整 gzip 流"
print("Image.gz=%d  decompressed=%d  (V1 30872576, 原厂 31299072, 相对 V1 %+d)" % (len(d), len(raw), len(raw) - 30872576))
if len(raw) > 0x82000000 - 0x80008000:
    print("FAIL: 解压后超过 0x80008000..0x82000000 间隙"); sys.exit(1)
if len(raw) > 31299072 + 1500000:
    print("WARN: 比原厂大超过 1.5MB，注意 ramdisk_addr 上限")
PY

check_rel() {  # file symbol expected_desc
  local f="$1" sym="$2" desc="$3"
  local rel
  rel=$("$OBJDUMP" -dr "$OUT/$f" 2>/dev/null | grep -E "R_AARCH64_(CALL26|JUMP26)[[:space:]]+${sym}$" || true)
  local n
  n=$(printf '%s\n' "$rel" | grep -c . || true)
  if [ "${n:-0}" -ge 1 ]; then echo "  [OK]   $desc: $f -> $sym ($n)"; else echo "  [FAIL] $desc: $f 没有调用 $sym"; BAD=1; fi
}
echo "--- KSU 钩子重定位 ---"
RELS=$("$OBJDUMP" -dr "$OUT/fs/exec.o" 2>/dev/null | grep -E "R_AARCH64_(CALL26|JUMP26)[[:space:]]+ksu_handle_(execve|execveat_ksud|post_execve)" || true)
echo "$RELS"
N=$(printf '%s\n' "$RELS" | grep -c . || true)
[ "${N:-0}" -ge 3 ] || fail "fs/exec.o 只有 ${N:-0} 个 KSU 钩子调用（期望 >=3）"
ok "fs/exec.o 有 $N 个 KSU 钩子调用"

echo "--- SUSFS 钩子重定位 ---"
BAD=0
[ -f "$OUT/fs/susfs.o" ] && echo "  [OK]   fs/susfs.o 已编译" || { echo "  [FAIL] 没有 fs/susfs.o"; BAD=1; }
check_rel fs/namei.o susfs_is_inode_sus_path "sus_path 路径隐藏"
check_rel fs/readdir.o susfs_is_inode_sus_path "sus_path getdents 隐藏(64)"
check_rel fs/compat.o susfs_is_inode_sus_path "sus_path getdents 隐藏(32)"
check_rel fs/stat.o susfs_sus_kstat_spoof_inode "sus_kstat 伪造"
check_rel kernel/sys.o susfs_spoof_uname "uname 伪造"
[ "$BAD" = "0" ] || fail "SUSFS 钩子重定位检查失败"
ok "SUSFS 钩子全部就位"

echo "--- utsrelease / version 字符串 ---"
cat "$OUT/include/generated/utsrelease.h" 2>/dev/null || true
grep -m1 "Linux version" "$OUT/include/generated/compile.h" 2>/dev/null || true
strings -n 8 "$OUT/vmlinux" 2>/dev/null | grep -m1 "^Linux version" || true
echo "--- KSU/SUSFS 符号 ---"
"$NM" "$OUT/vmlinux" 2>/dev/null | grep -E " (ksu_handle_execve|ksu_handle_post_execve|ksu_handle_faccessat|ksu_handle_sys_reboot|ksu_handle_susfs_cmd|susfs_init|susfs_add_sus_path|susfs_add_sus_kstat|susfs_update_sus_kstat|susfs_set_uname|susfs_sus_kstat_spoof_inode)$" | head -20 || true
"$NM" "$OUT/vmlinux" 2>/dev/null | grep -E " (susfs_init|ksu_handle_susfs_cmd)$" | grep -q . || fail "vmlinux 缺少 susfs_init/ksu_handle_susfs_cmd"
echo "--- SUSFS 版本字符串 ---"
strings -n 6 "$OUT/vmlinux" 2>/dev/null | grep -m2 -E "^susfs: initialized|^v2\.4\.0$" || true

say "7. 打包 7A p41 镜像"
STOCK="$C/Honor7A_Backup/02_kernel_images/kernel_p41_orig.img"
OUTIMG="$HERE/out/kernel_p41_7a_ksu_v2_susfs_p0.img"
[ -f "$STOCK" ] || fail "找不到原厂镜像 $STOCK"
python3 "$HERE/tools/pack_p41_7a.py" "$STOCK" "$IMG" "$OUTIMG" || fail "打包失败"

say "8. 导出存档（不覆盖 V1 产物）"
cp "$IMG" "$HERE/out/Image-v2.gz"
cp "$OUT/.config" "$HERE/out/config-v2.txt"
cp "$OUT/System.map" "$HERE/out/System.map-v2" 2>/dev/null || true
cp "$OUT/include/generated/utsrelease.h" "$HERE/out/utsrelease-v2.h" 2>/dev/null || true
( cd "$HERE/out" && sha256sum Image-v2.gz kernel_p41_7a_ksu_v2_susfs_p0.img config-v2.txt System.map-v2 2>/dev/null | tee SHA256SUMS-v2.txt )

echo
echo "===== STAGE2 DONE ====="
echo "镜像: $OUTIMG"
echo "产物目录: $HERE/out"
echo "STAGE2_OK" > "$K/logs/stage2.status"
