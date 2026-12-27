#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""荣耀 7A (AUM-AL00) p41 kernel 分区镜像打包器。

策略（最保守）：
  原厂 p41 = [2048B ANDROID! 头][gzip 内核流 12,438,922B][142 个 QCDT DTB + ,mds ...]
             [kernel_size 之后的尾部区域(含填充)]，整分区 56 MiB (58,720,256 B)。
  新镜像 = 原厂头（仅改 offset 8 的 kernel_size）+ 新 Image.gz + 原厂 gz 之后的
           全部字节（DTB 区等，逐字节不动）+ 尾部区域（仅裁掉末尾全 0 填充，再补 0 补齐到 56 MiB）。

用法:
  python3 pack_p41_7a.py <kernel_p41_orig.img> <Image.gz> <out.img>
"""
import hashlib
import struct
import sys
import zlib

PAGE = 2048
PART_SIZE = 58720256  # 56 MiB
# kernel_addr=0x80008000 / ramdisk_addr=0x82000000，解压后 Image 必须落在两者之间
KERNEL_DECOMP_LIMIT = 0x82000000 - 0x80008000  # 33,521,664 bytes
STOCK_DECOMP = 31299072


def gunzip_info(data):
    """返回 (consumed, decompressed_size)；要求恰好一个完整 gzip 成员。"""
    d = zlib.decompressobj(16 + zlib.MAX_WBITS)
    try:
        out = d.decompress(data)
    except zlib.error as e:
        raise SystemExit("gzip 解压失败: %s" % e)
    if not d.eof:
        raise SystemExit("gzip 流不完整（未到 EOF）")
    consumed = len(data) - len(d.unused_data)
    return consumed, len(out)


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    stock_path, gz_path, out_path = sys.argv[1:4]

    stock = open(stock_path, "rb").read()
    if len(stock) != PART_SIZE:
        raise SystemExit("原厂 p41 大小异常: %d（期望 %d）" % (len(stock), PART_SIZE))
    if stock[:8] != b"ANDROID!":
        raise SystemExit("原厂镜像缺少 ANDROID! 魔数")

    old_ks = struct.unpack_from("<I", stock, 8)[0]
    page = struct.unpack_from("<I", stock, 36)[0]
    if page != PAGE:
        raise SystemExit("page_size=%d（期望 %d）" % (page, PAGE))
    if PAGE + old_ks > len(stock):
        raise SystemExit("原厂 kernel_size 越界: %d" % old_ks)

    old_gz_len, old_decomp = gunzip_info(stock[PAGE:PAGE + old_ks])
    dtb_blob = stock[PAGE + old_gz_len:PAGE + old_ks]
    if dtb_blob[:4] != b"\xd0\x0d\xfe\xed":
        raise SystemExit("原厂 gz 之后不是 DTB（前 4 字节 %s）" % dtb_blob[:4].hex())
    # kernel_size 之后的尾部：末尾多为 0 填充，裁掉尾部 0；非 0 内容原样保留
    post_ks = stock[PAGE + old_ks:]
    post_ks_trim = post_ks.rstrip(b"\x00")
    print("[orig] size=%d old_kernel_size=%d gz=%d decomp=%d dtb_blob=%d post_ks=%d (trim -> %d)"
          % (len(stock), old_ks, old_gz_len, old_decomp, len(dtb_blob), len(post_ks), len(post_ks_trim)))

    gz = open(gz_path, "rb").read()
    gz_len, new_decomp = gunzip_info(gz)
    if gz_len != len(gz):
        raise SystemExit("Image.gz 末尾有多余字节: %d" % (len(gz) - gz_len))
    print("[new ] gz=%d decomp=%d (原厂 %d, 增量 %+d)"
          % (len(gz), new_decomp, old_decomp, new_decomp - old_decomp))
    if new_decomp > KERNEL_DECOMP_LIMIT:
        raise SystemExit("解压后 %d 超过 kernel_addr/ramdisk_addr 间隙 %d，会早期启动崩溃"
                         % (new_decomp, KERNEL_DECOMP_LIMIT))
    if new_decomp > STOCK_DECOMP + 1_500_000:
        print("[WARN] 解压后比原厂大 %d B，接近 0x82000000 上限，留意启动稳定性"
              % (new_decomp - STOCK_DECOMP))

    new_ks = len(gz) + len(dtb_blob)
    header = bytearray(stock[:PAGE])
    struct.pack_into("<I", header, 8, new_ks)

    core = bytes(header) + gz + dtb_blob + post_ks_trim
    if len(core) > PART_SIZE:
        raise SystemExit("新镜像 %d 超过分区 %d（超出 %d）" % (len(core), PART_SIZE, len(core) - PART_SIZE))
    pad = PART_SIZE - len(core)
    out = core + b"\x00" * pad

    # 回读自检
    if struct.unpack_from("<I", out, 8)[0] != new_ks:
        raise SystemExit("自检失败: kernel_size")
    if out[PAGE:PAGE + len(gz)] != gz:
        raise SystemExit("自检失败: gz")
    if out[PAGE + len(gz):PAGE + new_ks] != dtb_blob:
        raise SystemExit("自检失败: dtb blob")
    _, chk_decomp = gunzip_info(out[PAGE:PAGE + new_ks])
    if chk_decomp != new_decomp:
        raise SystemExit("自检失败: 解压尺寸")
    if out[:8] != stock[:8] or out[48:PAGE] != stock[48:PAGE]:
        raise SystemExit("自检失败: 头部字段被意外修改")

    with open(out_path, "wb") as f:
        f.write(out)
    print("[out ] %s" % out_path)
    print("       size=%d kernel_size=%d gz=%d decomp=%d pad_zero=%d"
          % (len(out), new_ks, len(gz), new_decomp, pad))
    print("       sha256=%s" % hashlib.sha256(out).hexdigest())


if __name__ == "__main__":
    main()
