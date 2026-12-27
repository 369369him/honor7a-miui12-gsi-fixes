# ART boot image / dexopt 修复实施计划（2026-12-25）

## 总体目标
修复 `/system/framework` 的 ART 多镜像 boot image 缺失 `telephony-common` 组件的问题，使 dex2oat 可正常创建 runtime、后台 dexopt 不再 `code 512`，同时保留已部署的 telephony-common 订阅修复、F AppOps、DocumentsUI 和探针 OFF 状态。任何写 `/system` 的动作都必须以阶段 C 全部通过为前提。

## 红线
- 阶段 B/C 只写 `/data/local/tmp/boot_rebuild_20261225/`，绝不提前写 `/system`。
- 不删除原始镜像、旧备份、用户数据；不碰 modemst/persist/NV。
- 替换前必须有当前 boot 产物完整备份、逐文件 SHA-256 和恢复命令；失败优先恢复原状再分析。
- 探针 `diag_logctl` 保持 OFF；重建期间不运行其他大任务。
- 不在最终汇报记录任何账号/IMEI/密码等敏感值。

## 阶段0：计划与目标
- 目标：将阶段、每阶段目标、验收门禁、失败处理写入计划文件并同步任务清单。
- 验收：本文件存在；任务列表与阶段一致。

## 阶段A：备份与恢复准备
### A1 完整备份
- 目标：把当前 `/system/framework/arm64/boot*` 和 `/system/framework/boot*.vdex` 全部复制到设备 `/data/local/tmp/boot_rebuild_20261225/backup_current/` 与 PC `honor7a-fixes/backups/boot_current_20261225/`，连同当前 `telephony-common.jar` 和现有原始 GSI 备份/旧 telephony 备份保留。
- 验收：源与两处备份逐文件 SHA-256 一致；记录文件数量、总大小、权限、SELinux label、符号链接目标；备份目录不位于 `/system`。
- 失败处理：任何文件备份/校验失败则停止，不进入B。

### A2 恢复路径与资源
- 目标：确认 ADB 端口（5037/60254）与 `su 0` 可用、/system ro、探针 stopped、/data 与内存足够、记录回滚脚本/步骤。
- 验收：ADB/root 实测；空间、内存快照；当前关键修复状态（F allow、DocumentsUI、telephony patch）核对；恢复说明可执行。
- 失败处理：恢复路径不明确或资源严重不足则停在准备阶段。

## 阶段B：暂存区整套重建（不写 /system）
### B1 参数确定
- 目标：依据原镜像头/ART工具确定整套重建参数：bootclasspath 21项顺序、arm64、variant generic、features、compiler-filter=speed、oat170/art074/vdex021、image格式、base、preloaded-classes、dirty-image-objects、mini debug info、startup const strings等，并确定输出布局。
- 验收：形成可执行的候选命令；先在暂存目录输出；不含任何写 `/system` 的操作。
- 失败处理：若无法确定关键参数，不猜测上机；继续只读研究或报告不可行。

