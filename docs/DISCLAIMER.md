# 免责声明 / Disclaimer

## 中文

本仓库只是我个人在 **HONOR AUM-AL00 / 荣耀畅玩 7A** 上做移植、修复、Root 与诊断时留下的公开研究记录、脚本和脱敏日志，**不是面向普通用户的刷机教程、成品 ROM、保修承诺或技术支持服务**。

任何个人或 AI 如果参考、照搬、改编、运行本仓库中的脚本、命令、补丁、下载链接或思路，对设备进行刷机、分区写入、内核编译/刷写、系统框架修改、Root/隐藏模块安装、属性修改、基带/NV/校准相关操作，均应由操作者**自行判断风险并自行承担全部后果**。

相关风险包括但不限于：

```text
设备无法开机 / bootloop / 卡 Recovery 或 eRecovery
内核、ramdisk、system、vendor 或分区表损坏
基带、IMEI、Wi‑Fi/蓝牙/通话、传感器、摄像头、音频异常
数据丢失、应用崩溃、账号或支付/银行功能不可用
失去保修、触发安全策略、OTA 失败或后续维护困难
```

**作者与仓库所有者不对因参考或使用本仓库内容导致的任何直接或间接损失负责。**

尤其请注意：

1. 不要刷错机型、分区或固件包；本记录只针对 `AUM-AL00`，不保证适用于 `AUM-L29 / AUM-TL00 / LDN / ATU` 等其他型号。
2. 不要写入或删除 `oeminfo`、`nvme`、`frp`、`secure_storage`、`modemst1/2`、`persist` 等基带/NV/校准分区。
3. 不要回锁 Bootloader；不要在当前自定义 p41 + GSI 系统上直接刷原厂完整固件当“回滚”。
4. 每次改动前必须做好完整备份并校验 SHA-256；没有救援能力时不要操作分区。
5. 第三方下载链接、解压密码、模块版本和校验值仅用于溯源与复现记录，不构成背书或可用性保证。

## English

This repository is a personal, sanitized research archive of porting, repair, rooting, and diagnostic work performed on a **HONOR AUM-AL00 / Honor 7A**. It is **not** a general flashing guide, finished ROM, support channel, or warranty.

Anyone—human or AI—who copies, adapts, runs, or relies on any scripts, commands, patches, download links, or ideas from this repository does so **entirely at their own risk and responsibility**.

Possible consequences include, but are not limited to:

```text
bootloop / no boot / Recovery or eRecovery loops
kernel, ramdisk, system, vendor, or partition table damage
baseband, IMEI, Wi‑Fi, Bluetooth, cellular, sensor, camera, or audio malfunction
data loss, app crashes, account/payment/banking feature failures
loss of warranty, security policy changes, OTA failure, or future maintenance difficulty
```

**The author and repository owner accept no responsibility for any direct or indirect damage or loss caused by using or relying on this repository.**

In particular:

1. Do not flash the wrong model, partition, or firmware. This archive is specific to `AUM-AL00`; it is not guaranteed for `AUM-L29`, `AUM-TL00`, `LDN`, `ATU`, or other devices.
2. Never write or delete `oeminfo`, `nvme`, `frp`, `secure_storage`, `modemst1/2`, `persist`, or other baseband/NV/calibration partitions.
3. Do not relock the bootloader. Do not flash a full stock firmware package over the current custom p41 + GSI setup as a "rollback".
4. Always make verified backups with SHA-256 before changing partitions. Do not proceed without a rescue path.
5. Third-party links, archive passwords, module versions, and checksums are provided only for provenance and reproducibility records, not as endorsements or guarantees.
