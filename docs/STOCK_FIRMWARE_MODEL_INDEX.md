# 原厂 EMUI8 机型子包索引

## 中文版

> 本页只记录公开原厂固件包的**文件名、大小与校验值**，用于机型识别和多机型 profile 制作。  
> 不包含原厂固件本体、用户数据、IMEI、序列号或任何设备隐私。

来源索引：

**https://www.androidfirmwarefile.com/firmware/honor-7a-aum/**

原始外层包：

```text
Atomu-AL00B 8.0.0.204(C00)_Firmware_8.0.0_r1_EMUI8.0_05014YRQ(1).zip
大小：6,933.6 MiB
MD5：4223c5eac95ccc622eebd4b8c10a56e3
解压密码：UPtools
```

外层包为 WinZip AES 加密，密码是 `UPtools`（U、P 大写，tools 小写）。  
外层解出的内层 ZIP 未加密，解压后得到多个 AUM 系列的 dload 子包。

### dload 子包校验

| 子包 | 大小（字节） | SHA-256 |
|---|---:|---|
| `update_sd.zip` | 1,756,121,771 | `4e8cb2088baffe5b0bb6f4bb108c4fe8632e2c42ad179cff755b73cb59d18241` |
| `AUM-AL00A_all_cn/update_sd_AUM-AL00A_all_cn.zip` | 733,982,639 | `c7df2a9acdab40106fe0284e59784000439ed5f365a61eebbb0ba140be812f9f` |
| `AUM-AL20B_all_cn/update_sd_AUM-AL20B_all_cn.zip` | 939,259,822 | `e3a02675227582968c3bbaa06b3fd121aeb0ca642a118c9399e44ed79ca12abf` |
| `AUM-AL30B_all_cn/update_sd_AUM-AL30B_all_cn.zip` | 939,242,871 | `9a582032cabc9ff895adf0631b15f2b53824a8e3bbfee4ee54d643d004870886` |
| `AUM-TL00A_cmccco_cn/update_sd_AUM-TL00A_cmccco_cn.zip` | 751,642,750 | `8f76e2e76ef7361089cfcd4d852c73ebf1c18154f63ac6ccafe595f0cebde22a` |
| `AUM-TL20B_cmccco_cn/update_sd_AUM-TL20B_cmccco_cn.zip` | 1,074,403,470 | `7bddd615a50bae8b754a84dbbec9b9f9140026669f00d3ca5fb74e54dabe0886` |
| `AUM-TL30B_cmccco_cn/update_sd_AUM-TL30B_cmccco_cn.zip` | 1,074,408,497 | `c786ff8ebec854956d5ece913cd48eb7261435aa07497101857564297a3ab37d` |

### 用途

```text
识别 AUM-AL00 / AL20 / AL30 / TL00 / TL20 / TL30 原厂子包
为多机型刷机包生成 profile
区分国行 all_cn 与移动定制 cmccco_cn
核对原厂包完整性
```

### 红线

```text
不要把不同机型 vendor/cust/oeminfo/modemst/persist 混刷。
不要把原厂完整固件直接刷到当前自定义 p41 + GSI 系统上当回滚。
本页只用于只读研究与 profile 制作。
```

---

## English Version

This page records only public stock firmware package **filenames, sizes, and checksums**, for model identification and multi-model profile creation.  
It does not include firmware binaries, user data, IMEI, serial numbers, or device privacy.

Source index:

**https://www.androidfirmwarefile.com/firmware/honor-7a-aum/**

Outer archive:

```text
Atomu-AL00B 8.0.0.204(C00)_Firmware_8.0.0_r1_EMUI8.0_05014YRQ(1).zip
Size: 6,933.6 MiB
MD5: 4223c5eac95ccc622eebd4b8c10a56e3
Extraction password: UPtools
```

The outer archive is WinZip AES encrypted. Password: `UPtools` (uppercase U and P, lowercase tools).  
The inner ZIP extracted from it is unencrypted and contains several AUM dload subpackages.

### dload subpackage checksums

| Subpackage | Size (bytes) | SHA-256 |
|---|---:|---|
| `update_sd.zip` | 1,756,121,771 | `4e8cb2088baffe5b0bb6f4bb108c4fe8632e2c42ad179cff755b73cb59d18241` |
| `AUM-AL00A_all_cn/update_sd_AUM-AL00A_all_cn.zip` | 733,982,639 | `c7df2a9acdab40106fe0284e59784000439ed5f365a61eebbb0ba140be812f9f` |
| `AUM-AL20B_all_cn/update_sd_AUM-AL20B_all_cn.zip` | 939,259,822 | `e3a02675227582968c3bbaa06b3fd121aeb0ca642a118c9399e44ed79ca12abf` |
| `AUM-AL30B_all_cn/update_sd_AUM-AL30B_all_cn.zip` | 939,242,871 | `9a582032cabc9ff895adf0631b15f2b53824a8e3bbfee4ee54d643d004870886` |
| `AUM-TL00A_cmccco_cn/update_sd_AUM-TL00A_cmccco_cn.zip` | 751,642,750 | `8f76e2e76ef7361089cfcd4d852c73ebf1c18154f63ac6ccafe595f0cebde22a` |
| `AUM-TL20B_cmccco_cn/update_sd_AUM-TL20B_cmccco_cn.zip` | 1,074,403,470 | `7bddd615a50bae8b754a84dbbec9b9f9140026669f00d3ca5fb74e54dabe0886` |
| `AUM-TL30B_cmccco_cn/update_sd_AUM-TL30B_cmccco_cn.zip` | 1,074,408,497 | `c786ff8ebec854956d5ece913cd48eb7261435aa07497101857564297a3ab37d` |

### Use

```text
Identify AUM-AL00 / AL20 / AL30 / TL00 / TL20 / TL30 stock subpackages
Generate multi-model flashing profiles
Distinguish all_cn from cmccco_cn carrier variants
Verify stock package integrity
```

### Red lines

```text
Do not mix vendor/cust/oeminfo/modemst/persist between models.
Do not flash stock firmware over the current custom p41 + GSI setup as a "rollback".
This page is for read-only research and profile generation only.
```