#### B1 执行结果（2026-12-25 19:48–19:50 +08，已完成）
- 只读依据：原始主 `boot.art` 头得基址 `0x70000000`、21 个组件；原始 `boot.oat` 头得 oat170/Arm64/features `a53,crc,-lse,-fp16,-dotprod`/`compiler-filter=speed`；原 `boot.oat` ELF 含 `.note.gnu.build-id` 与 `.gnu_debugdata`，无完整 DWARF，等价于生成 mini debug info 后 strip。
- 参考 AOSP/LineageOS 17.1 ART 与 Soong 源码（仅作只读参考，存放于 `work/p1_diag/aosp/`）：`dex2oat.cc`、`image_writer.cc`、`image_space.cc`、`compiler_options*`、`build/Android.oat.mk`、Soong `java/dexpreopt_bootjars.go`、`build/make/core/dex_preopt_libart.mk`。未执行任何下载的脚本或二进制。
- 确认必须同时传 `--oat-file=<暂存>/arm64/boot.oat` 与 `--image=<暂存>/arm64/boot.art`；ART 的 `ExpandMultiImageLocations` 按 21 个 `--dex-location` 的第 2..21 项基名生成 `boot-<stem>.art/.oat/.vdex`，首项为 `boot.art/.oat/.vdex`。vdex 默认与 oat 同目录；Soong 安装阶段把 vdex 移至 `framework/` 顶层，在 `arm64/` 留 `../boot*.vdex` 相对符号链接。
- `--oat-location` 在文件名输出分支不改变 OAT 头（oatdump 的 LOCATION 是打开路径）；真正嵌入 OAT DEX 元数据的是每个 `--dex-location`。小探针二进制中已看到逻辑路径 `/apex/com.android.runtime/javalib/core-oj.jar`、`.../core-libart.jar`，未嵌入暂存路径。最终安装时用 oatdump 打开安装路径核对。
- 设备 `/vendor/build.prop`：`dalvik.vm.isa.arm64.variant=generic`、`features=default`。源码映射 generic/default → `a53,crc,-lse,-fp16,-dotprod`，与原件一致。
- 设备唯一 dex2oat 为 `/apex/com.android.runtime/bin/dex2oat`（643412B，ELF32 ARM）；其 `lib/libart-compiler.so` 含 arm64 codegen，实测可生成 Arm64 oat/art。`--instruction-set=arm64 --instruction-set-variant=generic --instruction-set-features=default` 探针头 features bitmap=`0x3`，oatdump 读出预期 features。
- 小探针 `probe_smoke.sh`（仅 core-oj、core-libart；verify；-j2；输出 `probe_smoke/`）19:48:09→19:48:11，RC=0，2 秒。产出主 + 1 组件各 art/oat/vdex，命名与预期一致；主 `boot.vdex` SHA-256 `6fd1aa2b…814b46` 与原始 raw 主 vdex 逐字节相同；组件 `boot-core-libart.vdex` SHA-256 `d341a203…613241` 与原始 raw 同名 vdex 相同。OAT 为 oat170、Arm64、features 位图3，含 build-id 与 `.gnu_debugdata`。探针输出与日志已拉回 `work/boot_rebuild/probe_smoke/`。探针只证明工具链/参数/命名；不是可加载的完整镜像。
- 完整候选命令已固定于 `work/boot_rebuild/build_candidate.sh`（本地 SHA-256 `a496e0daa826029de403569c44e0ef150019cff1237f4c30fa55d7ad25f7b988`）：21 组 `--dex-file/--dex-location` 严格按原 `boot.oat` KVS 顺序；`--compiler-filter=speed --image-classes=/system/etc/preloaded-classes --dirty-image-objects=/system/etc/dirty-image-objects --generate-mini-debug-info --generate-build-id --image-format=uncompressed --base=0x70000000 --instruction-set=arm64 --instruction-set-variant=generic --instruction-set-features=default --android-root=/system --no-inline-from=core-oj.jar --abort-on-hard-verifier-error --avoid-storing-invocation`。为设备资源改为 `-j2 --runtime-arg -Xms64m --runtime-arg -Xmx512m`，只生成最终需要的 mini debug info（不生成/复制未剥离 oat 符号副本）。这些资源参数不改变目标 ABI、过滤器或输入。
- 输出布局：生成到 `new/candidate/arm64/boot*.{art,oat,vdex}`；成功且数量为21后，将21个真实 vdex 移至 `new/candidate/` 顶层，在 `new/candidate/arm64/` 建21个 `../boot*.vdex` 相对符号链接，与线上/原件安装布局一致。整个脚本只写 `/data/local/tmp/boot_rebuild_20261225/`。

### B2 生成候选
- 目标：用 `/apex/com.android.runtime/bin/dex2oat` 在 `/data/local/tmp/boot_rebuild_20261225/new/` 整套生成候选 boot image（含新的 boot-telephony-common）。
- 验收：生成主镜像 + 19 个组件，文件齐全；线上 `/system` 哈希未变；记录耗时、退出码、日志、资源/温度；候选大小合理。
- 失败处理：若失败/OOM/缺组件，清理或保留候选日志于暂存，线上系统不受影响；不得继续D。
- 说明：按21个 bootclasspath 输入，预期为1个主镜像 + 20个组件（其中新增 `boot-telephony-common`；此前“主+19组件”为缺件现状）。验收数量按主+20=21套（21 art + 21 oat + 21 vdex，arm64 内21个 vdex 符号链接）。
- 执行记录：待运行 `build_candidate.sh`；脚本内含前后状态、实时 dex2oat logcat、每5秒资源/温度/RSS采样、退出码与耗时、候选 SHA-256 和符号链接清单。

