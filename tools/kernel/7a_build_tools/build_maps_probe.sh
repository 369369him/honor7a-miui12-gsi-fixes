#!/usr/bin/env bash
# 编译 maps_probe（7A 内核工具链 aarch64-linux-android-4.9 没有 sysroot/libc，
# 探针写成 freestanding 裸 syscall，用 -nostdlib -static 链接）。
# 用法（WSL root 或任意 Linux）： bash build_maps_probe.sh
# 产物：kernel-build/7a/out/maps_probe；日志：kernel-build/logs/maps_probe-build.log
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)        # .../kernel-build/7a/tools
K=$(cd "$HERE/../.." && pwd)               # .../kernel-build
GCC="${GCC:-$HOME/aarch64-linux-android-4.9/prebuilt/linux-x86_64/bin/aarch64-linux-android-gcc}"
SRC="$HERE/maps_probe.c"
OUT="$HERE/../out/maps_probe"
LOG="$K/logs/maps_probe-build.log"
mkdir -p "$HERE/../out" "$K/logs"
: > "$LOG"

if [ ! -x "$GCC" ]; then
  echo "[FAIL] 找不到交叉编译器: $GCC"
  exit 1
fi

# 第一组：freestanding + nostdlib 静态；第二组增加 -fno-pie/-no-pie 兜底
for flags in \
  "-O2 -ffreestanding -fno-builtin -fno-stack-protector -nostdlib -static -s" \
  "-O2 -ffreestanding -fno-builtin -fno-stack-protector -nostdlib -static -fno-pie -no-pie -s"; do
  echo "== try: $flags" >> "$LOG"
  # shellcheck disable=SC2086
  if "$GCC" $flags -o "$OUT" "$SRC" >> "$LOG" 2>&1; then
    echo "[OK] maps_probe 编译成功: $OUT ($(stat -c %s "$OUT") bytes)"
    exit 0
  fi
done
rm -f "$OUT"
echo "[FAIL] maps_probe 编译失败（见 $LOG）:"
tail -8 "$LOG"
exit 1
