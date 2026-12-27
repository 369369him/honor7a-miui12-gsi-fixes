# Honor7A 根隐藏相关模块下载与推荐顺序

下载日期：2026-12-27。全部仅为下载/归档，**没有安装到手机**。

当前设备：Honor7A AUM-AL00，MIUI 12 GSI（Android 10），ReSukiSU 4.2.0-rc3，p41 自定义内核（SUSFS v2.4.0 P0 兼容层，不含标准 ksu_susfs 用户态命令接口）。

## 推荐顺序（按对当前设备/当前检测项的潜在价值和适配优先级）

1. **01_susfs4ksu-module** — sidex15/susfs4ksu-module v1.5.2+_R28
   - 最标准的 SUSFS 用户态辅助工具；若能先补齐/适配内核 SUSFS 命令接口，它是配置 sus_path/sus_mount/sus_map 的基础。
   - 当前内核探测结果：`ksu_susfs show version` 报 `Requires susfs v1.5.3+`；当前直接安装无实际效果，不建议现在装。
2. **02_BRENE** — rrr333nnn333/BRENE v0.0.79
   - 功能最全：隐藏 `/data/local/tmp`、root App 目录、部分 maps/mount 痕迹、隐藏 adb socket、spoof 系统属性等。
   - 当前内核探测：`susfs show version` 报 `SUSFS operation not supported`；安装脚本会因版本不支持而 abort，不会装上，也因此不会导致 bootloop。
3. **03_ReSuSFS** — ahmed-alnassif/ReSuSFS v26.<IP_REDACTED>
   - 带 WebUI 和完整 props/cmdline/settings 隐藏脚本，参考价值高。
   - 主要面向官方 KernelSU/BakaSU，LKM 仅 GKI 5.10+；咱们 3.18 老内核和 ReSukiSU 组合兼容性差，不建议安装。
4. **04_ZygiskNext** — Dr-TSNG/ZygiskNext v1.5.3
   - 只是 Zygisk 运行框架，不是 root 隐藏本身；只有后续需要 Zygisk 模块时才用。当前检测项不需要。
5. **05_Zygisk-Assistant** — snake-4/Zygisk-Assistant v2.1.4
   - 开源 Zygisk root/Zygisk 隐藏模块；依赖 ZygiskNext。当前 mount/maps/modules 已 CLEAN，优先级低。
6. **06_HMA-OSS** — frknkrc44/HMA-OSS oss-179
   - 隐藏应用列表/包信息；当前 `PACKAGE_RISK=CLEAN`，对本次检测分数基本无帮助。
7. **07_TrickyStoreOSS** — beakthoven/TrickyStoreOSS v3.1.0
   - 开源 Key Attestation/keybox 伪造替代品；不是 root 痕迹隐藏，不解决 KERNELSU_SUPERCALL/DISK_ROOT_ARTIFACTS/BUILD_PROPS。
8. **08_TrickyStore** — 5ec1cff/TrickyStore v1.4.1
   - 同类 attestation 修改工具；仅作参考/备用，不建议当前安装。
9. **09_FuseHide** — XiaoTong6666/FuseHide v249
   - 面向 Android 12+ 的 Xposed 存储路径隐藏；咱们 Android 10，不适用。

## 文件校验（SHA-256）

```text
abcd6bf456ea8189298d9e496faa440201d90e4f0bd93b83c0527589001c9376  01_susfs4ksu-module/ksu_module_susfs_1.5.2+.zip
9dec830f5e9bb4f256d48c87b12b4c9a9ae10c6b87951b1f89b4d29d3fd52abc  02_BRENE/BRENE-v0.0.79.zip
e09e71645170f715c3ce98ce74aa0f17fa1faba3e9533862010e905260e6dd34  03_ReSuSFS/ReSuSFS.zip
186a0a26c9fcb895af1954b42de831433c23d72d1bd0758b986069154359db67  04_ZygiskNext/Zygisk-Next-1.5.3-880-22a1bf5-release.zip
9eca30a269dc676a66f67a9339185dee55cccd47dc1fc8eeea5416124626d67a  05_Zygisk-Assistant/Zygisk-Assistant-v2.1.4-1013f8a-release.zip
c7b99d668db58bb0acb51cbb01859b8c7736b978957d4dcad83bd177edb65e4d  06_HMA-OSS/HMA-OSS-ZYGISK-oss-179-release.zip
f1df8a04d2d020b9c4dda304d22c69ac62be8bdd6187a7bf0a3b94ec2152c9c3  07_TrickyStoreOSS/Tricky-Store-OSS-v3.1.0-172-41383f5-Release.zip
2f5e73fcba0e4e43b6e96b38f333cbe394873e3a81cf8fe1b831c2fbd6c46ea9  08_TrickyStore/Tricky-Store-v1.4.1-245-72b2e84-release.zip
00336676f32d6e58c330bffbfa3c0a8b78139b1d4402ae0d8e153aae5d9a98a7  09_FuseHide/FuseHide-1.249_249-ed525fd-release.zip
```

## 重要提醒

当前 p41 内核自定义 SUSFS P0 接口不兼容上游 `ksu_susfs`/BRENE `susfs` 工具；前三个模块都不能直接安装生效。尤其 BRENE/ReSuSFS 会全局改 props/ADB/部分 SELinux 行为，**不要在未备份 p41/p42/vendor 的情况下直接装**。