#### B2 执行结果（2026-12-25 19:51:50–19:53:39 +08，已完成）
- 设备暂存脚本 SHA-256 与本地一致（`a496e0da…7f7b988`）。启动 19:51:50，dex2oat 19:51:51→19:53:33，`rc=0`，耗时 **99 秒**；wrapper 完成 19:53:39。
- 设备产物：`/data/local/tmp/boot_rebuild_20261225/new/candidate/`。`RAW_COUNTS art=21 oat=21 vdex=21`；整理后 `FINAL_COUNTS top_vdex=21 arm64_symlinks=21`；`du -sk` = 107792 KB（约105 MB）。`new/logs/result.txt` = `RESULT=SUCCESS rc=0 elapsed=99s`。
- 设备 `dex2oat.stdout_stderr.txt` 0字节、logcat 仅3行分隔头（direct invocation未输出可捕获日志）；成功与结构证据来自退出码、产物及下述静态校验。`new_build.log` 与 `new/logs/*`（12项）已拉回 `work/boot_rebuild/candidate_20261225/`；整个候选（84个拉取项，含符号链接被拉成普通副本，共113,007,440字节）已保存PC；**设备目录/符号链接为安装布局权威**。
- 资源采样（`resource_samples.tsv`，19:51:51–19:53:08，末尾采样到 dex2oat 退出后）：MemAvailable 最低约 **1,273,536 kB**（约1.27 GB），MemFree最低约33 MB；SwapFree 约645–655 MB，未恶化；dex2oat VmHWM 峰值 **310,356 kB**（约310 MB），VmSwap=0；loadavg 约9.1–9.7（本机基线已约8–10，非空闲）。电池 temp raw 162→165（16.2→16.5°C）；xo_therm 20→21；tsens0 26→32°C（采样末段29–32）。无异常升温。注：首行采样在dex.pid尚未写入时占位符被dash printf折叠，仅首行少两列，后续行完整。
- 构建后设备状态：`boot_completed=1`，无 dex2oat/oatdump/logcat残留；`df -k /data` 可用约15.4 GB；探针 `diag_logctl status` = OFF；`probe_smoke.logcat.txt` 类过滤未捕获内容（不影响结论）。线上61项boot清单重算并按默认排序与备份基线 `cmp` 逐字节相同，`LIVE_UNCHANGED_OK`，清单SHA-256仍 `9095867a…536fea`；telephony jar仍 `06b17833…8229`；`/system` ro。
- 日志/候选文件位于 `work/boot_rebuild/candidate_20261225/logs/`：`pre_state.txt`、`post_state.txt`、`resource_samples.tsv`、`candidate_sha256.txt`、`candidate_symlinks.txt`、`candidate_ls.txt`、`candidate_du.txt`、`result.txt`。

## 阶段C：替换前验证门禁
### C1 静态校验
- 目标：验证候选文件结构、ELF/oat头可读、新 telephony 组件与 patched dex 绑定正确。
- 验收：`oatdump --oat-file=<候选>.oat --header-only` 可读；新 boot-telephony-common.oat 的 OatDexFile CRC32 = patched dex `0x2c1a1154`；各 oat/vdex/art 校验自洽；未改组件与原件对比有记录。
- 失败处理：任何静态校验失败不进入C2/D。

