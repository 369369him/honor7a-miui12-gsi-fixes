# Honor7A AUM-AL00 多机型一键刷机工具框架（TWRP，无镜像骨架）

## 目标

先制作用于后续填充镜像的**无镜像骨架框架**，支持按机型与容量拆分多个 ZIP。正式填入镜像后，在已解锁 Bootloader 的 Honor 7A AUM 系列上，从原厂 EMUI8 或现有恢复环境进入 TWRP，通过一个 ZIP 自动完成：

1. 检测分区布局；
2. 必要时把 `p54 system` 扩到约 4 GiB；
3. 重建 `p55 userdata` 为 f2fs；
4. 刷入选定的系统镜像：
   - 当前 MIUI 12 Global GSI 修复态；
   - 自优化 LineageOS 17.1 GSI；
5. 刷入选定内核：
   - `p41_p1a_a1a2_v1.img`（当前 MIUI 推荐）；
   - `p41_7a_ksu_v3_all.img`（LOS17.1/SUSFS 51 PASS 版本）；
   - 原厂 p41 回滚镜像；
6. 可选刷入当前 `p42 ramdisk`、`p51 vendor`；
7. 输出备份与日志。

## 多机型 / 多容量支持

本工具框架采用动态 GPT 检测：

```text
system 起始扇区固定检查为 3670016；
system 目标结束扇区固定 12058624（约 4GiB）；
userdata 起始扇区固定 12058625；
userdata 结束扇区从当前设备 GPT 的 p55 End 自动读取，不写死 32GB 数值。
```

因此同一脚本可支持：

```text
2GB + 16GB：userdata End 约 21,491,679（4PDA 示例，需真机确认）
3GB + 32GB：userdata End 约 61,071,326（本机实测）
```

不同机型的 vendor/cust/ramdisk/kernel/system 仍必须通过 `profiles/` 或外置选择文件区分，不能一个镜像通刷。

## 重要边界

- 本目录只包含**自写脚本框架**，不包含原厂镜像、MIUI 专有 APK、vendor/system 镜像、kernel 镜像或第三方 Recovery 镜像。
- 自动扩容会删除并重建 `p54/p55`，**必然清空 userdata**。脚本强制要求外部确认文件 `CONFIRM_WIPE_DATA`，防止误触。
- 一键包必须放在 **外置 SD 卡 / OTG U 盘**，不能放在会被格式化的内部存储。
- 本工具只针对 AUM 系列已核实的分区起始布局：
  ```text
  p54 system start = 3,670,016
  p54 system end   = 12,058,624 after expansion
  p55 userdata start = 12,058,625
  p55 userdata end   = 从当前设备 GPT 自动读取
  ```
  若 system 起始扇区不是 3,670,016，或剩余空间不足 4GiB + userdata，脚本直接中止。

## 当前骨架状态

当前包是 **FRAMEWORK_ONLY**：

```text
不含 system/vendor/ramdisk/kernel 镜像；
不含 parted/mke2fs/make_f2fs 静态工具；
允许 DRY_RUN=1 检测机型、容量、分区表与 profile；
真正刷写会在缺少镜像时主动中止，避免误刷空包。
```

已生成无镜像骨架 ZIP：

```text
skeleton_zips/Honor7A_Framework_AllProfiles.zip
skeleton_zips/Honor7A_MIUI12_3G32_FRAMEWORK.zip
skeleton_zips/Honor7A_MIUI12_2G16_FRAMEWORK.zip
skeleton_zips/Honor7A_LOS17_3G32_FRAMEWORK.zip
skeleton_zips/Honor7A_LOS17_2G16_FRAMEWORK.zip
skeleton_zips/Honor7A_KernelOnly_FRAMEWORK.zip
skeleton_zips/Honor7A_AUM-AL00A_3G32_FRAMEWORK.zip
skeleton_zips/SKELETON_MANIFEST.txt
```

其中 `Honor7A_AUM-AL00A_3G32_FRAMEWORK.zip` 是按当前已连接手机实测生成的**同机型同架构**骨架包：

```text
ro.hw.oemName = AUM-AL00A
display/fingerprint model = AUM-AL00
MemTotal = 2905320 kB（约 3GB RAM）
storage = 32GB
p54 system = 4GiB 已扩容
p55 userdata = 23.37GiB f2fs
```

实测文件 `profiles/AUM-AL00A_3G_32G.measured.txt` 只包含非个人设备结构字段；未读取内部存储、应用数据、账号、Wi‑Fi 密码、IMEI、序列号或 ADB 公钥。

第一个正式命名的本地 MIUI12 包：

```text
skeleton_zips/Honor7A_AUM-AL00A_3G32_MIUI12_FRAMEWORK.zip
```

