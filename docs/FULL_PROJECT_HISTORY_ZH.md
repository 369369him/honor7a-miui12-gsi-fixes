# 荣耀畅玩 7A（AUM-AL00）完整项目流程：从社区 Android 9 LineageOS 到 MIUI 12 Global GSI

> 本文件是全部交接文档、历史对话总结、Qoder 后续会话纪要、LOS17.1 完整对话总结、MIUI12 移植交接、M4 交接、P1 诊断、热点修复与最终审计的**脱敏综合整理版**。  
> 用户口述中的“LIN 系统 / LIN 内核”按上下文指 **LineageOS / LOS**。  
> 已排除：真实 IMEI、设备序列号、手机号、Wi‑Fi SSID/密码、ADB 公钥、小米账号、个人路径、账号 UID/token、原始未脱敏日志、用户照片与个人数据。  
> 本文件仅作技术复盘与复现参考，不构成刷机教程或担保。操作风险见 `docs/DISCLAIMER.md`。

---

## 0. 已复核的交接资料

本综合文档整理时交叉核对了以下资料：

1. `Honor7A_LOS17.1_完整对话总结.md`（Android 9 LOS16 → Android 10 LOS17.1 起点全过程）
2. `HANDOVER_7A.md`（内核 Root 起点与 V1 / phh 清理）
3. `交接文档_荣耀7A_内核Root.md`（V1、M0/M1、WSL 与工具包说明）
4. `交接文档_M4暂停_2026-12-18.md` 与（2）版（M0–M4 定义、M3 P0、M4 计划）
5. `M4暂停项目文档交接.qoder-chat.md`（Qoder 主会话）
6. `对话纪要_Qoder后续会话.md` 与 `对话全文_Qoder后续会话.md`（M4 收官、V3 all、LOS+MIUI 模块支线）
7. `Honor7A_交接文档_20261220.md`（GSI 候选下载、Gofile 镜像、8 包校验）
8. `README_移植方案_MIUI12-Global_扩容路线.md`（MIUI 12 Global 选包与扩容路线）
9. `交接_思考内容提炼.md`（Qoder 思考块中未写进正式答复的判断）
10. `交接_荣耀7A_MIUI12_GSI_完整进展总结_2026-12-23.md`（v40/123云盘/TWRP 救援、p41/p42/p43）
11. `历史对话与进度总交接.md`（12-16 至 12-26 的主线总交接，含亮度、WiFi、相机、电话、Xmsf、P1、热点）
12. 本仓库已有公开文档、脚本与最终校验结果
13. `交接文档_SukiSU_3.18内核.md`（SukiSU-Nova v3.0 在 3.18 上的前置评估与放弃原因）

### 资料可信度分级

```text
带时间戳的实际工具输出 > Qoder 最新交接与后续会话 > 正式主线总交接 > 早期/阶段总结 > 自动对话摘要
```

12-23 17:32 的 MIUI12 总结只写到约 17:45，落后于 sdfix5 与 Qoder 的 ADB 安装修复，不能当最终状态。设备 RTC 不准，日志时间应按 boot_id、uptime 与相对时间判断。

---

## 1. 起点：社区提供的 Android 9 LineageOS

### 1.1 初始设备状态

项目最早从一台已经能日常使用的 **社区 LineageOS 16 / Android 9** 开始：

```text
设备：HONOR AUM-AL00 / HWAUM-Q，荣耀畅玩 7A
SoC：Qualcomm MSM8937 / 骁龙 430，arm64-v8a
分区：A-only，非动态分区
底包：EMUI 8.0.0.204(C00)，Android 8 / API 26
vendor：EMUI8 vendor / VNDK 26
内核：3.18.66-g966d209，GCC 4.9
当前系统：LineageOS 16 / Android 9，功能基本完善
Root：LineageOS 自带 Root 管理器，授权模式为 ADB only
Recovery：无第三方 Recovery
电脑连接：初期无可用 USB 数据线，依赖无线 ADB
目标：升级到 Android 10 / LineageOS 17.1，以获得 Android 10 手势导航
```

早期用户确信手机有后置指纹，怀疑硬件可能是 `AUM-AL20`（3GB+32GB、后置双摄、后置指纹）被刷成 `AUM-AL00` 固件或 oeminfo 被改。后续 ADB 与 vendor 属性核对以 `AUM-AL00` 软件标识为准。注意 `AUM-AL00A / AUM-AL00B` 是固件包命名，不是额外硬件型号；AL00/AL20 共用同一 GSI，内置 overlay 条件为 `ro.hw.oemName=AUM*`。

代号陷阱：

```text
Atomu / Atomu-BD：AUM 荣耀畅玩 7A，MSM8937
ATU：Y6 2018 / 畅享8e，MSM8917，不要与 AUM 混用内核或 vendor
DUA / dura：MTK6739，完全无关
LND：畅享8，骁龙450，与 7A 同属 3.18 邻居但不可直接刷其产物
```

### 1.2 早期关键判断

1. AUM 没有真正意义上的“机型专用完整第三方 ROM”。XDA、4PDA、GitHub、荣耀俱乐部与国内论坛能找到的主要是：
   - 官方 EMUI 8 dload / 精简包；
   - 机型专用美化包（仍为 Android 8）；
   - 第三方 Recovery；
   - 通用 GSI。
2. Android 10 是最稳妥目标；Android 11 是 A-only GSI 理论上限；Android 12 起主要是 AB 镜像，不适合这台 A-only 设备。
   - Android 12 限制是 GSI 镜像供应上限，不是硬件物理上限：phh/TrebleDroid 与 AndyYan 停出 A-only，Google 也移除对不完全 Treble 化 8.0/8.1 设备的兼容处理。
3. GSI 命名要点：
   ```text
   arm64 + aonly
   avS = A-only + vanilla + Superuser
   不要 a64（32 位用户空间）
   不要 AB / bvS / b 类镜像
   ```
4. 选定首选 Android 10 GSI：
   ```text
   lineage-17.1-20210808-UNOFFICIAL-treble_arm64_avS.img.xz
   xz SHA-256: 636a5d7aed365d909abb00f02aff3fc4c547d98cd338e1781118756b08b550ac
   SourceForge:
   https://sourceforge.net/projects/andyyan-gsi/files/lineage-17.x/lineage-17.1-20210808-UNOFFICIAL-treble_arm64_avS.img.xz/download
   ```
5. 自制 LOS17.1 卡刷包：
   ```text
   lineage-17.1-..._CARD_FLASH.zip
   SHA-256: 596315f1e4c56ed94067cb96343745f05eb8e0c7ca9a60789795350934a9e963
   ```
6. 选定 TWRP：
   ```text
   TWRP-3.3.0-msm8937_64-20190413.img
   SHA-256: 51430002ae0860d9b3f5b9de964bfbec396c69526e2eec66ed3ddd41cc6fa6d2
   ```
7. 4PDA 补丁判断：
   - `treble-overlay-huawei-AUM.apk`：ROM 已内置新版，旧版不要装；
   - `Offline+Charger+fix.zip`：只写 `/system/etc/charger/720x1440/`，关机充电异常时再刷；
   - `hotspotgsifix.zip`：覆盖 `/vendor/etc/init/init.huawei.wcnss.rc`，Android 10 未验证，先实测热点再决定。

补丁细节：

```text
内置 AUM overlay：16,805 B，priority=132，API29
4PDA overlay：20,901 B，priority=1，API27
两者 14 项资源逐值相同，均无亮度键，不装 4PDA 旧版

Offline+Charger+fix.zip：仅写 228 张 PNG 到 /system/etc/charger/720x1440/
重刷 GSI system 会覆盖，需要重刷

hotspotgsifix.zip：覆盖 /vendor/etc/init/init.huawei.wcnss.rc（3,502 B）
含 hostapd.conf 权限与 stopped 清理，Android 10 未验证
```

### 1.3 无电脑/无 Recovery 的初始进入方案

初期没有 USB 数据线与 TWRP，因此采用 Termux 本机环回 ADB：

```sh
pkg install android-tools
adb connect 127.0.0.1:5555
adb root
adb shell id
```

遇到 Termux `android-tools` 链接 `libc++` 符号失败，改用重装 `libc++` 或 `termux-adb`。  
关键原理：LineageOS Root 管理器的 “ADB only” 按调用者身份判断，Termux 只是 ADB 客户端，通过 `adb connect 127.0.0.1:5555` 后命令仍走 adbd，属于 ADB 身份。

具体报错与处理：

```text
CANNOT LINK EXECUTABLE "adb": cannot locate symbol "__ZNSt6__ndk113__hash_memoryEPKvm"
Termux 仓库无 libc++abi 包
正解：pkg upgrade -y；pkg install -y --reinstall libc++；pkg install -y --reinstall android-tools
备用：termux-adb / termux-change-repo
```

自制卡刷包 `lineage-17.1-..._CARD_FLASH.zip` 大小 820,330,636 B，使用 shell `update-binary` 的 `unzip -p | dd` 写 `system`。需放 SD 卡，因为 Format Data 会清内部存储，且 TWRP 可能读不了加密 data。写 `recovery_ramdisk` 前要备份并按 `wc -c`=53,489,664 B 或 dd+sha256 回读确认。

之后备份并写入 `recovery_ramdisk`：