#### C1 执行结果（2026-12-25 20:00–20:12 +08，已通过）
- 输入 jar 只读拉取到 `work/boot_rebuild/jars_live/`（21个，含 `framework.jar` 的 classes.dex..classes4.dex 共4个 dex；其余各1个）。只用于本地读取元数据，不修改线上 jar。
- 本地校验器 `work/boot_rebuild/validate_candidate.py`（只读PC副本）最终运行：`CHECKS_RUN FAILURES=0`、`RESULT=PASS`，完整报告 `work/boot_rebuild/C1_local_validation.txt`。关键修正并实测确认：① ART `OatDexFile.dex_file_location_checksum_` 使用 zip entry 的 **CRC32**（原始GSI与候选均如此；dex header Adler32另核对存储值=计算值）；② `.art` 的 `section[11]`（ImageBitmap）位于 `image_size` 对齐后的文件尾，文件长度=bitmap尾；跨组件地址布局用各组件 `align_up(image_size,4096)` 连续排布；③ OAT运行期加载extent等于 ELF 所有 PT_LOAD 的 `align_up(vaddr+memsz,4096)` 最高端，允许超过磁盘文件大小（NOBITS `.bss` 与 `.dex` 零填充）；极小 OAT 可合法少于6个 PT_LOAD（空 `.text` 的 tcmiface 为4个、无 `.bss` 的 camera 为5个）。
- 21套逐一通过：`.art` magic `art\n074\0`、pointer_size=8；主ART `component_count=21`、`image_begin=0x70000000`、`reservation_size=0x065c3000`；组件 `component_count=0`、reservation=0。ART→OAT `oat_checksum` 全部相等。OAT magic `oat\n170\0`、ELF64 AArch64 DYN、isa枚举=2(Arm64)、features bitmap=3、ELF头可读含 `.note.gnu.build-id` 与 `.gnu_debugdata`（无完整DWARF，符合最终发布态）；主OAT KVS 精确为 `bootclasspath`（21项按原顺序）、`compiler-filter=speed`、`concurrent-copying=true`、`debuggable=false`、`native-debuggable=false`，无 `dex2oat-cmdline`；组件KVS为空（与原组件模式一致）。`.text` 可执行、`executable_offset` 与 `.text` 偏移自洽；`.rodata` vaddr/file offset均0x1000。
- OatDexFile 逐条与 live jar核对：location 全部正确且规范（如 `/system/framework/framework.jar!classes2.dex`）；dex_count与jar dex条目数一致（framework=4，其余20个=1）；每条 `location checksum == jar entry CRC32`。各 VDEX `vdex021.000`、dex_count及校验和数组与对应OAT记录完全一致。共解析24条 OatDexFile 记录（21组件，framework多dex另3条）。
- **telephony 证据链**：`telephony-common.jar` SHA-256 `06b17833…8a38229`（patched v3）→ classes.dex CRC32 `0x2c1a1154`、Adler32 `0xa7065da4` → 候选 `boot-telephony-common.oat` OatDexFile location `/system/framework/telephony-common.jar`、校验值 **`0x2c1a1154`**（旧未补丁dex的CRC `0x95980356` 不再出现）→ 该OAT头checksum **`0x0a8a6dc6`** → `boot-telephony-common.art` 的 `oat_checksum=0x0a8a6dc6` → VDEX checksum数组 `[0x2c1a1154]`。候选 telephony OAT checksum `0x0a8a6dc6` ≠ 旧未补丁组件OAT checksum `0x11757161`。
- 说明：候选 `boot-telephony-common.vdex` 大小 3,057,940B、dex_section `002\0`，内含 patched dex副本与 verifier deps；对应 OAT ELF 的 `.dex` NOBITS=3,057,940B，因此 telephony OAT 磁盘大小6,119,104B但运行期加载extent8,974,336B（全由PT_LOAD验证）。原因：ART 默认 `copy-dex-files=OnlyIfCompressed`（`CopyOption::kOnlyIfCompressed`），重建后的 patched jar 中 classes.dex 为压缩条目，所以编译器合法地将dex提取进VDEX；原始系统jar的dex是未压缩且对齐的，所以原先VDEX仅约2,889B。其余20套VDEX `000\0` 仅verifier deps。
- 地址空间：ART组件（按image_begin升序）从 `0x70000000` 到 `0x70fb0000` 无缝连续；OAT从 `0x70fb0000` 到 `0x765c3000` 无缝连续；最后OAT `boot-com.nxp.nfc.nq` 的 `oat_file_end=0x765c3000` 恰等于主ART发布reservation终点 `0x70000000+0x65c3000`。主镜像新SHA-256 `f66860e6ebd9f10d…`（完整见报告），boot.oat新SHA `f6f83c49e90e7867…`；候选每个文件SHA-256见 `candidate_sha256.txt` 与报告。
- 与原始备份对比：21/63候选文件与原件逐字节相同——20个未改jar对应的VDEX（`boot.vdex` 及除telephony外所有组件vdex）全部相同，且 `arm64/boot-tcmiface.oat` 相同（空`.text`）；其余 art/oat 因整体重排地址或内容变化而更新；telephony三件为新增。此结果同时交叉验证本机dex2oat与原始构建在未改输入上的确定性。
- 设备端 `device_c1_check.sh`（只读检查，输出于暂存 `new/logs/`，已拉回PC `candidate_20261225/logs/`）：对全部21个候选OAT执行 `/apex/com.android.runtime/bin/oatdump --header-only --oat-file=<候选暂存路径>`，**21/21 退出码0**（`c1_summary.txt`、`c1_device_oatdump.txt`）。telephony样本显示 oat170、Arm64、`a53,crc,-lse,-fp16,-dotprod`、CHECKSUM `0x0a8a6dc6`、SIZE 5,888,908。 oatdump LOCATION 是打开路径；内嵌逻辑位置由二进制解析确认。
- 设备候选布局：`find` 统计 regular=63、symlinks=21、另外仅2个目录；`stat` 63个常规文件全部 `0644 root:root`，21个符号链接均 `root:root` 且 `readlink -f`/`-f` 确认真实存在（全部 `../boot*.vdex` 相对目标）。`oatdump` 读头成功。暂存SELinux标签为 `u:object_r:shell_data_file:s0`（正常，因在/data/local/tmp；D安装到/system时必须恢复为system_file）。
- C1门禁结论：**通过**，允许进入C2。此项仅为静态/工具头验证，不等同于运行期已加载；下一步C2用候选做实际runtime加载/编译。

### C2 非破坏性加载/编译测试
- 目标：以候选 boot image 作为输入，让 dex2oat 编译一个无关小 APK 到暂存输出，确认 ART runtime 能加载候选。
- 验收：dex2oat 成功退出并产出 oat/vdex，无 `Could not create image space...boot-telephony-common.art`/`failed to create a runtime(512)`；线上 `/system` 仍未变。
- 失败处理：若仍失败，不替换；保留日志分析。