它是 `FRAMEWORK_ONLY`，不含镜像；用于锁定同机型同架构 MIUI12 刷机包结构与镜像槽位。填入真实镜像并把 `PACKAGE_MODE` 改为 `READY` 后，才可用于正式刷入。

完整 `Honor7A_AUM-AL00A_3G32_MIUI12_READY_CURRENT.zip` 已在本地生成并校验完成，但**不上传 GitHub**：

```text
原因 1：包含 p54 system / p51 vendor / p42 ramdisk / p41 kernel 设备系统链镜像；
原因 2：体积约 5.0 GB，超过 GitHub 网页上传限制，不适合作为仓库文件。
```

本地生成方式见 `export_system_chain.py`、`import_system_and_build_ready.py` 与 `build_ready_current_miui12_zip.py`；公开仓库只保留自写脚本、profile、校验清单和无镜像骨架包。

本机只读 dry-run 校验：

```bash
python3 local_dryrun_check.py
```

它会通过 ADB 读取最小非个人字段，确认当前手机是否匹配 `AUM-AL00A_3G_32G` profile。  
当前实测结果：`RESULT=MATCH`。

重新生成骨架包：

```bash
python3 build_skeleton_zips.py
```

如果多机型差异过大，建议拆成多个包：

```text
Honor7A_MIUI12_3G32_FRAMEWORK.zip
Honor7A_MIUI12_2G16_FRAMEWORK.zip
Honor7A_LOS17_3G32_FRAMEWORK.zip
Honor7A_LOS17_2G16_FRAMEWORK.zip
Honor7A_KernelOnly_FRAMEWORK.zip
```

## 推荐目录结构

```text
Honor7A_OneClick_TWRP.zip
├── META-INF/com/google/android/update-binary
├── META-INF/com/google/android/updater-script
├── tools/
│   ├── common.sh
│   ├── detect_profile.sh
│   ├── expand_system_4gib.sh
│   └── flash_selected.sh
├── config/
│   └── default.conf
├── profiles/
│   ├── AUM-AL00_2G_32G.env
│   ├── AUM-AL20_3G_32G.env
│   ├── AUM-AL00_2G_16G.env
│   └── AUM-TL00_2G_32G.env
├── roms/
│   ├── miui12/
│   │   └── system.img.raw
│   └── los17/
│       └── system.img.raw
├── kernels/
│   ├── p41_p1a.img
│   ├── p41_v3_all.img
│   └── p41_factory.img
├── ramdisk/
│   ├── ramdisk_miui.img
│   └── ramdisk_los17.img
├── vendor/
│   ├── vendor_miui_current.img
│   └── vendor_los17.img
└── tools_bin/
    ├── parted
    ├── mke2fs
    ├── make_f2fs
    └── resize2fs
```

## 外部选择文件

在**外置 SD 卡 / OTG** 上创建目录：

```text
/external_sd/Honor7A_OneClick/
```

选择文件：

```text
CONFIRM_WIPE_DATA     # 必须存在，确认清空 userdata
ROM=miui12            # 或 ROM=los17
KERNEL=p1a            # p1a / v3all / factory
WIPE=YES              # 可选，默认 YES
```

如果不创建 `CONFIRM_WIPE_DATA`，脚本会拒绝执行。

## 从当前手机导出镜像

在 TWRP 或已 root 环境下，把镜像导出到外置 SD/OTG：

```sh
BY=/dev/block/platform/soc/7824900.sdhci/by-name
OUT=/external_sd/Honor7A_Images
mkdir -p "$OUT"

dd if="$BY/system" of="$OUT/system_miui12_current.img.raw" bs=4M
dd if="$BY/vendor" of="$OUT/vendor_miui_current.img" bs=4M
dd if="$BY/ramdisk" of="$OUT/ramdisk_miui_current.img" bs=4M
dd if="$BY/kernel" of="$OUT/kernel_p41_p1a.img" bs=4M
sync
```

这些镜像体积大且含专有内容，**只做本地刷机包，不进入 GitHub 公开仓库**。

## 打包

```bash
cd Honor7A_OneClick_TWRP
zip -r ../Honor7A_OneClick_TWRP.zip META-INF tools config roms kernels ramdisk vendor tools_bin
```

## 首次进入 TWRP

若原厂系统没有可用 TWRP，用已验证可用的混合启动镜像：

```bash
adb reboot bootloader
fastboot devices
fastboot boot hybrid_p41_sdfix3_twrp.img
```

不要使用早期 `TWRP-3.3.0-msm8937_64-20190413.img` 完整 53MB 镜像作为本机启动镜像；本机实测 boot 失败回落。