```sh
adb shell dd if=/dev/block/bootdevice/by-name/recovery_ramdisk of=/sdcard/Download/old_recovery_ramdisk.img
adb shell dd if=/sdcard/Download/TWRP-3.3.0-msm8937_64-20190413.img of=/dev/block/bootdevice/by-name/recovery_ramdisk
adb shell sync
adb reboot recovery
```

在 TWRP 中刷入 LOS17.1 卡刷包，Format Data，重启。

---

## 2. LOS17.1 首次可用与基础修补

### 2.1 首轮关键修复

1. VNDK 27 → 26：
   - `/system/etc/init/gsi/init.vndk-27.rc` 中的 `ro.vndk.version 27` 改为 26，匹配 EMUI8 VNDK 26 vendor，否则 system_server 起不来。
2. 去 FBE：
   - `/vendor/etc/fstab.qcom` `/data` 行移除 `,fileencryption=aes-256-xts:aes-256-cts`，否则 vold 装 FBE key 失败、system_server 循环崩。
3. 亮度首修（LOS 阶段）：
   - 根因：GSI LightsService 识别 `vendor.huawei.hardware.light@2.0` 后将 0–255 左移 4 位到 0–4080，经 `backlight_10000` 发给 max=255 的 Huawei 节点，导致 ≥16 全被钳到 255。
   - `/system/lib64/libandroid_servers.so` 偏移 `0x69c18`：
     ```text
     ubfiz w8,w21,#4,#8  →  uxtb w8,w21
     ```
   - 原 SHA `05dc4756…666a5275`，补丁后 `8fe5b0c4…4c79`。
   - 补丁后需 `chown/chmod/chcon u:object_r:system_lib_file:s0`，并清理 ART 缓存。
   - 另有 `screen_off_timeout=1800000` 与开机初期 HWC fence 超时导致 SystemUI 无响应，静止后消失。

### 2.2 显示与 overlay

- ROM 内置 `treble-overlay-huawei-AUM.apk`（16,805 B，priority=132，条件 `ro.hw.oemName=AUM*`，14 项资源，无亮度键）。
- 4PDA 旧版 20,901 B，资源逐值相同，不安装以避免冲突。
- 关机充电图片包 `Offline+Charger+fix.zip` 只写 `/system/etc/charger/720x1440/`，重刷 GSI 后需要重刷。

---

## 3. Android 9/10 阶段 Root 路线选择

### 3.1 被证伪或放弃的路线

1. **APatch / KernelPatch 0.14.0**
   - 精确表述：KernelPatch 0.14.0 + APatch 管理器 11307 在华为魔改 3.18 内核早期引导 panic / 静默 bootloop，无串口、无 pstore/ramoops/UART，原因未最终定论；
   - 对照实验证明“重打包未修补”与“尾部补零变大”都能开机，因此不是 repack 本身问题；
   - 完整回滚原厂 p41；
   - 结论：**不要再试 APatch / KernelPatch 任何版本**。
2. **SukiSU-Nova v3.0 半成品**
   - 用户提供的 `SukiSU_Nova_v3.0.0_35000-arm64-v8a-release.apk`（SHA-256 `1202adb835a64d8b3df703da7884a2966f8728c131cffb29fb5f48d31d81ac85`）评估为不合格，仅作参考；
   - 沙箱阶段 `drivers/kernelsu` 3.18 适配已编过，但整树最终 Image 未产出/未真机验证，syscall ABI 兼容是最大未知点；
   - 3.18 缺少 LSM hook list、现代 VFS/seq_file/proc_mounts、refcount_t/__poll_t/static_branch 等；mount_hide/file_wrapper/seccomp_cache/selinux_hide 曾桩化；
   - 最终采用 BakaSU/ReSukiSU v4.2.0-rc3 手动 hook 路线。
3. **Magisk 模块**
   - 在该机已知可能 bootloop；
   - 主线改为 KernelSU + 自写 3.18 SUSFS 兼容层。

Root 方案横向结论：

```text
KernelSU v1.0 起：弃非 GKI / 依赖未默认开启的 kprobe，主线未选
Magisk v31.x：补 p42 可行但非内核 root，未选
SukiSU-Nova：builtin-new / CONFIG_KSU_TAMPER_SYSCALL_TABLE=y，但未完成真机验证
BakaSU 3.4–6.18 手动 hook：最终采用
susfs4ksu：无 3.18 原生支持，故自写 v2.4.0 ABI 兼容层
```

### 3.2 实际采用的 Root 底座

```text
内核源码：https://github.com/algphello/kernel_huawei_msm8937
KernelSU/BakaSU：v4.2.0-rc3，KSU_VERSION=35171
管理器：ReSukiSU v4.2.0-rc3，包名 com.resukisu.resukisu
工具链：Android NDK r11c GCC 4.9.20150123
关键配置：
  KSU=y / KSU_MANUAL_HOOK=y
  KSU_MULTI_MANAGER_SUPPORT=y
  AUTO_SETUID / AUTO_INITRC / AUTO_INPUT hook
  HZ=300
  HUAWEI_CFI 关闭
  MODULE_SIG* 关闭
  LOCALVERSION_AUTO 关闭
  LOCALVERSION=-g966d209
  HOSTCFLAGS 加 -fcommon
  WLAN 特性：11W / VOWIFI_11R / ENABLE_LINUX_REG / OFFLOAD_PACKETS / LFR / OKC / 11AC_HIGH_TP / NL80211_TESTMODE
```

GCC 11 编出的 Image 约 33.9MB，会早期启动崩溃；GCC 4.9 约 30.9MB，可用。

镜像头事实：

```text
p41 原厂：58,720,256 B；ANDROID! page=2048
kernel_size=46,858,468；kernel_addr=0x80008000；ramdisk_size=0；ramdisk_addr=0x82000000
kernel 数据后紧跟 ",mds" 开头的华为 QCDT/DTB 区
p42 原厂：kernel_size=0，独立 ramdisk 分区
```

WSL 构建环境：Ubuntu-22.04 手动导入，必须原生 ext4（NTFS 有 13 处大小写冲突）；`/root/kernsrc`、`/root/kernsrc/KernelSU` 固定 v4.2.0-rc3（4471 commits）、`/root/aarch64-linux-android-4.9`、`~/kbuild-7a-v1/v2/v3`、`/root/7a_stock_config`、`/root/ref_tools`。`CONFIG_MODVERSIONS=y` 不得破坏已有符号 CRC。

### 3.3 V1 内核 Root

V1 产物：

```text
kernel_p41_7a_ksu_v1.img
SHA-256: a59b70a4472a0180aaf29bda40433249210d808f443797b87fb00da533502163
大小：58,720,256 B
```

验证：

```text
dmesg: KernelSU: Initialized ... 35171 ... Work mode: Built-in
su -c id → uid=0 ... context=u:r:ksu:s0
ReSukiSU 管理器识别 Built-in
```

### 3.4 phh-su 清理与关键机理

清理内容：

```text
卸载 me.phh.superuser
umount /system/xbin/su、/system/bin/su
删除 /system/xbin/su、/system/bin/su、/system/bin/phh-su
删除 /system/etc/init/su.rc、/system/bin/phh-securize.sh
删除 /dev/su、/data/su
保留 phh-remotectl.rc/sh、phh-on-boot.sh、phh-on-data.sh、phh-prop-handler.sh 与 me.phh.treble.* overlay
```

重要机理：

- KSU sucompat 不依赖 `/system/bin/su` 文件本体；
- `stat("/system/bin/su")` 显示 299,608 B 是 KSU stat 钩子重定向到 `/system/bin/sh` 的假象；
- `execve("/system/bin/su")` 被内核改为执行 `/data/adb/ksud`；
- phh-su daemon 曾把 tmpfs bind-mount 到 `/system/bin/su` 与 `/system/xbin/su`；
- 曾出现 tmpfs 覆盖 `/data/adb/ksud`，导致命中后运行 phh su；umount 后恢复。

补充：

```text
底层 GSI AOSP su：11,528 B，su_exec，已备份并删除
phh-remotectl.sh 以 phhsu_daemon 上下文运行，不是 phh-su，勿误判
真 ksud：5,679,064 B，u:object_r:ksu_file:s0
```

### 3.5 M0 / M1

- M0 基线：`/proc/kallsyms` 约 230 行 `ksu_*` / `kernelsu` 符号；dmesg 有 KSU hook 日志。
- M1 减暴露：备份并卸载 `zygisksu`、`zygisk-sui`；清理 phh-su。
- 结论：`grep -i ksu` 误判严重，因为会匹配 checksum；后续验证使用精确子串匹配。

基线采集注意：

```text
adb exec-out su -c "cat /proc/config.gz" 受 CRLF 破坏，须 base64 或 zcat 处理
config.gz 29,283 B / config.txt 4,821 行 / kallsyms.txt.gz 145,734 行
早期无 /proc/last_kmsg / /sys/fs/pstore / UART，只能靠 System.map/vmlinux 离线符号化
```

---

## 4. M2–M4：3.18 内核上的自定义 SUSFS 兼容层

### 4.1 M2 差距分析

- 上游 `susfs4ksu` 4.9 分支停在 v1.5.5；
- BakaSU rc3 需要 v2.4.0 接口；
- 3.18 内核缺少上游支持；
- 决定在 3.18 自写 v2.4.0 ABI 兼容层。

### 4.2 M3 / V2 P0

V2 实现四项：

