#!/usr/bin/env bash
# 荣耀 7A (AUM-AL00) V3：BakaSU rc3 + 3.18 手动 hook + SUSFS v2.4.0 P0 + M4 子项
# 用法（WSL root）： bash stage3_susfs_build.sh <enable_log|spoof_cmdline|sus_map|sus_mount|open_redirect|all> [--reuse]
#   单个 feature：只打开该 M4 配置项，其余 4 项保持 n（单项验证用）
#   all：5 项 M4 全开（最终合并版，9 项全开：P0 4 + M4 5）
# 产物/日志按 feature 命名，不覆盖 V1/V2。
#   --reuse  保留 ~/kbuild-7a-v3 做增量编译（同一 feature 重跑时很快；换 feature 仍会按新 .config 重建受影响的文件）
set -uo pipefail

FEATURE="${1:-}"
REUSE="${2:-}"
HERE=$(cd "$(dirname "$0")" && pwd)   # .../kernel-build/7a
K=$(cd "$HERE/.." && pwd)             # .../kernel-build
C=$(cd "$K/.." && pwd)                # .../工作目录

case "$FEATURE" in
  enable_log|spoof_cmdline|sus_map|sus_mount|open_redirect|all) ;;
  *) echo "用法: stage3_susfs_build.sh <enable_log|spoof_cmdline|sus_map|sus_mount|open_redirect|all> [--reuse]"; exit 2 ;;
esac
case "$REUSE" in
  ""|--reuse) ;;
  *) echo "未知参数: $REUSE（只支持 --reuse）"; exit 2 ;;
esac

M4_ALL="CONFIG_KSU_SUSFS_SUS_MOUNT CONFIG_KSU_SUSFS_ENABLE_LOG CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG CONFIG_KSU_SUSFS_OPEN_REDIRECT CONFIG_KSU_SUSFS_SUS_MAP"
case "$FEATURE" in
  enable_log)     M4_OPT=CONFIG_KSU_SUSFS_ENABLE_LOG ;;
  spoof_cmdline)  M4_OPT=CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG ;;
  sus_map)        M4_OPT=CONFIG_KSU_SUSFS_SUS_MAP ;;
  sus_mount)      M4_OPT=CONFIG_KSU_SUSFS_SUS_MOUNT ;;
  open_redirect)  M4_OPT=CONFIG_KSU_SUSFS_OPEN_REDIRECT ;;
  all)            M4_OPT="ALL-5-M4" ;;
esac

LOG=$K/logs/stage3-$FEATURE.log
STATUS=$K/logs/stage3-$FEATURE.status
mkdir -p "$K/logs" "$HERE/out"
exec > >(tee "$LOG") 2>&1

say() { echo; echo "===== [$(date +%F' '%T)] [$FEATURE] $* ====="; }
fail() { echo; echo "!!!! FAIL [$FEATURE]: $* !!!!"; echo "STAGE3_FAIL: $FEATURE: $*" > "$STATUS"; exit 1; }
ok() { echo "  [OK] $*"; }

KSRC="$HOME/kernsrc"
KSU="$KSRC/KernelSU"
OUT="$HOME/kbuild-7a-v3"
TC="$HOME/aarch64-linux-android-4.9"
TCBIN="$TC/prebuilt/linux-x86_64/bin"
OBJDUMP="$TCBIN/aarch64-linux-android-objdump"
NM="$TCBIN/aarch64-linux-android-nm"
rm -f "$STATUS"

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

say "2. 接入 KernelSU + manual hook + SUSFS P0 + M4 兼容层（feature=$FEATURE）"
python3 "$HERE/tools/fix_flask.py" "$KSU" || fail "fix_flask 失败"
python3 "$HERE/tools/wire_ksu_7a.py" "$KSRC" || fail "wire_ksu_7a 失败"
python3 "$HERE/tools/ksu_insert.py" "$KSRC" || fail "ksu_insert 失败"
python3 "$HERE/tools/ksu_exec_hook_fix.py" "$KSRC" || fail "ksu_exec_hook_fix 失败"
python3 "$HERE/tools/fix_cfi_plugin.py" "$KSRC" || fail "fix_cfi_plugin 失败"
python3 "$HERE/tools/fix_hz_300.py" "$KSRC" || fail "fix_hz_300 失败"
python3 "$HERE/tools/m3_susfs_p0.py" "$KSRC" || fail "m3_susfs_p0 失败（锚点见上方输出）"
python3 "$HERE/tools/m4_susfs_v3.py" "$KSRC" || fail "m4_susfs_v3 失败（锚点见上方输出）"