#### C2 执行结果（2026-12-25 20:13:33–20:14:13 +08，已通过）
- 测试脚本 `work/boot_rebuild/c2_probe.sh`（设备暂存副本）；输入为无关小应用 `/system/app/PacProcessor/PacProcessor.apk`（9,782B，不涉及电话补丁），输出仅写 `/data/local/tmp/boot_rebuild_20261225/c2_probe/`。命令核心：`/apex/com.android.runtime/bin/dex2oat --boot-image=/data/local/tmp/boot_rebuild_20261225/new/candidate/boot.art --dex-file=<APK> --dex-location=<APK> --oat-file=$OUT/PacProcessor.odex --oat-location=$OUT/PacProcessor.odex --compiler-filter=speed --instruction-set=arm64 --resolve-startup-const-strings=true --generate-mini-debug-info -j2`。
- 结果：**RC=0，ELAPSED=1s**；产物 `PacProcessor.odex` 30,568B SHA-256 `da4bd95e…0498`、`PacProcessor.vdex` 132B SHA-256 `a99f3a05…46de32`；`oatdump --header-only` 退出码0。`logcat_dex2oat.txt`：20:13:34.231 `dex2oat took 120.161ms (111.132ms cpu) (threads: 2) arena alloc=106KB java alloc=35KB native alloc=1008KB free=359KB`。stdout/stderr为空无错误。
- 新编应用 OAT 头（`PacProcessor.header.txt`）：oat170、Arm64、features `a53,crc,-lse,-fp16,-dotprod`、CHECKSUM `0x9d7b482b`、`compiler-filter=speed`、`concurrent-copying=true`、SIZE 9036；`dex2oat-cmdline` 明确记录 `--boot-image=…/new/candidate/boot.art`。其 KVS `bootclasspath-checksums = i;21/b5a9abde:d/cd332bb9:d/4e56f6d8`：首段 `i;21/b5a9abde` 与候选主 `boot.art` 的 `ImageHeader.image_checksum=0xb5a9abde`、组件数21精确一致（`:d/…` 为运行时从 APEX 追加的 conscrypt/updatable-media 两个非镜像 jar 的 dex校验，属正常尾项）；`bootclasspath` 列出21个镜像jar及上述2个追加jar。若 runtime 仍使用线上损坏镜像，则不可能得到该候选 checksum 或成功退出。因此证明候选被实际加载并用于 speed 编译，无 `Could not create image space` / `Could not create runtime` / `code512`。
- 测试后：线上61项清单重算仍 `LIVE_UNCHANGED_OK`、SHA-256 `9095867a…536fea`，`/system` ro；候选63文件重算 `CANDIDATE_UNCHANGED_OK`；无残留 dex2oat/oatdump。日志/产物拉回 `work/boot_rebuild/c2_result_20261225/`（`c2_probe/`5项 + `c2_probe.log`）。
- **C 门禁总体结论：C1 + C2 全部通过，满足写 `/system` 的前提，进入阶段D。**

## 阶段D：维护窗口替换与验收
- 前提：C1+C2全部通过，A备份完整。
- 目标：备份/移开旧产物后，将候选整套安装到 `/system/framework/arm64/` 与 top-level vdex，保持属主root:root、权限0644、label system_file、符号链接布局；sync、重启。
- 验收：正常启动 `sys.boot_completed=1`；关键进程稳定；后台 dexopt 或测试 `pm compile` 不再 code512；电话补丁仍生效；F/DocumentsUI正常；/system恢复ro；记录启动后日志与logd/转储变化。
- 失败处理：若不能正常启动或关键功能回归，立即用A备份恢复原镜像，重启回到当前可开机状态；保留现场日志。

#### D 设计（执行前，2026-12-25 20:16–20:18 +08）
- 写前实测：`boot_completed=1`；`/system` ro；`/system/framework` 与 `arm64` 均 `0755 root:root u:object_r:system_file:s0`；现有常规boot文件 `0644 root:root system_file`；vdex链接为 `lrw-r--r-- root:root system_file` 指向 `../boot*.vdex`。`/system` 可用约619MB，电池100% Full USB供电；无dex2oat/oatdump在跑；探针OFF。`/system/framework/arm64.new`、`/system/framework/arm64.pre_rebuild_20261225`、`/system/framework/boot-telephony-common.vdex` 均确认不存在（作为安全前置条件）。backup tar SHA重算仍 `9e700bea…ed681`，备份boot.art/ framework.oat hash与A一致。
- 安装脚本 `work/boot_rebuild/install_d.sh`：仅在上述三目标不存在、候选21+21+21链接齐全、备份hash正确、现有20个顶层vdex与候选逐字节相同时继续。先 `mount -o remount,rw /system`，在 `/system/framework/arm64.new/` 组装新树：复制候选21 art+21 oat（完整staging副本），创建21个 `../boot*.vdex` 相对链接，复制 patched telephony 对应的新顶层 vdex（原先不存在的唯一新增顶层文件）；显式 `0755/0644 root:root chcon system_file`（含 `-h` 链接）。逐文件 `cmp`、数量、权限/属主/标签验证后才交换目录：旧 `/system/framework/arm64` 同目录内改名保留为 `/system/framework/arm64.pre_rebuild_20261225`，新目录改名为 `/system/framework/arm64`；再次对生效树全量cmp/权限/标签/链接复验。任何交换后失败立即把新树移回、旧目录改名恢复、删除新增telephony顶层vdex并sync；交换前失败只清理本次新建的 `/system/framework/arm64.new` 与新增vdex，不动旧目录。成功后 `sync`、`mount -o remount,ro /system`并确认ro；不自动重启，先审阅安装清单再单独重启，保证有缓冲。
- 保留现有20个顶层vdex不改写，理由：C1已证明它们与候选逐文件SHA-256完全相同，仅业务上新增telephony顶层vdex；减少对在线系统文件的写入。全量替换语义由新 `arm64` 目录承载。