```text
SUS_PATH
SUS_KSTAT
SPOOF_UNAME
HIDE_KSU_SUSFS_SYMBOLS
```

产物：

```text
kernel_p41_7a_ksu_v2_susfs_p0.img
SHA-256: 1810f63c1054fa9871a93cbbd0728347c91e67cfd6ea26962a7abb415f357de7
验证：23 PASS / 0 FAIL
```

相关脚本与本仓库路径：

```text
tools/kernel/v2_susfs_compat/
tools/kernel/7a_build_tools/m3_susfs_p0.py
tools/kernel/7a_build_tools/make_config_v2.py
tools/kernel/7a_build_tools/verify_v2.sh
tools/kernel/run_v2.sh
```

### 4.3 M4 / V3 all

M4 补齐五项：

```text
ENABLE_LOG
SPOOF_CMDLINE_OR_BOOTCONFIG
SUS_MAP
SUS_MOUNT
OPEN_REDIRECT
```

最终镜像：

```text
kernel_p41_7a_ksu_v3_all.img
SHA-256: f8213e587c9707a704cb55c97daa99f43cafee3b652fb2b94253ac68480b8e69
9 项全开
验证：51 PASS / 0 FAIL
```

单项验证结果：

| 功能 | 结果 | 关键观察 |
|---|---:|---|
| `ENABLE_LOG` | 32 PASS | 默认无 `susfs:[` 日志；开 1 后记录，关 0 后停止 |
| `SPOOF_CMDLINE` | 33 PASS | `/proc/cmdline` 被伪造，uname 不变，重启恢复 |
| `SUS_MAP` | 33 PASS | 普通 App 的 maps/smaps 命中 1→0，root 仍可见 |
| `SUS_MOUNT` | 41 PASS | su 域假 mnt_id 2000000000；shell 三表 0 行 |
| `OPEN_REDIRECT` | 36 PASS | scheme 2 下 `adb shell` 域读重定向内容、su 不命中；scheme 0 两者都重定向 |
| V3 all 合并 | 51 PASS / 0 FAIL | 九项全开，重启状态正常 |

构建插曲：

- 首轮 5 个内核其实编译成功，失败的是自写 `check_nm` 自检：工具链缺少 `aarch64-linux-android-nm`，错误被 `2>/dev/null` 吞掉；
- 修复：优先查 `System.map`，新增 check_src / check_rel_any / `--reuse` 增量编译；
- 另补编 AArch64 静态 `maps_probe`。

M4 构建与验证命令：

```bash
# PowerShell -> WSL
wsl -d Ubuntu-22.04 -u root -- bash /mnt/c/<WORK_ROOT>/kernel-build/run_v3.sh enable_log spoof_cmdline sus_map sus_mount open_redirect
wsl -d Ubuntu-22.04 -u root -- bash /mnt/c/<WORK_ROOT>/kernel-build/run_v3.sh all
wsl -d Ubuntu-22.04 -u root -- bash /mnt/c/<WORK_ROOT>/kernel-build/7a/tools/build_maps_probe.sh

# Git Bash
cd <WORK_ROOT>/kernel-build
bash 7a/verify_v3.sh all
bash 7a/verify_v3.sh all --noflash
```

V3 all 关键哈希：

```text
kernel_p41_7a_ksu_v3_all.img  58,720,256 B
  f8213e587c9707a704cb55c97daa99f43cafee3b652fb2b94253ac68480b8e69
Image-v3-all.gz               12,336,818 B
  52dba6ae8853b91e272b4a592ca29d70f056bb613c045003fc49badf4ac536cf
config-v3-all.txt
  99fbbc07afdd57d9994bf5b28a4fdfb4e340eada74abfcec9f94943dd617853d
System.map-v3-all
  db4fab84fb30ce07bb05d3fa4fd6954cb779861330e1a61f49686bd965971eb7
```

M4 设计决策：

```text
ENABLE_LOG：3.18 无 static_branch_likely，改运行期 bool，默认关
SPOOF_CMDLINE：3.18 只有 /proc/cmdline，无 bootconfig
SUS_MAP：方案 B，uid%100000>=10000，task_mmu.c 两处跳过；pagemap/map_files 不做
SUS_MOUNT：假 mnt_id 2000000000，不动 mnt_id_start，proc_namespace.c 复制 3 个 show 函数 + fd.c 补 fdinfo
OPEN_REDIRECT：do_filp_open 入口，scheme 2，仅 open/openat/execve
跳过：sus_path uid filter、PRIORITY_UID_FILTER、sus_kstat statfs/mnt_id、avc log spoofing
maps_probe：2208 B AArch64 ET_EXEC 静态裸 syscall，无 PT_INTERP/libc，256KB BSS 缓冲
ReSukiSU rc3/35171/ksud uapi 4：9 项中 8 项 UI 可配，符号隐藏编译期常开；avc_log_spoofing 开关存在但未编译有效
```

verify_v3.sh 曾修 7 个脚本坑：kallsyms 行引号、cmdline 整串比较受 `*boottime=` 影响、adb 5037/60254 漂移、Git Bash 路径转换需 `MSYS_NO_PATHCONV=1`、探针阈值过严、tmpfs SELinux 拒读、dmesg 误报原厂 vendor WARN。

### 4.4 M5 情况

- LOS 阶段 M5 真实检测 App 对比未做；
- 后来 MIUI 阶段完成了 SecurityRiskAndroid 实测，见第 17 节。

---

## 5. Qoder LOS + MIUI 模块支线（已放弃，但留下重要教训）

这条支线不是当前 MIUI 12 Global GSI 系统，而是在 LOS17.1 上尝试获得 MIUI 桌面/相册/小窗体验，后来放弃。

### 5.1 overlayfs / magic_mount

- `meta-overlayfs` 1.3.1 使用 3.18 不支持的只读 overlayfs lowerdir 行为：
  ```text
  fsopen mount failed: Function not implemented
  ```
- “最初能开机”实为 meta 模块未挂载生效；
- 改用 `magic_mount_rs`（4.0.2-747，module id `magic_mount_rs`，metamodule=1，tmpfs+bind）后 MiuiCore 才真正生效，也暴露后续兼容问题；
- 需关闭“默认卸载模块”并放行 `package.txt` 包名；禁用≠卸载，残留 `/data/system/theme*`、`/data/system/theme_magic`、appops 与手动 APK，换装前可清残留。

### 5.2 MiuiCore 版本问题

- MiuiCore v7.0 / v4.13+：
  - `/system/etc/public.libraries.txt` 追加 `libmiui_runtime.so nopreload`；
   - Android 10 linker 报 Malformed line，32 位 zygote bootloop；
   - 去掉 nopreload 后，`libmiui_runtime.so` 依赖 Android 10 缺失的 `android::base::ShouldLog(...)`、5 参 LogMessage、`ForEachVmaFromMaps`、`pidfd_open`、`process_madvise`，`zygote64` 与 `zygote` 均 abort。
- MiuiCore v4.11：
   - 来源 commit `7c3144a0`（2023-04-13，version=v4.11/versionCode=41）；v4.13 `609f3219` 引入 nopreload；
  - vendor 分支覆盖 `/vendor/etc/audio_policy_configuration.xml` 为 0 字节；
  - audioserver 崩溃循环。
- v4.11-fix：
   - `MiuiCore-v4.11-fix.zip`（21,273,728 B / 94 文件）：`customize.sh` 禁用 vendor 分支（`if false`），删 `system/vendor/` 与 `system_10/vendor/`；
   - `post-fs-data.sh` 改向 system 列表追加 8 个经 ELF64/ELF32 闭包验证 `unresolved_strong=0` 的库；
   - 排除 `libmiui_runtime.so` 与缺 `libarcsoft_beautyshot.so` 的 `libimage_arcsoft_4plus.so`；
   - 代价：ArcSoft 美颜与 vendor 假库不覆盖；重装模块会覆盖修改。

### 5.3 IMS / RescueParty

- `org.codeaurora.ims` 自带 `libgui.so` / `libui.so`，与系统库冲突：
  ```text
  GraphicBuffer::lockAsync
  ```
- `com.android.phone` 约每 2 秒崩一次；
- 触发 Android RescueParty 自动关机/恢复流程。
- 修复：
   - 不改 APK 签名；
   - 实际修改的是 `/data/app/.../lib/arm64/` 已解压的 38 个 `.so` 中 23 个重名库，等长改名（如 `libui.so` → `lixui.so`、`libgui.so` → `lixgui.so`）并同步内部引用，其余只改内部引用；
   - 避免 ELF 大小偏移变化；离线闭包 0 缺符号；
   - APK 更新需重打；当时无 SIM 卡，VoLTE 未实测。

### 5.4 vold LEGACY_STORAGE 死循环

- 包级 `appops set <pkg> LEGACY_STORAGE allow` 与 Android 10 uid 级 PermissionPolicyService 默认冲突；
- `StorageManagerService` 反复 remount，`vold` CPU 约 86%；
- 修复：
   - 12-19 第一次临时止血：包级 allow 恢复 default；
   - 最终持久修法：保留 LEGACY_STORAGE allow，改 `/data/system/users/0/runtime-permissions.xml` 三处 flags `4100→1100`（清 APPLY_RESTRICTION，加 RESTRICTION_SYSTEM_EXEMPT），恢复正常 `pm grant`，重启后 vold 0 ticks/3s。

### 5.5 小窗支线