say "3. 生成 V3 .config（feature=$FEATURE，M4=$M4_OPT；编译目录 $OUT）"
if [ "$REUSE" = "--reuse" ] && [ -d "$OUT" ]; then
  echo "  [INFO] --reuse：保留 $OUT 做增量编译"
  mkdir -p "$OUT"
else
  rm -rf "$OUT"; mkdir -p "$OUT"
fi
cp "$HOME/7a_stock_config" "$OUT/.config"
python3 "$HERE/tools/make_config_v3.py" "$OUT/.config" "$FEATURE" || fail "make_config_v3 失败"

export ARCH=arm64 SUBARCH=arm64
export CROSS_COMPILE="$TCBIN/aarch64-linux-android-"
export KBUILD_BUILD_USER=android
export KBUILD_BUILD_HOST=localhost
export KBUILD_BUILD_VERSION=1
export KBUILD_BUILD_TIMESTAMP="Wed Dec 5 21:36:33 CST 2018"

cd "$KSRC" || fail "进不去 $KSRC"
make O="$OUT" CC="$TCBIN/aarch64-linux-android-gcc" olddefconfig > "$K/logs/olddefconfig-v3-$FEATURE.log" 2>&1 || fail "olddefconfig 失败（见 logs/olddefconfig-v3-$FEATURE.log）"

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
assert_n HUAWEI_CFI
assert_n MODULE_SIG_FORCE
if [ "$FEATURE" = "all" ]; then
  for o in $M4_ALL; do assert_y "${o#CONFIG_}"; done
else
  assert_y "${M4_OPT#CONFIG_}"
  for o in $M4_ALL; do
    if [ "$o" != "$M4_OPT" ]; then assert_n "${o#CONFIG_}"; fi
  done
fi
grep -E '^(CONFIG_KSU_SUSFS|CONFIG_KSU_SUSFS_[A-Z_]+)=' "$OUT/.config" | sort
[ "$BAD" = "0" ] || fail "配置断言失败"
if [ "$FEATURE" = "all" ]; then
  ok "配置断言全部通过（5 项 M4 全开，共 9 项）"
else
  ok "配置断言全部通过（仅 $M4_OPT=y）"
fi

say "5. 编译 Image.gz（GCC 4.9，全量）"
BUILD_LOG="$K/logs/build-v3-$FEATURE.log"
make O="$OUT" -j"$(nproc)" \
  CC="$TCBIN/aarch64-linux-android-gcc" \
  HOSTCFLAGS="-Wall -Wmissing-prototypes -Wstrict-prototypes -O2 -fomit-frame-pointer -fcommon" \
  CONFIG_QCOM_TDLS=y CONFIG_MDNS_OFFLOAD_SUPPORT=y \
  CONFIG_PRIMA_WLAN_LFR_MBB=y CONFIG_NO_ERROR_ON_MISMATCH=y \
  Image.gz 2>&1 | tee "$BUILD_LOG"