#### D 执行与验收结果（2026-12-25 20:19–20:47 +08）
**安装**
- 首次调用 `install_d.sh` 在预检主动退出（本地脚本把 `$SRC/boot.art` 误写为 `$CAN/boot.art`）；退出码非0，发生在 remount rw 之前。实测 `/system` 仍ro、三目标不存在、原boot.art/boot.oat哈希未变，确认零写入后修正为 `$SRC/boot.art`+`$SRC/boot.oat`。
- 修正版脚本本地/设备SHA-256 `3fa8dffa82a06a8bdb5c92acfb75f436eb6af9811bb70fa14eeea402e46d81b4`。20:19:24启动；预检确认staging 21+21+21、备份tar哈希、现有20顶层vdex逐字节等于候选。20:19:24 remount rw →组装 `arm64.new`（42文件+21链接）及顶层telephony vdex→全量cmp/权限/标签通过→目录交换→生效树再次cmp/权限/标签/链接通过→`sync`→remount ro。20:19:49输出 `RESULT=INSTALLED_PENDING_REBOOT`，`install_script_rc=0`。日志 `work/boot_rebuild/d_install_20261225/d_install.log`。
- 安装后独立复核：`/system/framework/arm64` regular=21art+21oat=42，links=21，`/system/framework/boot*.vdex`=21；当前63个候选文件（42 arm64 +21顶层vdex）与候选清单 **63/63 SHA-256相同**。42常规文件全部0644 root:root，目录0755、symlink及vdex标签 `u:object_r:system_file:s0`；旧原件 `/system/framework/arm64.pre_rebuild_20261225` 保留60项（40常规+20链接），其目录/标签不变。`/system` ro，可用约514MB（装前634MB。

**重启经过（重要观察项）**
- 20:20:41 `adb -P 5037 reboot` rc=0。此后约12分钟内我们的ADB（多轮重启5037/60254、另一个1.0.40版adb、重插USB）均看不到设备；Windows PnP持续有 `VID_12D1&PID_107D` 的ADB接口但无可用adbd。该阶段无法确认系统是否完成启动。
- 用户实体按键强制重启；之后由“搞机助手”启动的第三个ADB服务（先端口61123后随机40368）可见荣耀7A；`ro.boot.bootreason=reboot_by_key`，logcat首条约20:33:31，`sys.boot_completed=1`、`init.svc.adbd=running`、`su 0` uid0(ksu)可用。首次ADB重启长时间未恢复的原因未定位（可能涉及主机adbd/USB枚举或首次重启路径），第二次按键启动成功且稳定运行；若再发生，实体长按电源12–15秒重启已被证明可恢复。当前第三方软件退出后其adb daemon仍可能短时保留；默认5037不一定能看到设备，本次验收实际使用 `-P 40368`。

**D验收：启动/安装/核心进程**
- 20:41:34：uptime501.80s、`boot_completed=1`、`ro.boot.bootreason=reboot_by_key`、`init.svc.adbd=running`、SELinux Permissive、`/system` ro、`/data` rw、`su 0`可用。
- 关键进程均在：`logd`、`servicemanager`、`hwservicemanager`、`vndservicemanager`、`netd`、`zygote64(768)`、`zygote(769)`、`surfaceflinger`、`installd(969)`、`rild`×2、`system_server(1867)`、`com.android.systemui(2117)`、`webview_zygote`、`com.android.phone(2463,radio)`、`com.qualcomm.qcrilmsgtunnel`、`com.xiaomi.finddevice(3296,finddevice)`。
- 运行期zygote64 `/proc/768/maps`：42条boot*.art映射、83条boot*.oat映射、唯一`/system/framework/arm64/boot*.art`名称数=21；明确看到 `/system/framework/arm64/boot-telephony-common.art`（rw-p与r--p）和 `boot-telephony-common.oat`（r--p/r-xp等）被映射。证明新组件不是只拷到/system，而是被真实zygote加载。证据 `work/boot_rebuild/d_postboot_20261225/` 01–23号文件。