- MiuiHome 最近任务界面已出现；
- 入口需 RRO `MiuiHomeRecentsOverlay.apk` + `/sdcard/optionals.prop` 写 `miui.recents=1`；
- 崩溃根因：v4.11 的 `MiuiFreeFormManager.getMiuiFreeformVersion()` 返回 2，MiuiHome 30 v2.5 进入 MIUI13 分支调 `registerFreeformCallback`，而 LOS 无 MIUI system_server 小窗服务；
- 补丁方案：`isMiuiFreeFormManagerClassExit()` 改 `const/4 v0, 0; return v0`，强制走 MIUI12 分支，platform 密钥 v1 重签；
- 会话因配额中断，最终该支线放弃，主线转向完整 MIUI 12 Global GSI。

---

## 6. GSI 候选下载与 MIUI 12 Global 选包

### 6.1 下载 9 个文件 / 8 个分享项

阶段边界（12-20）：T2–T4 完成，T5 未开始（未解压、未比结构），T6 未开始；不要把这一步误写成“已经开始移植”。下载清单源表为 #1–#9（无 #8），其中 #1–#7 入 Gofile 合集，#9 单独上传：

```text
合集：https://gofile.io/d/zvfsSHAK
大小：7,402,076,160 B
SHA-256: 7317092a78d856ce55ebaed3242166a43849ce91068d0236f1ea1d2b7990de24
Gofile 返回 MD5: 443b37db49d367a0c91d9d50e1b00b24

单独红米3S land 包：https://gofile.io/d/ot1EeqPV
大小：1,954,771,318 B
MD5: cfc02d4c85f622a2974529b42dff60ba
AFH：https://androidfilehost.com/?fid=4349826312261812391
AFH 直链为临时签名，过期后需 POST mirrors.otf.php 重新获取
```

| 文件 | 来源 | SHA-256 |
|---|---|---|
| `lineage-17.1-20261011-UNOFFICIAL-atu_l21.img.xz` | ATU-L21 LOS17.1 | `06e0972334b38c8beba516b09ff8286ed1f69b9ad4792ae3a917918bd7f97cd6` |
| `atu_l21-kernel-3.18.140-atu.img` | ATU-L21 内核 | `2fdbb55a55951aff7235c4acd153b42457cd8bf2c240706ed786217a285090af` |
| `MIUI-12-Global_V12_0_1_0-GSI-Aonly.7z` | berkay-gsi / SourceForge | `6f257387288a3094288a4e3e90a677119a70747326685604d096c983a5783364` |
| `MIUI-Aonly-10-20200427-ErfanGSI.img.7z` | oemgsis/MIUI12 | `3ee7e2d8c0adcc4dc091d93bb91e29fcd0b45206adcb4843dc96cb32b819b8d0` |
| `MiuiEU_MiMax3_12.5.1-Aonly-10-20210708-nippongsi.img.gz` | nippongsi | `6528e1a98324704b3141feac37538219e43d758c050893c4648fe4c337792ca7` |
| `lineage-18.1-20240121-UNOFFICIAL-arm64_avS.img.xz` | andyyan-gsi | `f793f611a9a8a4eca05f744582b58121eb7b392edb1b03330d7b625da7109fca` |
| `PixelExperience_ARM64A-10.0-20200118-2023-GSI.img.xz` | expressluke-gsis | `e01b5943f3c840e02ba93c1b135c5d48b3cb56930a67907e89391ae9c3d52473` |
| `crdroid-6.5-arm64a-200423-vanilla-v215.img.7z` | treblerom | `afa58d047a492d459cae8a93a3874093d38f0ed5b22c64e20cdb52c224810e72` |
| `Miui12_Xiaomi.eu_20.5.14_land_Port_Rostislav89_AROMA.zip` | 红米3S land 参考 | `05ac9b142d0d5d40a48233c0ce2bbe157e7002bf02a9b95f21b6d66f0d8d55d5` |

### 6.2 最终选包

```text
MIUI-12-Global_V12_0_1_0-GSI-Aonly.7z（扩展名 .7z，实际为 zip）
内层镜像：ErfanGSIs/output/MIUI-12-Global_V12_0_1_0-Aonly-10-20201222-ErfanGSI-YuMiGSIs.img
版本：MIUI 12 Global V12.0.1.0.QCNMIXM，Android 10 / SDK 29
底包来源：Redmi 8 / olive，仅作 GSI 来源，实际驱动仍来自 Honor7A EMUI8 vendor
raw 大小：2,887,778,304 B（705,024 块 × 4 KiB，ext4，system-as-root + phh）
raw 镜像 SHA-256: 54f43b6e5572a8259df1eb524c116794354414f7dfe09a4c1d8a79aa13e57c95
```

阶段 2/3 PC 侧移植版曾按“只补不删”从 LOS17.1 avS 参照补入 1423 个文件（+392.5 MiB）：VNDK 26/27/28 与 vndk-sp、Huawei light HAL、vendor.huawei.*/vendor.qti.* framework jar、19 个 treble-overlay-huawei*.apk、新版 phh 脚本与 keylayout；扩到 850,000 块约 3.24 GiB，SHA `a3312905…4c57b`。用户明确否决“删应用缩镜像”。

### 6.3 分区扩容

原 system 约 2.47 GiB，小于 MIUI GSI raw 2.69 GiB，因此按 4PDA 路线将 system 扩到 4 GiB、userdata 重建为 f2fs：

```text
p54 system: 扇区 3,670,016–12,058,624，约 4 GiB
p55 userdata: 扇区 12,058,625–61,071,326，约 23.37 GiB，f2fs
代价：system 与 userdata 被清空，必须提前备份用户数据
```

注意：4PDA 原文末扇区 21,491,679 是 16GB 版示例，不是本机 32GB AUM-AL00 实测值。实机 GPT 主备表/CRC 用 Python 重算；TWRP 无 `mkfs.f2fs`，抽 MIUI 的 `make_f2fs` 重建；刷 sparse 用 platform-tools r29.0.6。

---

## 7. MIUI 12 Global GSI 早期启动修复（v1–v17，后续 v20/v21/v24/v27 单列）

### 7.1 主要启动因果链

1. 平台 SELinux CIL：
   - v1/v2 失败主因是旧 `secilc` 因 genfscon 冲突 exit255，不是“没清 data”；
   - v3 将 `/system/bin/secilc` 换 LOS 版，容忍 genfscon 冲突，使文本 CIL 可加载。
2. property / hwservice contexts 冲突：
   - 删除冲突条目，越过 init 二阶段与 hwservicemanager SEGV。
   - `plat_hwservice_contexts` LOS 8,331 B vs MIUI 8,216 B，存在差异；`plat_sepolicy.cil` LOS 1,490,117 B vs MIUI 1,464,663 B；`plat_property_contexts` LOS 147 条 vs MIUI 548 条，v11 唯一改动是新增 `ro.build.characteristics u:object_r:exported_default_prop:s0 exact string`（38,897→38,971 B）。
3. `ro.build.characteristics` 空导致 NPE：
   - 根因：EMUI8 init 只认 `/etc/prop.default`；
   - 将 MIUI build.prop 相关条目合入 `prop.default`；
   - `plat_property_contexts` 增加 `ro.build.characteristics` 精确上下文。
4. BatteryService `No IHealth service instance`：
   - AOSP10 `libhidlbase/ServiceManagement.cpp::getRawServiceInternal()` 先调 `sm->getTransport()`，由 `hwservicemanager/Vintf.cpp` 查 framework + device manifest；`ENFORCE_VINTF_MANIFEST` 下返回 EMPTY 时根本不执行 `sm->get()`；
   - LOS 有 `/etc/vintf/manifest/manifest_healthd.xml`（305 B，type=framework，hwbinder，`android.hardware.health@2.0::IHealth/backup`）；MIUI 无，EMUI8 vendor 只声明 health@1.0；
   - 补 305 B LOS VINTF manifest 后越过。
   - `lshal` 中 health 行 `N/A / cannot be fetched` 是 shell 域缺 `find hal_health_hwservice` 权限的假象；healthd 实际一直在跑并注册成功。
5. WifiService property permission：
   - 修 `wifi_log_prop` 权限；
6. keymaster vendor property：
   - MIUI 预期某些 vendor 属性，EMUI8 缺省；
   - 用属性兼容层补齐。
7. `/product` symlink 与 fstab，避免旧 product 分区和 GSI `/system/product` 冲突。
8. `wifi-service.jar` `DataIntegrityChecker.update()` 空实现，避免 framework 侧卡死。

版本递进（截至 12-23 17:45 的交接，不是最终状态）：

```text
v3：换 LOS secilc，策略可加载
v4/v5：删 plat_property_contexts 冲突项与两条 tetheroffload hwservice 项
v6：显示 MIUI 开机动画
v7：userdebug + ro.debuggable=1；logd.rc dgram+passcred→dgram
v8/v13/v15：lcdump / hvsh / hvprobe 诊断探针
v10：仅改 build.prop 无效
v11：合并属性进 prop.default 并加精确 context，越过 isTablet NPE
v13：证伪“healthd 没跑”
v16：越过 BatteryService；卡 WifiService 属性权限
v17：17:08 429 时仍无产物

后续阶段：
v20：keymaster vendor 库等长改属性名（已改 vendor 文件）
v21：product symlink
v17：runtime-permissions.xml 指纹 workaround（脆弱；后期另有 v24 CIL/策略 allow 相关记录，引用时须按当前章节原始出处区分）
v27：wifi-service.jar DataIntegrityChecker.update() NOP
```

