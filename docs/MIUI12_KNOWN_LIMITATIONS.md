# MIUI 12 Global GSI：已知缺陷、不足与安全边界

> 本文件集中说明当前 Honor 7A AUM-AL00 上 MIUI 12 Global GSI 修复态的已知不足。  
> 它不是“失败清单”，而是当前系统真实状态的公开边界：哪些能修、哪些只是缓解、哪些不能在本机当前形态下修。

## 1. SELinux 当前是 Permissive，不是 Enforcing

明确写在这里，避免误解：

```text
getenforce                 = Permissive
ro.boot.selinux            = permissive
当前实际 SELinux 模式      = Permissive
```

原因：

1. 当前系统是 **MIUI 12 Global GSI + EMUI 8 vendor** 的混搭；
2. Android 10 framework 与 Android 8.0 EMUI8 vendor/SELinux 策略不完全匹配；
3. 早期 sdfix3/sdfix4 即使开启 `CONFIG_SECURITY_SELINUX_DEVELOP` / `BOOTPARAM`，用户态仍会把 SELinux 切回 Enforcing，导致 HAL/属性/服务大量失败；
4. 最终 **sdfix5** 在 `security/selinux/selinuxfs.c::sel_write_enforce()` 中强制 `new_value = 0`，使运行时 SELinux 真正保持 Permissive。

后果：

```text
系统安全隔离强度下降；
avc denied 不会真正阻断，只会记录；
强 Root 检测会把 Permissive 作为命中信号；
银行、支付、Play Integrity / Key Attestation 更难通过；
这不是“伪装成 Enforcing”，而是实际 Permissive。
```

不要混淆：

```text
KernelSU 的 selinux_hide / fake_status 可能让检测视图显示 enforcing=1，
但这不等于真实 Enforcing。
```

如果要改回真正 Enforcing，需要重新适配完整 SELinux 策略、vendor/framework 权限与 avc，风险高，可能导致不开机或 HAL 崩溃。当前仓库没有宣称已做到真正 Enforcing。

## 2. Bootloader 与调试姿态仍然暴露

当前已知安全姿态：

```text
ro.boot.verifiedbootstate=orange
ro.boot.flash.locked=0
ro.debuggable=1
ro.build.type=userdebug
ro.adb.secure=0
SELinux=Permissive
KernelSU / ReSukiSU 存在
su / /data/adb/ksu / ksud / /data/adb/modules 存在
```

这些无法靠当前 SUSFS 隐藏完全消除。  
`SecurityRiskAndroid` 实测为 `SCORE=23 / VERDICT=BLOCK`，主要命中 KernelSU supercall、磁盘 `/data/adb`、bootloader、build props、USB 调试与保守 JIT memfd 误报，详见 `docs/ROOT_DETECTION_AUDIT.md`。

## 3. 指纹与锁屏凭证

```text
指纹 HAL 在线；
但 Settings 缺少 ChooseLockPattern / ChooseLockPassword 入口；
无法完成常规锁屏密码设置与指纹录入流程。
```

原始交接中同时有 `count=0` 与刷内核后 `count=1` 的观察，公开口径保留“HAL 存活、录入流程不可用”，不硬判已录入数量。

## 4. 默认组件与应用问题

```text
默认浏览器未设置，http 链接会弹出选择器；
默认相机未设置；
MIUI 相机依赖 Xiaomi 私有 vendor tag xiaomi.ai.asd.enabled，可能崩溃；
标准 Camera2 应用 Open Camera 可用于前后摄；
com.mi.health 可能因 APK 内缺 libwcdb.so 崩溃；
Notes / SoundRecorder 权限曾需要手动授予；
USB 调试授权弹窗在这套 GSI 上不出现，依赖 ro.adb.secure=0 或允许名单。
```

## 5. 地区、身份与 OTA 混杂

```text
ro.miui.build.region=global
ro.product.locale=en-GB
ro.product.locale.language=zh
ro.product.locale.region=CN
persist.sys.locale=zh-CN
ro.hw.country=cn
ro.product.manufacturer=Xiaomi
ro.product.system.model=Redmi 8
ro.product.system.device=olive
ro.build.display.id=AUM-AL00 8.0.0.204(C00)
```

这是 Global GSI + Honor EMUI8 vendor 的正常混搭。  
系统更新器可能误判并提示 MIUI 12.5 OTA，**不要安装**，可能覆盖当前移植、内核或分区。

## 6. 硬件与资源限制

```text
MemTotal 约 2.7GB，zram 1.5GB，内存偏紧，后台被杀明显；
AOSP low_ram 模式未启用；
单外放扬声器，无立体声双扬；
无指南针/陀螺仪，硬件/ODM 未提供；
振动马达驱动有响应但实体无体感，疑似硬件或排线问题；
通知 LED 红绿可用，自动呼吸节奏未完整验收；
Step Counter / Significant Motion 仅 HAL 暴露，未做步行计数验收。
```

## 7. 修补链的维护成本

当前 system/vendor/data 不是任何现成完整镜像的逐字节快照：

```text
v17 是最后完整 system 镜像；
v20/v21/v24/v27/sdfix5 以及亮度/WiFi/电话/GMS/手电筒/Xmsf/DocumentsUI/P1/热点补丁均原地增改；
重刷 v17 会丢后续修复；
公开仓库仅脚本、文档和证据，不含一键还原镜像。
```

热点修复还依赖：

```text
KernelSU 模块 honor7a_hostapd_bridge
VINTF manifest_wifi_hostapd.xml
wifi-service.jar v6
TrebleApp.racefix.apk
```

其中后两者是第三方/派生二进制，没有公开上传。

## 8. 结论

当前系统是可用的、经过大量实机验证的实验性移植，但**不是原厂级安全状态**：

- 最大安全短板：**SELinux 实际 Permissive**；
- 最大检测暴露：unlocked/orange、userdebug、ro.debuggable=1、KernelSU/磁盘痕迹；
- 最大功能短板：指纹录入、默认相机/浏览器、Health app、2.7GB 内存压力；
- 最大维护风险：没有单一完整镜像快照，原地补丁链长。