rc=${PIPESTATUS[0]}
[ "$rc" = "0" ] || fail "编译失败 rc=$rc（见 logs/build-v3-$FEATURE.log，搜 error:）"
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
print("Image.gz=%d  decompressed=%d  (V2 30889472, 原厂 31299072, 相对 V2 %+d)" % (len(d), len(raw), len(raw) - 30889472))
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
check_nm() {  # symbol expected_desc
  local sym="$1" desc="$2" hit=""
  # 优先用 System.map：纯文本、每次构建必定生成；工具链 nm 可能不存在或对大 vmlinux 静默失败
  if hit=$(grep -E " [TtWw] ${sym}\$" "$OUT/System.map" 2>/dev/null | head -1) && [ -n "$hit" ]; then
    echo "  [OK]   $desc: System.map 有 $sym"; return 0
  fi
  if [ -x "$NM" ] && hit=$("$NM" "$OUT/vmlinux" 2>/dev/null | grep -E " [TtWw] ${sym}\$" | head -1) && [ -n "$hit" ]; then
    echo "  [OK]   $desc: vmlinux(nm) 有 $sym"; return 0
  fi
  if hit=$("$OBJDUMP" -t "$OUT/vmlinux" 2>/dev/null | grep -E "[[:space:]]${sym}\$" | head -1) && [ -n "$hit" ]; then
    echo "  [OK]   $desc: vmlinux(objdump -t) 有 $sym"; return 0
  fi
  echo "  [FAIL] $desc: System.map / vmlinux 都缺 $sym"; BAD=1
}
check_src() {  # file pattern desc —— 确认补丁真的打进内核源码树
  local f="$1" pat="$2" desc="$3"
  if grep -q -- "$pat" "$KSRC/$f" 2>/dev/null; then echo "  [OK]   $desc: $f 含 $pat"; else echo "  [FAIL] $desc: $f 里没有 $pat（补丁没打上？）"; BAD=1; fi
}
check_rel_any() {  # symbol desc —— 在 KSU 相关 .o 里找调用；只提示不判失败（对象路径可能随接线方式变化）
  local sym="$1" desc="$2" n=0 f c
  while IFS= read -r f; do
    [ -n "$f" ] || continue
    c=$("$OBJDUMP" -dr "$f" 2>/dev/null | grep -cE "R_AARCH64_(CALL26|JUMP26)[[:space:]]+${sym}\$" || true)
    n=$(( n + ${c:-0} ))
  done < <(find "$OUT" -name '*.o' 2>/dev/null | grep -iE 'kernelsu|supercall' | head -60)
  if [ "$n" -ge 1 ]; then echo "  [OK]   $desc: KSU 对象里有 $n 处调用 $sym"; else echo "  [WARN] $desc: 没在 KSU .o 里找到对 $sym 的调用（仅提示）"; fi
}
echo "--- 符号表来源自检 ---"
if [ -x "$NM" ]; then
  echo "  [INFO] nm: $NM"
else
  echo "  [WARN] 工具链里没有 $NM（$(basename "$NM")），符号检查改用 System.map / objdump -t"
fi
echo "  [INFO] System.map 行数: $(grep -c . "$OUT/System.map" 2>/dev/null || echo 0)"
echo "  [INFO] P0 基准符号（应能查到）:"
grep -E " [TtWw] susfs_(spoof_uname|is_inode_sus_path|sus_kstat_spoof_inode)\$" "$OUT/System.map" 2>/dev/null | head -5 || true
BAD=0
echo "--- KSU 钩子重定位 ---"
RELS=$("$OBJDUMP" -dr "$OUT/fs/exec.o" 2>/dev/null | grep -E "R_AARCH64_(CALL26|JUMP26)[[:space:]]+ksu_handle_(execve|execveat_ksud|post_execve)" || true)
echo "$RELS"
N=$(printf '%s\n' "$RELS" | grep -c . || true)
[ "${N:-0}" -ge 3 ] || fail "fs/exec.o 只有 ${N:-0} 个 KSU 钩子调用（期望 >=3）"
ok "fs/exec.o 有 $N 个 KSU 钩子调用"

echo "--- SUSFS P0 钩子重定位 ---"
[ -f "$OUT/fs/susfs.o" ] && echo "  [OK]   fs/susfs.o 已编译" || { echo "  [FAIL] 没有 fs/susfs.o"; BAD=1; }
check_rel fs/namei.o susfs_is_inode_sus_path "sus_path 路径隐藏"
check_rel fs/readdir.o susfs_is_inode_sus_path "sus_path getdents 隐藏(64)"
check_rel fs/compat.o susfs_is_inode_sus_path "sus_path getdents 隐藏(32)"
check_rel fs/stat.o susfs_sus_kstat_spoof_inode "sus_kstat 伪造"
check_rel kernel/sys.o susfs_spoof_uname "uname 伪造"