系统性对比与扫描：

```text
LOS 89 rc/70 服务 vs MIUI 71 rc/78
LOS 独有 16（healthd、llkd、update_verifier、vr_hwc 等）
MIUI 独有 24（mqsasd、miuibooster、wfdservice、statsd 等）
MIUI 缺二进制 3 个（su_daemon、mdb_svc、otad）
/bin LOS 441 vs MIUI 421；/lib64 LOS 486 vs MIUI 625
SystemServer.startCoreServices：Battery→Usage→WebViewUpdate→CachedDeviceState→BinderCallsStats→LooperStats→RollbackManager→BugreportManager→GpuService
services.jar 77 处 HIDL getService 调用点，除 BatteryService 外均带 try/catch
FingerprintService 含 MIUI 专属 ro.build.product==olive → ctl.stop vendor.fps_hal
```

### 7.2 早期探针

为排查无 ADB 的早期启动，设计了：

```text
lcdump：shell 域，记录 logcat 与一般状态
hvsh：mksh 拷贝，chcon dumpstate_exec，init 执行后转入 dumpstate 域
hvprobe.sh：dumpstate 域，可读 kmsg 与 /proc，输出写 /data/local/tmp/hvprobe
```

SELinux 权限依据：

```text
dumpstate：syslog_read、kmsg_device read/open、shell_data_file read/write/create、domain read /proc/<pid>
init 执行 dumpstate_exec 时按 type_transition 进入 dumpstate
```

后来这些脚本加入 `diag_logctl` 闸门，默认 OFF，避免长期 CPU/IO 开销。

v16 探针细节：

```text
/system/bin/hvsh：/system/bin/sh 拷贝，chcon u:object_r:dumpstate_exec:s0
/system/etc/init/hvprobe.rc：service hvprobe /system/bin/hvsh /system/bin/hvprobe.sh
/system/bin/hvprobe.sh（标 dumpstate_exec）：每 2 秒落盘 dmesg、getprop、ps、/proc、healthd 的 SELinux 域/wchan/stack/fd、lshal、tombstones
dumpstate 对普通 system_file 仅 execute_no_trans/dir search，不能读 /system 下普通文件；脚本自身标 dumpstate_exec 后才能被读取执行。
```

---

## 8. sdcardfs / SELinux panic 与 sdfix 系列

### 8.1 sdfix2

根因：

```text
PC = selinux_set_mnt_opts+0x4c
LDR X2,[X2,#0x60]
sbsec->sb == NULL
```

sdcardfs `kern_mount` 到达时 superblock SELinux blob 是 kzalloc 后未初始化，直接解引用 `sbsec->sb->s_root` 触发空指针 panic。

修法：在 `security/selinux/hooks.c` 中按 `superblock_alloc_security()` 方式重挂 blob，再走正常打标流程；同时给 `selinux_get_mnt_opts()` 加保护。

脚本：`tools/kernel/sdfix/apply_sdfix2.py`。

### 8.2 sdfix3

根因：

```text
MIUI Android 10 sdcard daemon 传入 default_normal 与 unshared_obb
3.18 sdcardfs 的 sdcardfs_tokens 不认识这两个选项
parse_options() 返回 -EINVAL → invalid options
daemon 重试挂载 → superblock SELinux blob 进入坏状态 → panic
```

修法：`fs/sdcardfs/main.c` 的 enum、token 表、switch 接受并忽略这两个选项，让第一次挂载成功，不再重试。

产物：

```text
kernel_p41_sdfix3.img
SHA-256: db8bae94d698e23926967fff2fdbc579adb02a6ee72f98b5b2d69411fb46e621
意义：首次真正稳定进入 MIUI12
```

脚本：`tools/kernel/sdfix/apply_sdfix3.py`。

### 8.3 sdfix4 / sdfix5

- sdfix4：启用 `CONFIG_SECURITY_SELINUX_DEVELOP` 与 `CONFIG_SECURITY_SELINUX_BOOTPARAM`；
  - `kernel_p41_sdfix4_final.img`（58,720,256 B，`c369a150…c9560`，dtb_sha 与 sdfix3 一致）虽在 dmesg 显示 `SELinux: Starting in permissive mode`，仍被用户态切回 Enforcing（KernelSU `initialize_fake_status ... enforcing=1`）；
  - 仍有 147 次 `failed to set system property`、仅 7 个 HAL。
- sdfix5：在 `security/selinux/selinuxfs.c::sel_write_enforce()` 中强制 `new_value = 0`，使运行时 SELinux 真正保持 Permissive。
  - 结果：Permissive、HAL 125/126、属性失败 0、`sys.boot_completed=1`、系统 ADB 上线、蓝牙/权限管理器不再崩。

最终 sdfix5：

```text
kernel_p41_sdfix5_final.img
SHA-256: ea47304b33945453ea104a9d0129578f2cd978950cd2c4c6412036abe7d2d9ba
```

---

## 9. ADB 安装拦截与 GuardProvider

MIUI GSI 上普通 `adb install -r` 失败：

```text
INSTALL_FAILED_USER_RESTRICTED: Install canceled by user
AdbInstallActivity 崩溃：Unknown authority guard
```

原因：

1. SecurityCenter 默认禁止 ADB 安装；
2. Erfan MIUI GSI 缺 `com.miui.guardprovider`。

反编译链：

```text
PackageManagerServiceInjector.isAllowedInstall()
  → PmInjector.installVerify() 对 uid2000 拉起
    com.miui.securitycenter/com.miui.permcenter.install.AdbInstallActivity
  → 回执：-1 成功 / 2 "Install canceled by user" / 3 "Invalid apk"
preCheckUidPermission() 读 persist.security.adbinput 控制“USB调试（安全设置）”
仅改 XML + zz_adbunlock.rc 仍失败，因为 AdbInstallActivity 崩于
  IllegalArgumentException: Unknown authority guard
GSI 缺 com.miui.guardprovider（authority=guard，Guard_Provider 0x12）
```

修复：

1. 修改 SecurityCenter preferences，开启 `security_adb_install_enable`，关闭 `permcenter_install_intercept_enabled`；
2. 添加 `/system/etc/init/zz_adbunlock.rc`：
   ```text
   persist.security.adbinput=1
   persist.security.adbinstall=1
   persist.fastboot.enable=1
   ```
3. 从红米 3S land MIUI12 参考包提取 `GuardProvider.apk` v1.0.8，安装到 `/system/app/GuardProvider/`；
4. 重启后 `adb root` 与 `pm install` 安装 ReSukiSU 管理器成功，普通 uid2000 `adb install -r` 也返回 Success。
5. 刚开机用户未解锁时安装可能报 `aInfo is null for resolve intent`，等数秒重试即可。

详见 `docs/ADB_INSTALL_AND_GUARDPROVIDER.md` 与 `docs/EXTERNAL_BINARY_PROVENANCE.md`。

---

## 10. 亮度、WiFi、相机、电话、GMS、手电筒

### 10.0 12-23 中间态（避免与最终修复混淆）

```text
WiFi 早期“扫描能连不上”根因：
  com.android.phone 循环崩 UnsupportedOperationException: Cannot update that URL: content://telephony/siminfo/-1
  → 每约 2s 调 WifiManager.setCountryCode("")
  → qcacld SME while setting country code
  → wpa_supplicant CTRL-EVENT-SCAN-FAILED ret=-16 (EBUSY)
  临时禁用 com.android.phone / com.android.providers.telephony 可让国家码风暴归零，
  但 phone 仍崩 Unknown URI siminfo；最终靠 §10.4 彻底修复后必须 pm enable 两包恢复。

亮度早期测试条件：
  max_brightness=255，screen_brightness_mode=1；
  写 >255 会回绕，测试前须关自动亮度并保持屏幕常亮，否则读数无效。
```

### 10.1 亮度最终修复

根因：

- `MiuiLightsService.brightnessToColor()` 读取 `BACKLIGHT_BIT=11`；
- `BACKLIGHT_BIT=11` 来自 `/system/framework/framework-ext-res/framework-ext-res.apk` 资源 `0x110a0011`；
- 把原始 11 位亮度 `0..2047` 当颜色整数传给 Huawei 旧 HAL；
- Huawei `lights.msm8937.so` 按 `(77R+150G+29B)>>8` 计算亮度，产生锯齿与回绕。

第一版：

```text
brightness >> 3
0..2047 → 0..255 线性
services.jar SHA-256: 84f1f1fc696fb513d5671805d06e81d8bc8788c32d8f3c96e022732bba9f79d0
勿部署：自动亮度最低时物理黑屏
```

第二版：

```text
非零亮度低于 32 时钳到 32/255，防止自动亮度最低时物理黑屏
0 仍为 0，允许真正息屏
最终 services.jar SHA-256: 3bcd46e13e76e892a4956d4d12e04dab58ba9d7bef4ef8671b00fb5453d32c6d
需清 ART 缓存；DIM 卡黑另因 stay_on_while_plugged_in=7，已恢复 0
```

脚本：

```text
tools/brightness/patch_brightness_services.py
tools/brightness/patch_brightness_floor.py
```

### 10.2 WiFi 通用修复

根因：

