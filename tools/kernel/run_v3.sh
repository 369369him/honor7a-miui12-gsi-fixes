#!/usr/bin/env bash
# 荣耀 7A 内核 root V3（P0 + 单个 M4 子项）一键脚本（在 WSL Ubuntu 里以 root 运行）
# 用法：
#   wsl -d Ubuntu-22.04 -u root -- bash /mnt/c/.../kernel-build/run_v3.sh enable_log
#   wsl -d Ubuntu-22.04 -u root -- bash /mnt/c/.../kernel-build/run_v3.sh enable_log spoof_cmdline sus_map
#   wsl -d Ubuntu-22.04 -u root -- bash /mnt/c/.../kernel-build/run_v3.sh open_redirect --reuse
# 支持一次传多个 feature，按顺序逐个构建（每个约 3 分钟），各自独立日志/状态/产物。
# --reuse：保留 ~/kbuild-7a-v3 做增量编译（只建议“重跑同一个 feature”时用；多个 feature 混用时仍按顺序重建）。
set -uo pipefail

K=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$K/logs"

REUSE=""
FEATURES=()
for a in "$@"; do
  case "$a" in
    --reuse) REUSE="--reuse" ;;
    enable_log|spoof_cmdline|sus_map|sus_mount|open_redirect|all) FEATURES+=("$a") ;;
    *) echo "[run_v3] 未知参数: $a"; echo "用法: run_v3.sh <enable_log|spoof_cmdline|sus_map|sus_mount|open_redirect|all> [更多 feature...] [--reuse]"; exit 2 ;;
  esac
done
if [ "${#FEATURES[@]}" -lt 1 ]; then
  echo "用法: run_v3.sh <enable_log|spoof_cmdline|sus_map|sus_mount|open_redirect|all> [更多 feature...] [--reuse]"
  exit 2
fi

RC=0
for FEATURE in "${FEATURES[@]}"; do
  echo "==== run_v3 [$FEATURE] start $(date) ${REUSE}===="
  rm -f "$K/logs/stage3-$FEATURE.status"
  bash "$K/7a/stage3_susfs_build.sh" "$FEATURE" $REUSE
  rc=$?
  if [ -f "$K/logs/stage3-$FEATURE.status" ]; then
    cat "$K/logs/stage3-$FEATURE.status"
  else
    echo "[run_v3] [$FEATURE] STAGE3 失败 rc=$rc（看 logs/stage3-$FEATURE.log / logs/build-v3-$FEATURE.log）"
    RC=1
  fi
  if ! grep -q "STAGE3_OK" "$K/logs/stage3-$FEATURE.status" 2>/dev/null; then
    RC=1
  fi
  echo "==== run_v3 [$FEATURE] end $(date) ===="
  echo
done
exit "$RC"