echo "--- M4 ($FEATURE / $M4_OPT) 钩子检查 ---"
case "$FEATURE" in
  enable_log)
    check_nm susfs_enable_log "ENABLE_LOG"
    check_rel_any susfs_enable_log "ENABLE_LOG 命令分发"
    ;;
  spoof_cmdline)
    check_rel fs/proc/cmdline.o susfs_spoof_cmdline_or_bootconfig "CMDLINE 读取钩子"
    check_src fs/proc/cmdline.c susfs_spoof_cmdline_or_bootconfig "CMDLINE 补丁"
    check_nm susfs_set_cmdline_or_bootconfig "CMDLINE 设置命令"
    check_nm susfs_spoof_cmdline_or_bootconfig "CMDLINE 伪造输出"
    check_rel_any susfs_set_cmdline_or_bootconfig "CMDLINE 命令分发"
    ;;
  sus_map)
    check_nm susfs_add_sus_map "SUS_MAP 标记命令"
    check_src fs/proc/task_mmu.c SUSFS_IS_INODE_SUS_MAP "SUS_MAP maps/smaps 钩子"
    check_rel_any susfs_add_sus_map "SUS_MAP 命令分发"
    ;;
  sus_mount)
    check_rel fs/namespace.o susfs_is_current_ksu_domain "SUS_MOUNT namespace 域判定"
    check_rel fs/proc_namespace.o susfs_is_current_ksu_domain "SUS_MOUNT proc_namespace 隐藏"
    check_rel fs/proc/fd.o susfs_get_non_sus_mnt_id_from_mnt "SUS_MOUNT fdinfo 伪造"
    check_src fs/namespace.c susfs_mnt_alloc_fake_id "SUS_MOUNT 假 mnt_id 补丁"
    check_src fs/proc_namespace.c susfs_show_mountinfo "SUS_MOUNT show 副本补丁"
    check_nm susfs_set_hide_sus_mnts_for_non_su_procs "SUS_MOUNT 开关命令"
    check_nm susfs_get_non_sus_mnt_id_from_mnt "SUS_MOUNT 非 sus mnt_id 查询"
    check_rel_any susfs_set_hide_sus_mnts_for_non_su_procs "SUS_MOUNT 命令分发"
    ;;
  open_redirect)
    check_rel fs/namei.o susfs_open_redirect_find "OPEN_REDIRECT do_filp_open 钩子"
    check_src fs/namei.c susfs_open_redirect_active "OPEN_REDIRECT 补丁"
    check_nm susfs_add_open_redirect "OPEN_REDIRECT 添加命令"
    check_nm susfs_open_redirect_find "OPEN_REDIRECT 查表"
    check_rel_any susfs_add_open_redirect "OPEN_REDIRECT 命令分发"
    ;;
  all)
    check_nm susfs_enable_log "ENABLE_LOG"
    check_rel_any susfs_enable_log "ENABLE_LOG 命令分发"
    check_rel fs/proc/cmdline.o susfs_spoof_cmdline_or_bootconfig "CMDLINE 读取钩子"
    check_src fs/proc/cmdline.c susfs_spoof_cmdline_or_bootconfig "CMDLINE 补丁"
    check_nm susfs_set_cmdline_or_bootconfig "CMDLINE 设置命令"
    check_nm susfs_spoof_cmdline_or_bootconfig "CMDLINE 伪造输出"
    check_rel_any susfs_set_cmdline_or_bootconfig "CMDLINE 命令分发"
    check_nm susfs_add_sus_map "SUS_MAP 标记命令"
    check_src fs/proc/task_mmu.c SUSFS_IS_INODE_SUS_MAP "SUS_MAP maps/smaps 钩子"
    check_rel_any susfs_add_sus_map "SUS_MAP 命令分发"
    check_rel fs/namespace.o susfs_is_current_ksu_domain "SUS_MOUNT namespace 域判定"
    check_rel fs/proc_namespace.o susfs_is_current_ksu_domain "SUS_MOUNT proc_namespace 隐藏"
    check_rel fs/proc/fd.o susfs_get_non_sus_mnt_id_from_mnt "SUS_MOUNT fdinfo 伪造"
    check_src fs/namespace.c susfs_mnt_alloc_fake_id "SUS_MOUNT 假 mnt_id 补丁"
    check_src fs/proc_namespace.c susfs_show_mountinfo "SUS_MOUNT show 副本补丁"
    check_nm susfs_set_hide_sus_mnts_for_non_su_procs "SUS_MOUNT 开关命令"
    check_nm susfs_get_non_sus_mnt_id_from_mnt "SUS_MOUNT 非 sus mnt_id 查询"
    check_rel_any susfs_set_hide_sus_mnts_for_non_su_procs "SUS_MOUNT 命令分发"
    check_rel fs/namei.o susfs_open_redirect_find "OPEN_REDIRECT do_filp_open 钩子"
    check_src fs/namei.c susfs_open_redirect_active "OPEN_REDIRECT 补丁"
    check_nm susfs_add_open_redirect "OPEN_REDIRECT 添加命令"
    check_nm susfs_open_redirect_find "OPEN_REDIRECT 查表"
    check_rel_any susfs_add_open_redirect "OPEN_REDIRECT 命令分发"
    ;;