```text
SupplicantStaNetworkHal.setGroupCipher failed: FAILURE_ARGS_INVALID
MIUI Android 10 框架传入的 cipher mask 含旧 EMUI8 supplicant 不支持项
```

修复：

- 仅重写 `SupplicantStaNetworkHal` 两个 cipher mask 方法为 TKIP+CCMP；
- 终版基于 v27 NOP 的 `wifi-service.jar` SHA-256：`e1e946ce46f53bb20e10ac441e4268866e605695c78ff8a517f9074f085cfad6`；
- 配置 XML 窄掩码只是 workaround，新热点 Q/P 已验证；
- `/vendor/bin/wpa_supplicant_honor7a` 补 `wlan.driver.trigger=start`（SHA `2fb0d60d…`，标签 `hal_wifi_supplicant_default_exec`），勿手动 `svc wifi` 热切；
- 实测多个全新 WPA/WPA2 个人热点可连接，手动 WiFi 开关修复。
- WPA3 / GCMP-256 / 802.1X / WEP 无支持证据。

脚本：

```text
tools/wifi/patch_wifi_general_smali.py
tools/wifi/wpa_supplicant_honor7a.hotfix
```

### 10.3 相机

- MIUI 相机依赖 Xiaomi 私有 vendor tag `xiaomi.ai.asd.enabled`；
- 当前 EMUI8 vendor 没有该 tag，MIUI 相机崩溃；
- 标准 Camera2 应用 Open Camera 可用，前后摄与拍照闪光实测通过；
- Open Camera 1.57：
  ```text
  https://f-droid.org/repo/net.sourceforge.opencamera_97.apk
  SHA-256: 4a9c6d8c98d536e8858bb15c15aa405124e4190a23fe641e6e53cbeb35a930d9
  ```

### 10.4 电话与 VoLTE

根因：

```text
telephony-common 对 subId=-1 拼出 content://telephony/siminfo/-1
com.android.phone 约每 2 秒崩 UnsupportedOperationException
```

修复：

- `tools/telephony/patch_telephony.py` 使用 smali 3.0.10（2.5.2 产物不可部署）修补 `telephony-common.jar`；
- 终版 `telephony-common.jar` SHA-256：`06b1783308516558499e53b970e3e07d61e9deb1ce15b4b800e04d3fc8a38229`；
- 两包重新 `pm enable` 恢复；
- `tools/telephony/caf_ims_boot.sh` / `.rc` 设置 `org.codeaurora.ims` 为默认 IMS service；
  - `caf_ims_boot.rc` 必须 `seclabel u:r:su:s0` 并等 12s；
  - `org.codeaurora.ims` 用 `-d` 而非 `-c`（carrier 保留 `com.google.android.ims`）；
  - QTI 只激活 DDS 一路 IMS；
- 双卡 `LOADED,LOADED`，`com.android.phone` 稳定；
- 真实 VoLTE 通话打通并重启持久化；
  - 4 次通话约 154 秒；用户手动完成两卡间及跨机短信收发（DSDS 单通并发受限），助手未主动发起计费/付费短信端到端测试；
- DSDS 单通限制仍在。

### 10.5 GMS ANR

- Google Play services 旧版持续 ANR/重启循环；
- 更新到 26.49.34 并重建旧 `app_chimera` 后恢复；
- APK SHA-256 `76619825…`，与原厂同证书；
- Google 账号登录 / Play 下载与重启持久未专项验收；
- APKMirror 链接与 SHA 见 `docs/EXTERNAL_BINARY_PROVENANCE.md`。

### 10.6 手电筒与硬件实测

手电筒：

- 根因：缺 `/system/etc/device_features/msm8937_64.xml` 导致 MIUI 私有 flashlight/spotlight 节点不存在；真实节点 `torch-light0/1` 仅收 1–10 的亮度值；
- 新增 `/system/etc/device_features/msm8937_64.xml`：
  ```text
  support_android_flashlight=true
  ```
  - 文件 203 B，SHA-256 `e648ea82…`；
- SystemUI 走标准 `CameraManager.setTorchMode()`；
- 下拉快捷设置瓦片与重启后持久化均实测通过；
- 文件：`tools/flashlight/msm8937_64.xml`。

硬件实测结论：

```text
传感器：加速度计、环境光、距离、计步、显著运动，共 5 个
无磁力计/指南针、无陀螺仪、无独立 Gravity 虚拟传感器
振动马达：驱动和服务有响应，但用户手持无体感，倾向硬件/排线问题
 notification LED：红、绿均可用
麦克风：用户要求跳过，未判定
拍照闪光：OpenCamera 拍照瞬间闪光正常
指纹：HAL 在线，但 Settings 缺 ChooseLockPattern/ChooseLockPassword，无法完成常规锁屏凭证设置与录入流程；原始交接中同时存在 count=0 与刷内核后 count=1 的观察，公开口径保留“录入流程不可用、HAL 存活”，不硬判已录入数量
Step Counter / Significant Motion 仅 HAL 暴露，未专门步行计数验收
notification LED 自动呼吸节奏未单独验收
torch-light1 未单独点亮验收
camera.provider@2.4 反复重启：legacy/0 ready with 6 camera devices，DeviceInfo3: Converted ICameraDevice instance to nullptr，torch -2
GNSS HAL 已注册（android.hardware.gnss@1.0::IGnss/default、gnss_vendor），但 location_mode=0 默认关
```

硬件探针源码：`tools/hardware_probe/SensorProbe.java`。

---

## 11. Xmsf 无效设备 ID 警告与 DocumentsUI

### 11.1 Xmsf

警告根因：

```text
com.xiaomi.finddevice 的 READ_DEVICE_IDENTIFIERS AppOp 为 deny
FindDevice 在设备标识相关路径被拒，触发 Xmsf WarningActivity
```

修复：

```bash
cmd appops set --user 0 com.xiaomi.finddevice android:read_device_identifiers allow
cmd appops write-settings
```

并恢复 `com.xiaomi.xmsf/.ui.WarningActivity` 组件启用，等待 `package-restrictions.xml` 落盘后再重启。  
验收：AppOps allow 持久化，WarningActivity 保持 enabled 且不再弹窗。  
**绝不可卸载/禁用 FindDevice**：曾实机卸载后 `system_server` 每约 33 秒崩溃重启、无法开机（enforceAppSignature），靠恢复 `package-restrictions.xml` 救回。`cloud-common-runtime.jar` 回退补丁无效已回滚。

### 11.2 DocumentsUI

FlClash 添加配置时报“没有文件管理器”：

```text
Flutter file_picker 使用 ACTION_OPEN_DOCUMENT
MIUI 文件管理器只支持 GET_CONTENT/PICK
系统缺 AOSP DocumentsUI
```

修复：从 LOS17.1 GSI 提取 `DocumentsUI.apk` 安装到 `/system/priv-app/DocumentsUI/`：

```text
v10/code29；
SHA-256: e8c453cd22e7296c460f97e8b1f8ecfafd92a925e9eed8cc58b42b6d7e962037
```

验收：`OPEN_DOCUMENT`、`OPEN_DOCUMENT_TREE`、FlClash 文件选择器均正常。
边界：未导入配置、未开 VPN；回滚删目录即可。

---

## 12. 123云盘/TWRP 救援资料与工具箱还原

社区提供的 `123云盘.zip` 是本轮重要救援素材，内含：

```text
原厂 stock recovery_ramdisk
完整可引导 TWRP 镜像
奇兔 recovery_ramdisk
aboot
readme.md（对应 Coolapk 原帖）
```

关键文件与实测：

```text
RECOVERY_RAMDIS.img：30,373,172 B，p43 干净回滚基准，非 TWRP
TWRP-3.3.0-msm8937_64-20190413.img：53,489,664 B；完整镜像，但本机 fastboot boot 失败回落，勿再用
source/rec/twrp.img：10,395,648 B，与“畅享8e 没试过”TWRP 逐字节相同
ABOOT.img：高风险，勿刷
```

实机核对：p43 前 10,395,648 B 仍是奇兔 TWRP 载荷，问题只在头部 cmdline 缺 `androidboot.hardware=qcom` / `androidboot.bootdevice=7824900.sdhci`（仅改前 2KB）；`fastboot boot hybrid_p41_sdfix3_twrp.img`（57,153,536 B）多次成功，按键直进未最终确认；9008 EDL 无账号授权锁、拆后盖指纹排线风险属未实测兜底。

关键事实：

- TWRP = **p41 内核 + p43 recovery_ramdisk**；
- `source/rec/twrp.img` 与社区所谓“畅享8e 没试过”的 TWRP 文件逐字节相同：
  ```text
  SHA-256: 6d687eb2b62655438cd8115899d0264bf8e45cefd0dce8c19827df02071c9bf7
  ```
- 作者在同一型号上用 `fastboot flash recovery_ramdisk` / `fastboot flash ramdisk` 成功；
- EMUI 可能自动恢复官方 Recovery，需在进系统后及时处理还原文件或屏蔽自动恢复；
- 进 Recovery 按键提示：拔出数据线，按住电源+音量上，出现 `booting now` 时松开。

工具箱 `7AToolMain.exe` 还原出命令序列：

```bat
fastboot oem unlock code...
fastboot flash ramdisk source\boot\rootramdisk-b186.img
fastboot flash ramdisk source\boot\officialramdisk-b171.img
fastboot flash recovery_ramdisk source\rec\twrp.img
fastboot flash recovery_ramdisk source\rec\officialrec-b171.img
```