**D验收：dexopt恢复（根因B）**
- 20:43:22首份去重统计（`d_logcat_snapshot2.txt`，覆盖20:33:31–20:43:22，含后台批量）：`DexInv: --- BEGIN` **63**；`DexInv: --- END ... (success)` **62**；非success **0**；`dex2oat took` **62**；`Running dexopt`11。失败签名全为0：`failed to create a runtime`0、`Could not create image space`0、`boot-telephony-common.art`打不开0、`Failed dexopt`0、`code 512`0、异常退出码0。唯一像“dex2oat error”的两行是隐藏API访问警告里的字符串`syncErrorStringToInt`，不是编译失败。快照同刻主动查询无残留dex2oat；第63个BEGIN处于采样边界，最终快照已有更多成功took行。
- 20:42:03–20:42:05抓到正常后台`dex2oat`：arm64 `base.odex`(featured app)以`speed-profile -j4`运行；后续输出`DexInv: --- END '/system/app/Browser/Browser.apk'(success)`等，证明不是只启动成功而是真实编译产出。
- 20:43:48主动验收：`su 0 cmd package compile -m speed -f com.android.pacprocessor` 输出 **Success**、rc **0**、命令等待29s（排队在其他后台任务之后）。logcat 20:44:17：`PackageManager.DexOptimizer: Running dexopt (dexoptNeeded=3) on .../PacProcessor.apk pkg=com.android.pacprocessor isa=arm64 ... targetFilter=speed`；`installd: DexInv: --- BEGIN ...PacProcessor.apk`；`dex2oat took 93.206ms (93.076ms cpu) (threads:4)`；`DexInv: --- END ...PacProcessor.apk (success)`；PackageParser记录`PacProcessor.odex:21Kb`。`dumpsys package dexopt`中 `[com.android.pacprocessor] arm64: [status=speed] [reason=unknown] odex 21Kb`。证据 `08_pm_compile_pacprocessor.txt`。
- 20:50:01最终快照（缓冲区已轮转，保留约20:45后部分）：仍为0失败签名；抓到含大型`com.google.android.gms`在内更多成功，最新`DexInv END '/data/app/com.google.android.gms-E0Uj.../base.apk' (success)`于20:49:33；`dex2oat took`累计83行（含上述1次主动pm compile）。此时后台仍在运行大型`com.google.android.gms`编译任务：PID11139、State R、CPU约403%、VmRSS/VmHWM约551/563MB、VmSwap0，命令为正常arm64 `-Xbootclasspath:<21新bootclasspath>`、`--compiler-filter=speed -j4 --compilation-reason=bg-dexopt`，已运行数分钟且CPU时间持续增长，属于正常重负载大应用AOT，不是失败/卡死。最终资源：MemAvailable1,522,572kB、SwapFree667,332kB、loadavg<IP_REDACTED>、xo_therm27°C、tsens0 43°C、电池20.7°C/95% Charging；无OOM/温控异常。后台任务于20:55:40查询已全部结束（无活跃dex2oat，MemAvailable1,781,736kB/MemFree937,344kB/SwapFree758,480kB/loadavg8.40）。20:55:56收尾日志 `d_logcat_complete.txt`（10265行，覆盖至20:55:55）确认最后一条GMS base.apk于20:53:30.288 `(success)`，尾段仍无非success、无任何失败签名；`dex2oat took`保留50行因日志环轮转。已产生的成功记录、零失败签名与主动pm compile成功足以证明dexopt恢复。

**D验收：既有修复保持**
- F AppOps：`cmd appops get --user 0 com.xiaomi.finddevice READ_DEVICE_IDENTIFIERS` = `READ_DEVICE_IDENTIFIERS: allow; time=+11m20s731ms ago; rejectTime=+14h31m59s503ms ago`（time从本次开机开始、rejectTime是修前旧值）；`com.xiaomi.xmsf.ui.WarningActivity`仍启用(default enabled=0)；finddevice PID3296、com.xiaomi.xmsf PID3883、xmsfkeeper存活。整段启动日志WARN_INVALID_DEVICE_ID=0、WarningActivity=0、getDeviceId is empty=0、getDeviceId finally empty=0、CloudTelephonyManager=0、READ_DEVICE_IDENTIFIERS拒绝记录=0；无警告弹窗记录。证据`09_F_state.txt`与量化统计。
- DocumentsUI：`pm path com.android.documentsui`=`package:/system/priv-app/DocumentsUI/DocumentsUI.apk`，versionName10/versionCode29/minSdk28/targetSdk28，installed=true enabled(default=0)；`cmd package resolve-activity --brief OPEN_DOCUMENT + OPENABLE + */*`→`com.android.documentsui/.picker.PickActivity`；`GET_CONTENT */*`→同PickActivity priority100；APK SHA-256仍`e8c453cd…e962037`。证据`10_DocumentsUI_state.txt`。
- 电话补丁：`telephony-common.jar` SHA-256仍`06b17833…8a38229`（patched v3），新boot-OAT/Warning都基于同一CRC32`0x2c1a1154`；`gsm.sim.state=LOADED,LOADED`（仅状态，不记录号码/ICCID）；`com.android.phone` PID2463、`com.qualcomm.qcrilmsgtunnel`存活，`service check phone`=`Service phone: found`；crash buffer中`Process: com.android.phone`=0，整段日志无SubscriptionController致命崩溃。证据`11_telephony_state.txt`（其中嵌套引号导致两行grep计数为空，后续独立计数确认phone及finddevice FATAL均0；SIM状态/进程/service found有效）。未做付费通话/短信/流量测试，遵守此前预算；电话补丁持久性由jar哈希+新镜像校验链+进程与服务+无崩溃共同验证。
- 日志中另有`com.mi.health`的`FATAL EXCEPTION: main / IllegalStateException: Can't new instance: class d.d.a.H.o`共7条（PID多次变化），与phone/finddevice/boot image无关，属未处理的既有应用层异常/残余，本次不宣称全系统零崩溃。

