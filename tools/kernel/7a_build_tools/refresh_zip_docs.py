#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把工作区最新的文档/README 增量写进已打好的工具包（ZIP 允许同名条目，取最后一个）。
用法: python3 kernel-build/7a/tools/refresh_zip_docs.py
"""
import os
import zipfile
import hashlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
ZIP = os.path.join(ROOT, "荣耀7A_内核Root工具包_2026-12-18.zip")
PREFIX = "荣耀7A_内核Root工具包"

# (工作区相对路径, 包内 arcname)
PAIRS = [
    ("交接文档_M4暂停_2026-12-18.md", PREFIX + "/docs/交接文档_M4暂停_2026-12-18.md"),
    ("交接文档_荣耀7A_内核Root.md", PREFIX + "/docs/交接文档_荣耀7A_内核Root.md"),
    ("计划_M4_方案评估_2026-12-18.md", PREFIX + "/docs/计划_M4_方案评估_2026-12-18.md"),
]

# README 从打包脚本里同步生成（脚本内嵌 README 常量）
def readme_text():
    import importlib.util
    spec = importlib.util.spec_from_file_location("pk", os.path.join(ROOT, "kernel-build/7a/tools/pack_toolkit.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.README.encode("utf-8")

def main():
    if not os.path.exists(ZIP):
        print("[!] zip 不存在:", ZIP)
        return 1
    with zipfile.ZipFile(ZIP, "a", compression=zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as zf:
        zf.writestr(PREFIX + "/README_工具包.txt", readme_text())
        print("[OK] 更新 README_工具包.txt")
        for rel, arc in PAIRS:
            p = os.path.join(ROOT, rel)
            if os.path.isfile(p):
                zf.write(p, arc, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
                print("[OK] 更新", arc)
            else:
                print("[!] 缺少", rel)
    print("[i] 重新计算 SHA256 ...")
    h = hashlib.sha256()
    with open(ZIP, "rb") as f:
        while True:
            b = f.read(4 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    print("SHA256:", h.hexdigest())
    print("SIZE:", os.path.getsize(ZIP))
    print("REFRESH_DONE")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