严禁写入 `oeminfo`、`nvme`、`frp`、`secure_storage`、`modemst1/2`；严禁刷 AUM-TL00 固件。

救援与传输补充：

```text
43 分区备份约 5.6 GB + MANIFEST（设备端 /data/local/tmp/bak/parts/）
export_small.py：512 KB 分块 + 断点续传 + SHA256 导出 37 个小分区共 446.5 MiB
按键表：
  音量下 + 电源 = fastboot
  拔线 + 音量上 + 电源 = p43 TWRP，出现 "booting now" 松手
  插线 + 音量上 + 电源 = eRecovery
USB 枚举：persist.sys.usb.config=hisuite,mtp,mass_storage,adb 走 12d1:107d；
  ADB 分支为 18d1:4ee7
fastboot 28.0.1 在同型号成功，FBLOCK=lock 不等于 fastboot 不能写
回滚点：kernel.img 写入前 5cf13856…；ROLLBACK_p41_v3all_current.img
```

---

## 13. P1：ART / logd 高负载与完整修复

### 13.1 现象

整机空闲但 CPU 波动大，dmesg 反复出现：

```text
Jit thread pool ... syscall 283 / 389
Huawei do_ni_syscall register dump
logd.klogd 满核空转
```

### 13.2 根因拆分

1. **B：ART boot image 不完整**
   - `boot-telephony-common.art/oat/vdex` 不一致或缺失；
   - `dex2oat failed to create a runtime (code 512)`；
   - 修复：用修补后的 `telephony-common.jar` 整套重建 21 个 boot image。
2. **A1：内核不支持 `membarrier`**
   - Android 10 ART 使用 membarrier 283/389；
   - 3.18 内核不支持；
   - Huawei `do_ni_syscall` 打印完整寄存器转储，刷屏且耗 CPU。
3. **A2：`logd.klogd` 读 `/proc/kmsg` 被拒**
   - 实证：内核 `do_syslog(SYSLOG_ACTION_READ)` 仅放行 `kmsgcat` / `xlogcat-early`，`logd.klogd` 被 `-EFAULT` 拒，`kmsg_poll` 永久 `POLLIN`，`LogKlog` 无退避紧循环（约 22 万次 read/s）；
   - “EMUI8 init 传 fd 与 AOSP10 logd 期望不一致”是早期未证实假设，不作为最终根因；
   - 过渡 A2-U：`/vendor/default.prop` 追加 `ro.logd.kernel=false`，净释放约 1.07 核；后来已恢复原厂属性，回滚旧内核时若需继续避免空转须同时恢复 A2-U 属性。

### 13.3 p1a 内核最终修复

补丁：`tools/kernel/p1a_kernel.patch`

```text
traps.c：
  regs->syscallno == 283 || 389 → return -ENOSYS;
  不打印 Huawei 寄存器转储

printk.c：
  新增 LOGD_KLOGD_TASK_NAME "logd.klogd"
  do_syslog SYSLOG_ACTION_READ 条件中精确放行 logd.klogd
```

产物：

```text
kernel_p41_p1a_a1a2_v1.img
SHA-256: a35eb8fbc6cd1efe8769c99689b902d0b94667eb925c9709a938a0d813dfbe31
```

验收：

```text
logd 含 logd.klogd 线程，睡眠态，约 0.24% 单核
logcat -b kernel 恢复正常内核日志
JIT dump / syscall 283 / 389 / do_ni 转储 = 0
dex2oat code512 不复现
版本串不变，以 p41 SHA a35eb8fb…dfbe31 识别
p1a 是 A1 + A2 合并终修；A1 仅静默返回 -ENOSYS，真实 membarrier 仍未实现
```

构建与部署脚本：

```text
tools/kernel/p1a_kernel.patch
tools/kernel/restore_vendor_prop_orig.sh
tools/kernel/sample_newkernel_klogd.sh
tools/boot_rebuild/build_candidate.sh
tools/boot_rebuild/validate_candidate.py
tools/boot_rebuild/install_d.sh
docs/BOOT_REBUILD_PLAN.md
```

---

## 14. 热点最终修复

### 14.1 根因

```text
EMUI8 vendor 只有 legacy /vendor/bin/hostapd
MIUI Android 10 framework 要求 android.hardware.wifi.hostapd@1.0::IHostapd/default
framework 尝试 createApIface 创建虚拟 AP iface，vendor HAL 不支持
VINTF fragment + KernelSU 模块越过 HIDL 后仍卡 vendor createApIface（configureChip error4）
```

### 14.2 三件套

1. KernelSU 模块 `honor7a_hostapd_bridge`：
   - 注册 phh TrebleApp `Hostapd` HIDL stub 为 default；
   - `HostapdMain.smali` / `HostapdMain.dex`；
   - `service.sh` / `supervise.sh` 保活。
2. VINTF fragment：
   ```text
   /system/etc/vintf/manifest/manifest_wifi_hostapd.xml
   SHA-256: 0e50bd2ce9c48b4c3d0841fa8c58f3fd0883f0a5d6ec5c63e3a1a7eaa05eb584
   ```
3. 修补 `wifi-service.jar`：
   - v3：`createApIface → wlan0` 回退，默认 SSID `Honor 7A`，teardown 直接调用 `onSoftApInterfaceDestroyed`；
   - v3 首次完整 AP 成功，但客户端真实上网未确认；改密码触发约 7s 迟到 STA destroyed 回调拆 AP；
   - v6：修复快速重启竞态，密码修改/立即重开后旧 STA destroyed 回调不再拆掉 AP；
   - v6 SHA-256：`83717e231d4953185dc68a9d85058cd7bdef8a10d1a886219b20ffca96e63328`。

### 14.3 相关哈希

```text
HostapdMain.dex:
  e4513011967d24fe3b875e8508d854850e2c996360903a6509f649a8dbd26ee3

TrebleApp.apk（LOS17.1 提取）:
  0efbfd58076690146f201cb58710e4dcc5ed84e938f387274be431f61df92fce

TrebleApp.racefix.apk（派生，未上传）:
  3886cc6faef3efa37da2c2340450941ca1cb35b8a041b4d818efdc428818374f
```

### 14.4 用户验收

- 另一台手机连接热点并成功上网；
- 热点开启时编辑密码并确认，热点重启后另一台手机重新连接仍可上网；
- 热点任务完成。

公开构建说明：`tools/hotspot_bridge/README_BUILD.md`、`docs/HOTSPOT_V6_PATCH_NOTES.md`。

---

## 15. 整机审计、Root 检测与模块兼容性

### 15.1 2026-12-27 整机只读审计

结论：

```text
uptime 约 7h17m
CPU 约 96% idle
crash buffer 为空，无 FATAL EXCEPTION / ANR / Watchdog / dex2oat 失败
Wake Locks size=0，设备 Asleep，充电中，电量 100%
load average 约 7 是假高：7 个内核线程处于 D 状态，不是 CPU 跑满
内存：MemTotal 2.7G，MemAvailable 约 1.53GB，SwapUsed 约 1.07GB
```

### 15.2 地区/身份混杂

```text
ro.miui.build.region=global
ro.product.locale=en-GB
ro.product.locale.language=zh
ro.product.locale.region=CN
persist.sys.locale=zh-CN
ro.hw.country=cn
gsm.operator.iso-country=cn,cn
ro.product.manufacturer=Xiaomi
ro.product.system.model=Redmi 8
ro.product.system.device=olive
ro.build.display.id=AUM-AL00 8.0.0.204(C00)
```

结论：这是 MIUI Global GSI + EMUI8 vendor 的正常混搭；不建议强改 `ro.miui.build.region=cn` 或强改 fingerprint。

### 15.3 Root 暴露

```text
ro.boot.verifiedbootstate=orange
ro.boot.flash.locked=0
ro.boot.selinux=permissive
ro.debuggable=1
ro.build.type=userdebug
ro.adb.secure=0
SELinux Permissive
ReSukiSU 管理器存在
su / /data/adb/ksu / ksud / /data/adb/modules 存在
```

### 15.4 三款 Root 检测 App

| App | 包名 | 版本 | SHA-256 |
|---|---|---|---|
| Securify | `io.github.rabehx.securify` | `2.1.0-foss` | `8f531882a37cdc8d900c4f222a068d13571f026a2ab7834fff0f81e6a8e1d5a2` |
| Native Root Detector | `com.reveny.nativecheck` | `7.7.0` | `1033d24102af2632fe5c379e28c9ea9a20bc1d570e171ac3e50f8afd35fc4bd6` |
| SecurityRiskAndroid | `com.example.securitysample` | `1.0` | `48dd9aa14e99fcb690683fbd23ebaa67b8df2d9de733040b5d26d4a62b23165b` |

SecurityRiskAndroid 结果：

```text
SCORE=23
VERDICT=BLOCK
```

命中项：

```text
KERNELSU_SUPERCALL=DETECTED
KERNELSU_PROBE=DETECTED
DISK_ROOT_ARTIFACTS=DETECTED
USB_DEBUGGING=DETECTED
BOOTLOADER_UNLOCKED=DETECTED
BUILD_PROPS=DETECTED
SUSPICIOUS_MAPS=DETECTED   # /memfd:/jit-cache，疑似 ART JIT 误报
```

CLEAN 项包括：