**D验收：根因A仍独立存在**
- 20:45:33与20:45:39两次`top -H -b -n 1 -p 406`：logd共8线程，仅TID418 `logd.klogd`持续R态、%CPU≈**97.1%→96.9%**，累计CPU TIME+ **12:17.40→12:23.05**（5.65s/5.65s≈满核）；其余logd线程0%或writer累计约9.94s。uptime约12分半。对比P1基线uptime291s时klogd≈100%、累计4:15，现象一致，boot image重建未修复内核缺membarrier导致的JIT刷屏（符合预期）。
- 20:45:39首次dmesg快照9458行：`Jit thread pool[PID]: syscall` **236**次（全部283，389=0），另`do_ni_syscall ... callbacks suppressed`17行；JIT转储时间戳115.955835→770.164939s，跨度654.21s，平均约**0.361次/秒**。20:50:01最终快照9566行：JIT syscall **197**次（全283），suppressed12；因dmesg环形缓冲轮转，窗口172.221923→1028.889642s（856.67s），平均约**0.230次/秒**。仍持续刷屏，仅观测速率随窗口/负载变化，不声称已修复或永久减半。彻底解决A仍需内核回移membarrier或ART兼容补丁，另行评估。

**D阶段结论**：在首次ADB重启长时间无响应后由实体键重启成功；当前新boot image已实际加载、后台dexopt与主动pm compile成功且零code512、电话补丁/F/DocumentsUI保持、/system ro、旧原件完整保留；根因B修复验收通过。根因A仍存在，首次重启异常列入残余风险。

## 阶段E：收尾与记忆
- 目标：复测P1相关指标（logd.klogd、JIT转储速率、dexopt）、保存候选/备份哈希与验证证据、更新交接文档；清理仅非必要的临时文件，保留备份/日志。
- 验收：结果与限制写入交接；最终状态清楚；回滚路径可用。

#### E 执行记录（2026-12-25 20:47–20:55 +08，完成）
- 探针恢复：重启后init会拉起gated脚本，`diag_logctl status`显示mode OFF但hvprobe/lcdump service running（两进程仅待机sleep，flag不存在无采集）；已执行 `su 0 diag_logctl off` 恢复先前最终态：rc0、mode OFF、init.svc.hvprobe=stopped、init.svc.lcdump=stopped、无lcdump/hvprobe/hvsh进程、flag不存在。采集证据`17_probe_status.txt`/`20_probe_off_restored.txt`。
- 关键最终哈希再核对（20:47:02）：`/system/framework/arm64/boot.art` `f66860e6…3247d`；`boot-telephony-common.art` `81d9e970…4c324`；`boot-telephony-common.oat` `1804ba5b…b1f76`；`boot-telephony-common.vdex` `6316ca88…f2350`；`telephony-common.jar` `06b17833…8229`；DocumentsUI APK `e8c453cd…962037`；`/system` ro；旧目录仍在。
- 回滚路径：**方案1（最快，当前仍保留）** `/system/framework/arm64.pre_rebuild_20261225` 是本次原件完整目录；remount rw后把新`arm64`移走、旧目录改回`arm64`，删除本次新增`/system/framework/boot-telephony-common.vdex`，sync、remount ro、重启。**方案2（独立备份）** `/data/local/tmp/boot_rebuild_20261225/backup_current/`与PC `backups/boot_current_20261225/backup_current.tar`（SHA `9e700bea…ed681`）；恢复60项到原路径并删除新增telephony顶层vdex。恢复后原线上状态=原始boot.art `3f10ad52…b0a5f7`、boot.oat `85f96205…ee49`，且无telephony boot组件；不要单独删除现目录而未恢复旧目录。
- 产物/证据：计划本文件；本地校验器`validate_candidate.py`、报告`C1_local_validation.txt`；构建/安装/测试/C2脚本 `build_candidate.sh`、`install_d.sh`、`c2_probe.sh`、`device_c1_check.sh`；候选PC副本`work/boot_rebuild/candidate_20261225/`；C2证据`c2_result_20261225/`；D安装日志`d_install_20261225/`；启动后验收原始日志`d_postboot_20261225/`；设备端`/data/local/tmp/boot_rebuild_20261225/`保留原始备份、候选、脚本与日志。未删除任何原件/备份/镜像；未清理候选（约105MB）与日志，/data剩余约14.8GB不影响使用；如需释放空间仅可删非必要探针输出，不能删backup_current与候选除非确认不再回滚。
- 交接：追加至`历史对话与进度总交接.md`第32节；新增结果报告`logs/p1_boot_image_fix_result_20261225.md`。最终答复用中文，不写入IMEI/手机号/ICCID/密码等。
