# Honor7A AUM-AL00 一键刷机工具框架（TWRP）

## 目标

在已经解锁 Bootloader 的 **HONOR AUM-AL00 / 荣耀畅玩 7A** 上，从原厂 EMUI8 或现有恢复环境进入 TWRP 后，通过一个 ZIP 自动完成：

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

## 推荐目录结构

```text
Honor7A_OneClick_TWRP.zip
├── META-INF/com/google/android/update-binary
├── META-INF/com/google/android/updater-script
├── tools/
│   ├── common.sh
│   ├── expand_system_4gib.sh
│   └── flash_rom.sh
├── config/
│   └── default.conf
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