```text
ROOT_PATHS=CLEAN
ROOT_MOUNTS=CLEAN
DEADBEEF_PROBE=CLEAN
SELINUX_INCONSISTENCY=CLEAN
MAPS_ARTIFACTS=CLEAN
MAPS_FILTERED=CLEAN
PROC_VIEW_MISMATCH=CLEAN
SMAPS_CONSISTENCY=CLEAN
DEBUGGER=CLEAN
LINKER_INLINE=CLEAN
GOT_PLT=CLEAN
JNI_TABLE=CLEAN
JVM_TABLE=CLEAN
MODULES=CLEAN
PACKAGE_RISK=CLEAN
FRAMEWORK_RUNTIME=CLEAN
MEMORY_LIVE=CLEAN
MEMORY_DISK=CLEAN
```

结论：mount/maps/proc/JNI/GOT/PLT 隐藏做得不错；主要暴露是 KernelSU supercall、磁盘 `/data/adb`、真实 bootloader/userdebug/Permissive/ADB 姿态。

### 15.5 隐藏模块兼容性

下载并分析的模块：

1. `susfs4ksu-module` — 上游 helper 与自定义 3.18 SUSFS 命令接口不匹配；
2. `BRENE` — 安装阶段版本探测失败并 abort，不会 bootloop；
3. `ReSuSFS` — 安装后因全局改 ADB/SELinux/props 与这台 GSI 冲突，已禁用；
4. `ZygiskNext` — 框架；
5. `Zygisk Assistant` — 会全局 `ro.adb.secure=1` / `ro.debuggable=0`，已禁用；
6. `HMA-OSS` — 隐藏应用列表；
7. `TrickyStoreOSS` — Keystore / attestation；
8. `TrickyStore` — 与 OSS 同 ID，未覆盖安装；
9. `FuseHide` — Android 12+，不适用。

当前模块启用/禁用状态见 `docs/MODULE_COMPATIBILITY.md`。

---

## 16. ADB 授权弹窗缺失与诊断日志

### 16.1 问题

这台 MIUI GSI 一直没有正常“允许 USB 调试吗？”弹窗。以前 ADB 能用，是因为 `ro.adb.secure=0` 或预先加入允许名单，不是因为授权 UI 正常。

当 ReSuSFS / Zygisk Assistant 把 `ro.adb.secure` 改成 1 后，adbd 要求 RSA 授权，但手机端没有可用弹窗，电脑端显示 `unauthorized`。

### 16.2 静态分析链路

拉下并反编译：

```text
services.jar
framework-res.apk
MiuiSystemUI.apk
Settings.apk
framework.jar
```

结论：

```text
services.jar: com.android.server.adb.AdbDebuggingManager 存在
framework-res.apk:
  config_customAdbPublicKeyConfirmationComponent =
    com.android.systemui/com.android.systemui.usb.UsbDebuggingActivity
MiuiSystemUI.apk:
  UsbDebuggingActivity 存在，继承 miui.app.Activity，使用 miui.app.AlertDialog
  onCreate 读取 fingerprints/key，任一为空则 finish()
```

因此弹窗缺失更可能是 Activity 解析/启动失败、MIUI AlertDialog/主题资源不兼容，或 `ro.adb.secure=0` 下根本不走授权流程。

详见 `docs/ADB_AUTH_DIALOG_ANALYSIS.md`。

### 16.3 诊断日志工具

`diag_logctl` 控制早期 boot 日志探针：

```bash
diag_logctl status
diag_logctl on
diag_logctl off
diag_logctl restart
```

输出：

```text
/data/local/tmp/lcdump
/data/local/tmp/hvprobe
/data/local/tmp/hist/<boot_id>
```

开启后 cross-reboot 生效；诊断后应关闭，避免长期 IO/CPU 开销。
OFF 时 init 仍可能拉起 idle gate shell，`mode=OFF` 与 `last_lcdump_tick` 才是真实状态。

---

## 17. GitHub 整理与免责声明

最终 GitHub 仓库：

**https://github.com/369369him/honor7a-miui12-gsi-fixes**

包含：

```text
README.md
MANIFEST.sha256
docs/
tools/
evidence/
```

明确排除：

```text
原厂/GSI/vendor/system/kernel/ramdisk/TWRP 镜像
专有 APK、第三方 APK、模块 ZIP
IMEI、序列号、Wi-Fi 密码、ADB 公钥、小米账号
原始未脱敏日志、个人路径、账号数据
WSL ext4.vhdx、完整内核源码树
```

免责声明：

- `README.md` 顶部；
- `docs/DISCLAIMER.md`；
- `docs/RESCUE_AND_BACKUPS.md`。

措辞核心：本仓库仅为个人研究记录，不是刷机教程、成品 ROM、技术支持或保修承诺；任何参考、照搬、改编、运行导致的设备无法开机、基带/IMEI/分区/内核损坏、数据丢失或其他损失，均由操作者自行承担；作者与仓库所有者不承担责任。

交付边界：

```text
当前 system/vendor/data 不是任何现成完整镜像的逐字节快照
v17 是最后完整 system 镜像；其后 v20/v21/v24/v27/sdfix5 以及亮度/WiFi/电话/GMS/手电筒/Xmsf/DocumentsUI/P1/热点补丁均为原地增改
重刷 v17 会丢后续修复；公开仓库仅脚本/文档/证据，不含一键还原镜像
TWRP 大文件传输：1MB 分块约 4MB 处必掉线，需 512KB/块 + 块间休眠 3 秒 + 断点续传 + /data/local/tmp/
ADB 端口 5037/60254/40368/40369 曾浮动
```

---

## 18. 仍存在的已知问题与边界

```text
Fingerprint：HAL 在线，但 Settings 缺 ChooseLockPattern/ChooseLockPassword，无法设置锁屏凭证与录入
默认浏览器 / 默认相机未设置
MIUI 相机依赖 Xiaomi 私有 vendor tag，仍可能崩溃
Health app com.mi.health 可能因 APK 内缺 libwcdb.so 崩溃
Bootloader unlocked / ro.debuggable=1 / userdebug / Permissive / KernelSU traces 仍可见
USB debugging 授权弹窗不出现
振动马达驱动响应但实体无体感，疑似硬件/排线
指南针/陀螺仪硬件不提供
单外放扬声器，无立体声双扬
Root 检测：强检测 App 仍可通过 supercall、磁盘、bootloader、调试属性命中
Early 12-23 中间态，已由 telephony-common.jar 负 subId 早退修复并恢复两包：
  com.android.phone 崩溃循环（siminfo/-1；禁用后变 Unknown URI siminfo）
Early 12-23 中间态，已证伪为 MIUI 相机私有 vendor tag 问题：
  camera.provider@2.4 反复重启（DeviceInfo3: Converted ICameraDevice instance to nullptr，torch -2）
GNSS HAL 已注册但 location_mode=0 默认关
Step Counter / Significant Motion 仅 HAL 暴露；notification LED 自动呼吸未验；torch-light1 未单独点亮
GMS 账号登录 / Play 下载与重启持久未专项验收
助手未主动发起付费短信测试；用户手动两卡间及跨机短信收发已通过，仅 DSDS 单通并发受限
```

---

## 19. 红线与操作纪律

1. 只针对 `AUM-AL00`，不要套用到 AUM-L29/AUM-TL00/LDN/ATU。
2. 不写 `oeminfo`、`nvme`、`frp`、`secure_storage`、`modemst1/2`、`persist`。
3. 不刷错机型/分区/固件包；p41 是 kernel，p42 是 ramdisk，p43 是 recovery_ramdisk，p38/39/40 是 eRecovery。
4. 不回锁 Bootloader。
5. 不在当前自定义 p41 + GSI 上直接刷原厂完整固件当回滚。
6. 每次分区写入前确认目标、字节数、SHA-256 与救援路径。
7. 大文件在 TWRP 下使用 512 KB 分块 + 断点续传 + 持久路径 `/data/local/tmp/`。
8. 区分“已实机验证 / 仅日志证据 / 推测未验证”，不要把旧结论当最终状态。
9. 用户纠正时立即承认并修正，不沿用旧假设。
10. ADB 端口漂移时先枚举所有 server 端口，不要把“端口不对”误判为系统或模块故障。

---

## 20. 一句话总结

从一个社区提供的 Android 9 LineageOS 开始，这台 Honor 7A 经历了：

```text
LOS16 → LOS17.1 GSI 首启与基础兼容
APatch 失败回滚 → BakaSU/ReSukiSU V1 内核 Root
phh-su 清理 → M0–M4 自定义 3.18 SUSFS 51 PASS
LOS+MIUI 模块支线试错与放弃
MIUI 12 Global GSI 选包、分区扩容、v1–v17 启动修复
sdfix2/3/5 解决 sdcardfs/SELinux panic
ADB 安装解锁与 GuardProvider
亮度、WiFi、相机、电话/VoLTE、GMS、手电筒、Xmsf、DocumentsUI 修复
P1 完整根因修复与 p1a 内核
热点 HIDL 桥接 + wifi-service v6 最终验收
Root 检测审计、模块兼容性、ADB 授权弹窗分析
脱敏 GitHub 归档与免责声明
```

最终状态不是“完美原厂化”，而是一套**可回滚、可解释、大部分功能已实机验证、但清晰保留已知限制的 Honor7A MIUI 12 Global GSI 移植与内核 Root 研究档案**。
