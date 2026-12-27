#!/usr/bin/env bash
# Build helper for Honor 7A p41 kernel variants.
# Usage: wsl.exe -e bash /mnt/c/.../wsl_build.sh baseline|patched <tag>
set -uo pipefail
MODE=${1:-baseline}
TAG=${2:-$MODE}
W=<HONOR7A_FIXES_ROOT>/work/p1a_kernel_20261226
OUT=/root/kbuild-7a-v1
KSRC=/root/kernsrc
TCBIN=/root/aarch64-linux-android-4.9/prebuilt/linux-x86_64/bin
LOG=$W/$MODE/build_$TAG.log
mkdir -p "$W/$MODE"
export PATH="$TCBIN:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export ARCH=arm64 SUBARCH=arm64
export CROSS_COMPILE="$TCBIN/aarch64-linux-android-"
export KBUILD_BUILD_USER=android
export KBUILD_BUILD_HOST=localhost
export KBUILD_BUILD_VERSION=1
export KBUILD_BUILD_TIMESTAMP="Wed Dec 5 21:36:33 CST 2018"
cd "$KSRC" || exit 90
{
  echo "=== build start $(date '+%F %T %z') mode=$MODE tag=$TAG ==="
  echo "out=$OUT tool=$($TCBIN/aarch64-linux-android-gcc --version | head -n 1)"
  echo "host_gcc=$(gcc --version | head -n 1)"
  echo "nproc=$(nproc)"
  echo "pre Image.gz: $(sha256sum $OUT/arch/arm64/boot/Image.gz 2>/dev/null)"
  echo "pre Image: $(sha256sum $OUT/arch/arm64/boot/Image 2>/dev/null)"
  echo "pre vmlinux: $(sha256sum $OUT/vmlinux 2>/dev/null)"
  make O="$OUT" -j"$(nproc)" \
    CC="$TCBIN/aarch64-linux-android-gcc" \
    HOSTCFLAGS="-Wall -Wmissing-prototypes -Wstrict-prototypes -O2 -fomit-frame-pointer -fcommon" \
    CONFIG_QCOM_TDLS=y CONFIG_MDNS_OFFLOAD_SUPPORT=y CONFIG_PRIMA_WLAN_LFR_MBB=y CONFIG_NO_ERROR_ON_MISMATCH=y \
    Image.gz dtbs
  rc=$?
  echo "MAKE_RC=$rc"
  echo "=== build end $(date '+%F %T %z') ==="
  echo "post Image.gz: $(sha256sum $OUT/arch/arm64/boot/Image.gz 2>/dev/null)"
  echo "post Image: $(sha256sum $OUT/arch/arm64/boot/Image 2>/dev/null)"
  echo "post vmlinux: $(sha256sum $OUT/vmlinux 2>/dev/null)"
  exit $rc
} > "$LOG" 2>&1
RC=$?
echo "LOG=$LOG RC=$RC"
tail -n 30 "$LOG"
exit $RC
