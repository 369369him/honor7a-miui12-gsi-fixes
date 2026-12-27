#!/usr/bin/env bash
# 荣耀 7A 内核 root V1 一键脚本（在 WSL Ubuntu 里以 root 运行）
#   wsl -d Ubuntu-22.04 -u root -- bash <WORK_ROOT>/kernel-build/run_v1.sh
# 先跑 stage0（装依赖/解工具链与源码/克隆 KSU），成功后跑 stage1（接 KSU/编译/打包 p41）。
set -uo pipefail

K=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$K/logs"
rm -f "$K/logs/stage0.status" "$K/logs/stage1.status"

echo "==== run_v1 start $(date) ===="
bash "$K/wsl_stage0.sh"
if [ ! -f "$K/logs/stage0.status" ]; then
  echo "[run_v1] STAGE0 失败，终止（看 logs/stage0.log）"
  exit 1
fi
echo "[run_v1] STAGE0_OK"

bash "$K/7a/stage1_build.sh"
rc=$?
if [ ! -f "$K/logs/stage1.status" ]; then
  echo "[run_v1] STAGE1 失败 rc=$rc（看 logs/stage1.log / logs/build.log）"
  exit 1
fi
cat "$K/logs/stage1.status"
echo "==== run_v1 end $(date) ===="
