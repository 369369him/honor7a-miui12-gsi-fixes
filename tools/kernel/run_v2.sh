#!/usr/bin/env bash
# 荣耀 7A 内核 root V2（SUSFS P0）一键脚本（在 WSL Ubuntu 里以 root 运行）
#   wsl -d Ubuntu-22.04 -u root -- bash <WORK_ROOT>/kernel-build/run_v2.sh
set -uo pipefail

K=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$K/logs"
rm -f "$K/logs/stage2.status"

echo "==== run_v2 start $(date) ===="
bash "$K/7a/stage2_susfs_build.sh"
rc=$?
if [ ! -f "$K/logs/stage2.status" ]; then
  echo "[run_v2] STAGE2 失败 rc=$rc（看 logs/stage2.log / logs/build-v2.log）"
  exit 1
fi
cat "$K/logs/stage2.status"
echo "==== run_v2 end $(date) ===="