esac
[ "$BAD" = "0" ] || fail "重定位/符号检查失败"
ok "SUSFS 钩子全部就位（含 $FEATURE）"

say "6.5 编译用户态探针 maps_probe（供 SUS_MAP 验证，失败不阻塞内核构建）"
HELPER_SRC="$HERE/tools/maps_probe.c"
HELPER_OUT="$HERE/out/maps_probe"
if [ -f "$HELPER_SRC" ]; then
  if bash "$HERE/tools/build_maps_probe.sh"; then
    ok "maps_probe 编译成功: $HELPER_OUT"
  else
    echo "  [WARN] maps_probe 编译失败（见 logs/maps_probe-build.log），可稍后单独处理"
  fi
fi

echo "--- utsrelease / version 字符串 ---"
cat "$OUT/include/generated/utsrelease.h" 2>/dev/null || true
grep -m1 "Linux version" "$OUT/include/generated/compile.h" 2>/dev/null || true
strings -n 8 "$OUT/vmlinux" 2>/dev/null | grep -m1 "^Linux version" || true
echo "--- KSU/SUSFS 符号 ---"
grep -E " [TtWw] (ksu_handle_susfs_cmd|susfs_init|susfs_enable_log|susfs_add_sus_map|susfs_set_hide_sus_mnts_for_non_su_procs|susfs_set_cmdline_or_bootconfig|susfs_add_open_redirect)\$" "$OUT/System.map" 2>/dev/null | head -20 || true
echo "--- SUSFS 版本字符串 ---"
strings -n 6 "$OUT/vmlinux" 2>/dev/null | grep -m2 -E "^susfs: initialized|^v2\.4\.0$" || true

say "7. 打包 7A p41 镜像（V3 $FEATURE）"
STOCK="$C/Honor7A_Backup/02_kernel_images/kernel_p41_orig.img"
OUTIMG="$HERE/out/kernel_p41_7a_ksu_v3_$FEATURE.img"
[ -f "$STOCK" ] || fail "找不到原厂镜像 $STOCK"
python3 "$HERE/tools/pack_p41_7a.py" "$STOCK" "$IMG" "$OUTIMG" || fail "打包失败"

say "8. 导出存档（不覆盖 V1/V2 产物）"
cp "$IMG" "$HERE/out/Image-v3-$FEATURE.gz"
cp "$OUT/.config" "$HERE/out/config-v3-$FEATURE.txt"
cp "$OUT/System.map" "$HERE/out/System.map-v3-$FEATURE" 2>/dev/null || true
cp "$OUT/include/generated/utsrelease.h" "$HERE/out/utsrelease-v3-$FEATURE.h" 2>/dev/null || true
( cd "$HERE/out" && sha256sum "Image-v3-$FEATURE.gz" "kernel_p41_7a_ksu_v3_$FEATURE.img" "config-v3-$FEATURE.txt" "System.map-v3-$FEATURE" 2>/dev/null | tee "SHA256SUMS-v3-$FEATURE.txt" )

echo
echo "===== STAGE3 DONE [$FEATURE] ====="
echo "镜像: $OUTIMG"
echo "产物目录: $HERE/out"
echo "STAGE3_OK: $FEATURE" > "$STATUS"
