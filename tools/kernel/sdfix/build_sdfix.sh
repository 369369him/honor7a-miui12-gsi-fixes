#!/bin/bash
export PATH=/root/aarch64-linux-android-4.9/prebuilt/linux-x86_64/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export ARCH=arm64 SUBARCH=arm64 CROSS_COMPILE=aarch64-linux-android-
TCBIN=/root/aarch64-linux-android-4.9/prebuilt/linux-x86_64/bin
OUT=/root/kbuild-7a-v1
cd /root/kernsrc || exit 1
echo "== config sanity"
grep -E "CONFIG_KSU=|CONFIG_KSU_SUSFS=|CONFIG_SECURITY_SELINUX=" $OUT/.config 2>/dev/null | head
echo "== build Image.gz + dtbs"
make O=$OUT -j"$(nproc)" \
  CC="$TCBIN/aarch64-linux-android-gcc" \
  HOSTCFLAGS="-Wall -Wmissing-prototypes -Wstrict-prototypes -O2 -fomit-frame-pointer -fcommon" \
  CONFIG_QCOM_TDLS=y CONFIG_MDNS_OFFLOAD_SUPPORT=y CONFIG_PRIMA_WLAN_LFR_MBB=y CONFIG_NO_ERROR_ON_MISMATCH=y \
  Image.gz dtbs
echo "MAKE_RC=$?"
ls -la $OUT/arch/arm64/boot/Image.gz $OUT/arch/arm64/boot/Image
echo "== dtb candidates"
find $OUT/arch/arm64/boot/dts -name "*.dtb" 2>/dev/null | grep -iE "aum|8937|a53" | head
echo "== verify selinux guard compiled in"
grep -c "sdfix" /root/kernsrc/security/selinux/hooks.c
