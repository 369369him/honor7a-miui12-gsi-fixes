#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M3: 为 3.18 内核 + BakaSU rc3 接入 SUSFS v2.4.0 接口的 P0 兼容层。

P0 四项：sus_path / sus_kstat / spoof_uname / hide ksu&susfs symbols
其余 v2.x 功能不启用（Kconfig 子项 n，dispatch 中对应分支不编译）。

用法: python3 m3_susfs_p0.py [KSRC]   (默认 $KSRC 或 ~/kernsrc；KernelSU 在 KSRC/KernelSU)
幂等：每个补丁用 marker 判断，已打过则跳过；锚点必须命中 1 次。
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
V2SRC = os.path.abspath(os.path.join(HERE, "..", "..", "v2_src", "susfs"))
KSRC = os.path.abspath(
    sys.argv[1] if len(sys.argv) > 1
    else os.environ.get("KSRC") or os.path.expanduser("~/kernsrc")
)
KSU = os.path.join(KSRC, "KernelSU")

results = []


def report(ok, msg):
    print(("  [OK]   " if ok else "  [FAIL] ") + msg)
    results.append(ok)


def patch(rel, old, new, marker=None, base=KSRC):
    """幂等：若 new 已存在则跳过；否则要求 old 精确命中 1 次再替换。"""
    p = os.path.join(base, rel)
    try:
        s = open(p, encoding="utf-8", errors="replace").read()
    except OSError as e:
        report(False, "%s: 打不开 (%s)" % (rel, e))
        return
    if new in s:
        report(True, "%s: 已打补丁，跳过" % rel)
        return
    n = s.count(old)
    if n != 1:
        report(False, "%s: 锚点命中 %d 次（期望 1）: %r" % (rel, n, old[:70]))
        return
    s = s.replace(old, new, 1)
    open(p, "w", encoding="utf-8").write(s)
    report(True, "%s: 已打补丁" % rel)


def copy_file(src, dst_rel, base=KSRC):
    dst = os.path.join(base, dst_rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    report(True, "复制 %s -> %s" % (os.path.basename(src), dst_rel))


print("== KSRC = %s" % KSRC)
print("== V2SRC = %s" % V2SRC)
print()

print("== 1. 复制 susfs 源码到内核树")
copy_file(os.path.join(V2SRC, "include/linux/susfs.h"), "include/linux/susfs.h")
copy_file(os.path.join(V2SRC, "include/linux/susfs_def.h"), "include/linux/susfs_def.h")
copy_file(os.path.join(V2SRC, "fs/susfs.c"), "fs/susfs.c")
print()

print("== 2. 内核钩子补丁")

# 2.1 fs/Makefile
patch("fs/Makefile",
      "\t\tstack.o fs_struct.o statfs.o fs_pin.o\n",
      "\t\tstack.o fs_struct.o statfs.o fs_pin.o\n\nobj-$(CONFIG_KSU_SUSFS) += susfs.o\n",
      "obj-$(CONFIG_KSU_SUSFS) += susfs.o")

# 2.2 fs/namei.c —— sus_path 隐藏（walk_component）
patch("fs/namei.c",
      "#include <asm/uaccess.h>\n\n#include \"internal.h\"\n",
      "#include <asm/uaccess.h>\n"
      "#ifdef CONFIG_KSU_SUSFS\n"
      "#include <linux/susfs_def.h>\n"
      "#endif\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "extern bool susfs_is_inode_sus_path(struct inode *inode);\n"
      "#endif\n"
      "\n#include \"internal.h\"\n",
      "susfs_is_inode_sus_path")
patch("fs/namei.c",
      "\terr = -ENOENT;\n"
      "\tif (!inode || d_is_negative(path->dentry))\n"
      "\t\tgoto out_path_put;\n"
      "\n"
      "\tif (should_follow_link(path->dentry, follow)) {\n",
      "\terr = -ENOENT;\n"
      "\tif (!inode || d_is_negative(path->dentry))\n"
      "\t\tgoto out_path_put;\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tif (susfs_is_inode_sus_path(inode)) {\n"
      "\t\terr = -ENOENT;\n"
      "\t\tgoto out_path_put;\n"
      "\t}\n"
      "#endif\n"
      "\n"
      "\tif (should_follow_link(path->dentry, follow)) {\n",
      "susfs_is_inode_sus_path(inode)")

# 2.3 fs/stat.c —— sus_kstat 伪造（vfs_getattr_nosec）
patch("fs/stat.c",
      "#include <asm/uaccess.h>\n#include <asm/unistd.h>\n\nvoid generic_fillattr(struct inode *inode, struct kstat *stat)\n",
      "#include <asm/uaccess.h>\n#include <asm/unistd.h>\n"
      "#ifdef CONFIG_KSU_SUSFS\n"
      "#include <linux/susfs_def.h>\n"
      "#endif\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT\n"
      "extern void susfs_sus_kstat_spoof_inode(struct inode *inode, struct kstat *stat);\n"
      "#endif\n"
      "\nvoid generic_fillattr(struct inode *inode, struct kstat *stat)\n",
      "susfs_sus_kstat_spoof_inode")
patch("fs/stat.c",
      "int vfs_getattr_nosec(struct path *path, struct kstat *stat)\n"
      "{\n"
      "\tstruct inode *inode = path->dentry->d_inode;\n"
      "\n"
      "\tif (inode->i_op->getattr)\n"
      "\t\treturn inode->i_op->getattr(path->mnt, path->dentry, stat);\n"
      "\n"
      "\tgeneric_fillattr(inode, stat);\n"
      "\treturn 0;\n"
      "}\n",
      "int vfs_getattr_nosec(struct path *path, struct kstat *stat)\n"
      "{\n"
      "\tstruct inode *inode = path->dentry->d_inode;\n"
      "\tint ret;\n"
      "\n"
      "\tif (inode->i_op->getattr)\n"
      "\t\tret = inode->i_op->getattr(path->mnt, path->dentry, stat);\n"
      "\telse {\n"
      "\t\tgeneric_fillattr(inode, stat);\n"
      "\t\tret = 0;\n"
      "\t}\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT\n"
      "\tif (!ret && susfs_is_current_app_uid())\n"
      "\t\tsusfs_sus_kstat_spoof_inode(inode, stat);\n"
      "#endif\n"
      "\treturn ret;\n"
      "}\n",
      "susfs_sus_kstat_spoof_inode(inode, stat)")

# 2.4 fs/readdir.c —— getdents/getdents64 隐藏 sus_path 项
READDIR_HELPER = (
    "#ifdef CONFIG_KSU_SUSFS\n"
    "#include <linux/susfs_def.h>\n"
    "#endif\n"
    "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
    "extern bool susfs_is_inode_sus_path(struct inode *inode);\n"
    "static inline bool susfs_skip_dirent(struct super_block *sb, u64 ino)\n"
    "{\n"
    "\tstruct inode *inode;\n"
    "\tbool skip;\n"
    "\n"
    "\tif (!sb)\n"
    "\t\treturn false;\n"
    "\tinode = ilookup(sb, ino);\n"
    "\tif (!inode)\n"
    "\t\treturn false;\n"
    "\tskip = susfs_is_inode_sus_path(inode);\n"
    "\tiput(inode);\n"
    "\treturn skip;\n"
    "}\n"
    "#endif\n"
)
patch("fs/readdir.c",
      "#include <asm/uaccess.h>\n\nint iterate_dir(struct file *file, struct dir_context *ctx)\n",
      "#include <asm/uaccess.h>\n" + READDIR_HELPER + "\nint iterate_dir(struct file *file, struct dir_context *ctx)\n",
      "susfs_skip_dirent")
patch("fs/readdir.c",
      "struct getdents_callback {\n"
      "\tstruct dir_context ctx;\n"
      "\tstruct linux_dirent __user * current_dir;\n"
      "\tstruct linux_dirent __user * previous;\n"
      "\tint count;\n"
      "\tint error;\n"
      "};\n",
      "struct getdents_callback {\n"
      "\tstruct dir_context ctx;\n"
      "\tstruct linux_dirent __user * current_dir;\n"
      "\tstruct linux_dirent __user * previous;\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tstruct super_block *sb;\n"
      "#endif\n"
      "\tint count;\n"
      "\tint error;\n"
      "};\n",
      "susfs_skip_dirent")
patch("fs/readdir.c",
      "\tint reclen = ALIGN(offsetof(struct linux_dirent, d_name) + namlen + 2,\n"
      "\t\tsizeof(long));\n"
      "\n"
      "\tbuf->error = -EINVAL;\t/* only used if we fail.. */\n",
      "\tint reclen = ALIGN(offsetof(struct linux_dirent, d_name) + namlen + 2,\n"
      "\t\tsizeof(long));\n"
      "\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tif (buf->sb && susfs_skip_dirent(buf->sb, ino))\n"
      "\t\treturn 0;\n"
      "#endif\n"
      "\tbuf->error = -EINVAL;\t/* only used if we fail.. */\n",
      "susfs_skip_dirent(buf->sb, ino)")
patch("fs/readdir.c",
      "\tf = fdget(fd);\n"
      "\tif (!f.file)\n"
      "\t\treturn -EBADF;\n"
      "\n"
      "\terror = iterate_dir(f.file, &buf.ctx);\n"
      "\tif (error >= 0)\n"
      "\t\terror = buf.error;\n"
      "\tlastdirent = buf.previous;\n"
      "\tif (lastdirent) {\n"
      "\t\tif (put_user(buf.ctx.pos, &lastdirent->d_off))\n",
      "\tf = fdget(fd);\n"
      "\tif (!f.file)\n"
      "\t\treturn -EBADF;\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tbuf.sb = file_inode(f.file)->i_sb;\n"
      "#endif\n"
      "\n"
      "\terror = iterate_dir(f.file, &buf.ctx);\n"
      "\tif (error >= 0)\n"
      "\t\terror = buf.error;\n"
      "\tlastdirent = buf.previous;\n"
      "\tif (lastdirent) {\n"
      "\t\tif (put_user(buf.ctx.pos, &lastdirent->d_off))\n",
      "buf.sb = file_inode(f.file)->i_sb;")
patch("fs/readdir.c",
      "struct getdents_callback64 {\n"
      "\tstruct dir_context ctx;\n"
      "\tstruct linux_dirent64 __user * current_dir;\n"
      "\tstruct linux_dirent64 __user * previous;\n"
      "\tint count;\n"
      "\tint error;\n"
      "};\n",
      "struct getdents_callback64 {\n"
      "\tstruct dir_context ctx;\n"
      "\tstruct linux_dirent64 __user * current_dir;\n"
      "\tstruct linux_dirent64 __user * previous;\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tstruct super_block *sb;\n"
      "#endif\n"
      "\tint count;\n"
      "\tint error;\n"
      "};\n",
      "struct getdents_callback64")
patch("fs/readdir.c",
      "\tint reclen = ALIGN(offsetof(struct linux_dirent64, d_name) + namlen + 1,\n"
      "\t\tsizeof(u64));\n"
      "\n"
      "\tbuf->error = -EINVAL;\t/* only used if we fail.. */\n",
      "\tint reclen = ALIGN(offsetof(struct linux_dirent64, d_name) + namlen + 1,\n"
      "\t\tsizeof(u64));\n"
      "\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tif (buf->sb && susfs_skip_dirent(buf->sb, ino))\n"
      "\t\treturn 0;\n"
      "#endif\n"
      "\tbuf->error = -EINVAL;\t/* only used if we fail.. */\n",
      "filldir64")
patch("fs/readdir.c",
      "\tf = fdget(fd);\n"
      "\tif (!f.file)\n"
      "\t\treturn -EBADF;\n"
      "\n"
      "\terror = iterate_dir(f.file, &buf.ctx);\n"
      "\tif (error >= 0)\n"
      "\t\terror = buf.error;\n"
      "\tlastdirent = buf.previous;\n"
      "\tif (lastdirent) {\n"
      "\t\ttypeof(lastdirent->d_off) d_off = buf.ctx.pos;\n"
      "\t\tif (__put_user(d_off, &lastdirent->d_off))\n",
      "\tf = fdget(fd);\n"
      "\tif (!f.file)\n"
      "\t\treturn -EBADF;\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tbuf.sb = file_inode(f.file)->i_sb;\n"
      "#endif\n"
      "\n"
      "\terror = iterate_dir(f.file, &buf.ctx);\n"
      "\tif (error >= 0)\n"
      "\t\terror = buf.error;\n"
      "\tlastdirent = buf.previous;\n"
      "\tif (lastdirent) {\n"
      "\t\ttypeof(lastdirent->d_off) d_off = buf.ctx.pos;\n"
      "\t\tif (__put_user(d_off, &lastdirent->d_off))\n",
      "getdents64")

# 2.5 fs/compat.c —— 32 位进程 getdents
patch("fs/compat.c",
      "#include <asm/uaccess.h>\n",
      "#include <asm/uaccess.h>\n" + READDIR_HELPER,
      "susfs_skip_dirent")
patch("fs/compat.c",
      "struct compat_getdents_callback {\n"
      "\tstruct dir_context ctx;\n"
      "\tstruct compat_linux_dirent __user *current_dir;\n"
      "\tstruct compat_linux_dirent __user *previous;\n"
      "\tint count;\n"
      "\tint error;\n"
      "};\n",
      "struct compat_getdents_callback {\n"
      "\tstruct dir_context ctx;\n"
      "\tstruct compat_linux_dirent __user *current_dir;\n"
      "\tstruct compat_linux_dirent __user *previous;\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tstruct super_block *sb;\n"
      "#endif\n"
      "\tint count;\n"
      "\tint error;\n"
      "};\n",
      "compat_getdents_callback")
patch("fs/compat.c",
      "\tint reclen = ALIGN(offsetof(struct compat_linux_dirent, d_name) +\n"
      "\t\tnamlen + 2, sizeof(compat_long_t));\n"
      "\n"
      "\tbuf->error = -EINVAL;\t/* only used if we fail.. */\n",
      "\tint reclen = ALIGN(offsetof(struct compat_linux_dirent, d_name) +\n"
      "\t\tnamlen + 2, sizeof(compat_long_t));\n"
      "\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tif (buf->sb && susfs_skip_dirent(buf->sb, ino))\n"
      "\t\treturn 0;\n"
      "#endif\n"
      "\tbuf->error = -EINVAL;\t/* only used if we fail.. */\n",
      "compat_filldir")
patch("fs/compat.c",
      "\tf = fdget(fd);\n"
      "\tif (!f.file)\n"
      "\t\treturn -EBADF;\n"
      "\n"
      "\terror = iterate_dir(f.file, &buf.ctx);\n"
      "\tif (error >= 0)\n"
      "\t\terror = buf.error;\n"
      "\tlastdirent = buf.previous;\n"
      "\tif (lastdirent) {\n"
      "\t\tif (put_user(buf.ctx.pos, &lastdirent->d_off))\n",
      "\tf = fdget(fd);\n"
      "\tif (!f.file)\n"
      "\t\treturn -EBADF;\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tbuf.sb = file_inode(f.file)->i_sb;\n"
      "#endif\n"
      "\n"
      "\terror = iterate_dir(f.file, &buf.ctx);\n"
      "\tif (error >= 0)\n"
      "\t\terror = buf.error;\n"
      "\tlastdirent = buf.previous;\n"
      "\tif (lastdirent) {\n"
      "\t\tif (put_user(buf.ctx.pos, &lastdirent->d_off))\n",
      "compat_getdents")
patch("fs/compat.c",
      "struct compat_getdents_callback64 {\n"
      "\tstruct dir_context ctx;\n"
      "\tstruct linux_dirent64 __user *current_dir;\n"
      "\tstruct linux_dirent64 __user *previous;\n"
      "\tint count;\n"
      "\tint error;\n"
      "};\n",
      "struct compat_getdents_callback64 {\n"
      "\tstruct dir_context ctx;\n"
      "\tstruct linux_dirent64 __user *current_dir;\n"
      "\tstruct linux_dirent64 __user *previous;\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tstruct super_block *sb;\n"
      "#endif\n"
      "\tint count;\n"
      "\tint error;\n"
      "};\n",
      "compat_getdents_callback64")
patch("fs/compat.c",
      "\tint reclen = ALIGN(offsetof(struct linux_dirent64, d_name) + namlen + 1,\n"
      "\t\tsizeof(u64));\n"
      "\tu64 off;\n"
      "\n"
      "\tbuf->error = -EINVAL;\t/* only used if we fail.. */\n",
      "\tint reclen = ALIGN(offsetof(struct linux_dirent64, d_name) + namlen + 1,\n"
      "\t\tsizeof(u64));\n"
      "\tu64 off;\n"
      "\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tif (buf->sb && susfs_skip_dirent(buf->sb, ino))\n"
      "\t\treturn 0;\n"
      "#endif\n"
      "\tbuf->error = -EINVAL;\t/* only used if we fail.. */\n",
      "compat_filldir64")
patch("fs/compat.c",
      "\tf = fdget(fd);\n"
      "\tif (!f.file)\n"
      "\t\treturn -EBADF;\n"
      "\n"
      "\terror = iterate_dir(f.file, &buf.ctx);\n"
      "\tif (error >= 0)\n"
      "\t\terror = buf.error;\n"
      "\tlastdirent = buf.previous;\n"
      "\tif (lastdirent) {\n"
      "\t\ttypeof(lastdirent->d_off) d_off = buf.ctx.pos;\n"
      "\t\tif (__put_user_unaligned(d_off, &lastdirent->d_off))\n",
      "\tf = fdget(fd);\n"
      "\tif (!f.file)\n"
      "\t\treturn -EBADF;\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
      "\tbuf.sb = file_inode(f.file)->i_sb;\n"
      "#endif\n"
      "\n"
      "\terror = iterate_dir(f.file, &buf.ctx);\n"
      "\tif (error >= 0)\n"
      "\t\terror = buf.error;\n"
      "\tlastdirent = buf.previous;\n"
      "\tif (lastdirent) {\n"
      "\t\ttypeof(lastdirent->d_off) d_off = buf.ctx.pos;\n"
      "\t\tif (__put_user_unaligned(d_off, &lastdirent->d_off))\n",
      "compat_getdents64")

# 2.6 kernel/kallsyms.c —— 隐藏 ksu/susfs 符号
# （含子串匹配：apply_kernelsu_rules / do_disable_escape_to_root / __initcall_kernelsu_init6）
_KS_HEAD = (
    "\t/* Some debugging symbols have no name.  Ignore them. */\n"
    "\tif (!iter->name[0])\n"
    "\t\treturn 0;\n"
)
_KS_OLD_BLOCK = (
    _KS_HEAD +
    "#ifdef CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS\n"
    "\tif (!strncmp(iter->name, \"ksu_\", 4) ||\n"
    "\t    !strncmp(iter->name, \"__ksu_\", 6) ||\n"
    "\t    !strncmp(iter->name, \"susfs_\", 6) ||\n"
    "\t    !strncmp(iter->name, \"__susfs_\", 8) ||\n"
    "\t    !strncmp(iter->name, \"ksud_\", 5) ||\n"
    "\t    !strncmp(iter->name, \"kernelsu_\", 9) ||\n"
    "\t    !strncmp(iter->name, \"escape_to_root\", 14) ||\n"
    "\t    !strncmp(iter->name, \"escape_with_root\", 16) ||\n"
    "\t    !strncmp(iter->name, \"setup_ksu_cred\", 14) ||\n"
    "\t    strstr(iter->name, \"_ksu_\") != NULL)\n"
    "\t\treturn 0;\n"
    "#endif\n"
)
_KS_NEW_BLOCK = (
    _KS_HEAD +
    "#ifdef CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS\n"
    "\tif (!strncmp(iter->name, \"ksu_\", 4) ||\n"
    "\t    !strncmp(iter->name, \"__ksu_\", 6) ||\n"
    "\t    !strncmp(iter->name, \"susfs_\", 6) ||\n"
    "\t    !strncmp(iter->name, \"__susfs_\", 8) ||\n"
    "\t    !strncmp(iter->name, \"ksud_\", 5) ||\n"
    "\t    !strncmp(iter->name, \"kernelsu_\", 9) ||\n"
    "\t    !strncmp(iter->name, \"escape_to_root\", 14) ||\n"
    "\t    !strncmp(iter->name, \"escape_with_root\", 16) ||\n"
    "\t    !strncmp(iter->name, \"setup_ksu_cred\", 14) ||\n"
    "\t    strstr(iter->name, \"_ksu_\") != NULL ||\n"
    "\t    strstr(iter->name, \"kernelsu\") != NULL ||\n"
    "\t    strstr(iter->name, \"escape_to_root\") != NULL ||\n"
    "\t    strstr(iter->name, \"escape_with_root\") != NULL)\n"
    "\t\treturn 0;\n"
    "#endif\n"
)
_kp = os.path.join(KSRC, "kernel/kallsyms.c")
_ks = open(_kp, encoding="utf-8", errors="replace").read()
if _KS_NEW_BLOCK in _ks:
    report(True, "kernel/kallsyms.c: 已打补丁，跳过")
elif _ks.count(_KS_OLD_BLOCK) == 1:
    open(_kp, "w", encoding="utf-8").write(_ks.replace(_KS_OLD_BLOCK, _KS_NEW_BLOCK, 1))
    report(True, "kernel/kallsyms.c: 旧过滤规则已升级为子串匹配版")
elif _ks.count(_KS_HEAD) == 1:
    open(_kp, "w", encoding="utf-8").write(_ks.replace(_KS_HEAD, _KS_NEW_BLOCK, 1))
    report(True, "kernel/kallsyms.c: 已打补丁")
else:
    report(False, "kernel/kallsyms.c: 锚点异常（head 命中 %d 次）" % _ks.count(_KS_HEAD))

# 2.7 kernel/sys.c —— newuname 伪造
patch("kernel/sys.c",
      "SYSCALL_DEFINE1(newuname, struct new_utsname __user *, name)\n"
      "{\n"
      "\tint errno = 0;\n"
      "\n"
      "\tdown_read(&uts_sem);\n"
      "\tif (copy_to_user(name, utsname(), sizeof *name))\n"
      "\t\terrno = -EFAULT;\n"
      "\tup_read(&uts_sem);\n"
      "\n"
      "\tif (!errno && override_release(name->release, sizeof(name->release)))\n"
      "\t\terrno = -EFAULT;\n"
      "\tif (!errno && override_architecture(name))\n"
      "\t\terrno = -EFAULT;\n"
      "\treturn errno;\n"
      "}\n",
      "#ifdef CONFIG_KSU_SUSFS_SPOOF_UNAME\n"
      "extern void susfs_spoof_uname(struct new_utsname *tmp);\n"
      "#endif\n"
      "\n"
      "SYSCALL_DEFINE1(newuname, struct new_utsname __user *, name)\n"
      "{\n"
      "\tint errno = 0;\n"
      "#ifdef CONFIG_KSU_SUSFS_SPOOF_UNAME\n"
      "\tstruct new_utsname tmp;\n"
      "\n"
      "\tdown_read(&uts_sem);\n"
      "\tmemcpy(&tmp, utsname(), sizeof(tmp));\n"
      "\tup_read(&uts_sem);\n"
      "\tsusfs_spoof_uname(&tmp);\n"
      "\tif (copy_to_user(name, &tmp, sizeof(tmp)))\n"
      "\t\terrno = -EFAULT;\n"
      "#else\n"
      "\tdown_read(&uts_sem);\n"
      "\tif (copy_to_user(name, utsname(), sizeof *name))\n"
      "\t\terrno = -EFAULT;\n"
      "\tup_read(&uts_sem);\n"
      "#endif\n"
      "\n"
      "\tif (!errno && override_release(name->release, sizeof(name->release)))\n"
      "\t\terrno = -EFAULT;\n"
      "\tif (!errno && override_architecture(name))\n"
      "\t\terrno = -EFAULT;\n"
      "\treturn errno;\n"
      "}\n",
      "susfs_spoof_uname(&tmp)")
print()

print("== 3. BakaSU (v4.2.0-rc3) kernel 侧适配")

# 3.1 Kconfig：把 KSU_SUSFS 移出 choice（否则与 MANUAL_HOOK 互斥），改为依赖 MANUAL
p = os.path.join(KSU, "kernel/Kconfig")
s = open(p, encoding="utf-8", errors="replace").read()
if "SUSFS v2.4.0 compat (manual hook, 3.18 P0)" in s:
    report(True, "KernelSU/kernel/Kconfig: 已有标记，跳过")
else:
    m = re.search(r"\nconfig KSU_SUSFS\n\tbool \"SUSFS Inline Hook\"\n.*?\nendchoice\n", s, re.S)
    if not m:
        report(False, "KernelSU/kernel/Kconfig: 找不到 KSU_SUSFS/endchoice 块")
    else:
        repl = (
            "\nconfig KSU_SUSFS\n"
            "\tbool \"SUSFS v2.4.0 compat (manual hook, 3.18 P0)\"\n"
            "\tdepends on KSU && KSU_MANUAL_HOOK\n"
            "\tdefault n\n"
            "\thelp\n"
            "\t  Enable SUSFS v2.4.0 userspace interface compat layer (P0) on\n"
            "\t  top of the manual hook integration.\n"
            "\nendchoice\n"
        )
        s = s[:m.start()] + repl + s[m.end():]
        open(p, "w", encoding="utf-8").write(s)
        report(True, "KernelSU/kernel/Kconfig: KSU_SUSFS 已移出 choice")

# 3.2 Kbuild：manual 分支内接入 susfs 检查
patch("KernelSU/kernel/Kbuild",
      "else ifdef CONFIG_KSU_MANUAL_HOOK\n"
      "  $(info -- $(REPO_NAME): using Manual Hook)\n"
      "  include $(KSU_SRC)/tools/manual_hook_check.mk\n"
      "else ifdef CONFIG_KSU_SUSFS\n",
      "else ifdef CONFIG_KSU_MANUAL_HOOK\n"
      "  $(info -- $(REPO_NAME): using Manual Hook)\n"
      "  include $(KSU_SRC)/tools/manual_hook_check.mk\n"
      "ifdef CONFIG_KSU_SUSFS\n"
      "  $(info -- $(REPO_NAME): SUSFS v2.4.0 compat enabled (manual hook mode))\n"
      "  include $(KSU_SRC)/tools/susfs_compat.mk\n"
      "  ifeq ($(shell test -e $(srctree)/fs/susfs.c; echo $$?),0)\n"
      "    $(eval SUSFS_VERSION=$(shell cat $(srctree)/include/linux/susfs.h | grep -E '^#define SUSFS_VERSION' | cut -d' ' -f3 | sed 's/\"//g'))\n"
      "    $(info -- SUSFS_VERSION: $(SUSFS_VERSION))\n"
      "  else\n"
      "    $(info -- You have not integrated susfs in your kernel yet.)\n"
      "    $(error You should integrate susfs in your kernel.)\n"
      "  endif\n"
      "endif\n"
      "else ifdef CONFIG_KSU_SUSFS\n",
      "SUSFS v2.4.0 compat enabled (manual hook mode)")

# 3.3 core/init.c：manual 分支里初始化 susfs
patch("KernelSU/kernel/core/init.c",
      "#elif defined(CONFIG_KSU_MANUAL_HOOK)\n"
      "// only lsm hook need call init\n"
      "#if LINUX_VERSION_CODE < KERNEL_VERSION(6, 8, 0)\n"
      "    ksu_lsm_hook_built_in_init();\n"
      "#endif\n"
      "#elif defined(CONFIG_KSU_SUSFS)\n",
      "#elif defined(CONFIG_KSU_MANUAL_HOOK)\n"
      "// only lsm hook need call init\n"
      "#if LINUX_VERSION_CODE < KERNEL_VERSION(6, 8, 0)\n"
      "    ksu_lsm_hook_built_in_init();\n"
      "#endif\n"
      "#ifdef CONFIG_KSU_SUSFS\n"
      "    susfs_init();\n"
      "#endif\n"
      "#elif defined(CONFIG_KSU_SUSFS)\n",
      "susfs_init();")

# 3.4 sucompat.h：manual+susfs 时必须走旧的 const char __user ** 签名
patch("KernelSU/kernel/feature/sucompat.h",
      "#ifdef CONFIG_KSU_SUSFS\n"
      "int ksu_handle_faccessat(int *dfd, struct filename **filename, int *mode, int *__unused_flags);\n",
      "#if defined(CONFIG_KSU_SUSFS) && !defined(CONFIG_KSU_MANUAL_HOOK)\n"
      "int ksu_handle_faccessat(int *dfd, struct filename **filename, int *mode, int *__unused_flags);\n",
      "defined(CONFIG_KSU_SUSFS) && !defined(CONFIG_KSU_MANUAL_HOOK)")

# 3.5 sucompat.c：faccessat / stat 同上
patch("KernelSU/kernel/feature/sucompat.c",
      "#ifdef CONFIG_KSU_SUSFS\n"
      "int ksu_handle_faccessat(int *dfd, struct filename **filename, int *mode, int *__unused_flags)\n",
      "#if defined(CONFIG_KSU_SUSFS) && !defined(CONFIG_KSU_MANUAL_HOOK)\n"
      "int ksu_handle_faccessat(int *dfd, struct filename **filename, int *mode, int *__unused_flags)\n",
      "defined(CONFIG_KSU_SUSFS) && !defined(CONFIG_KSU_MANUAL_HOOK)\nint ksu_handle_faccessat(int *dfd, struct filename **filename")
patch("KernelSU/kernel/feature/sucompat.c",
      "#ifdef CONFIG_KSU_SUSFS\n"
      "int ksu_handle_stat(int *dfd, struct filename **filename, int *flags)\n",
      "#if defined(CONFIG_KSU_SUSFS) && !defined(CONFIG_KSU_MANUAL_HOOK)\n"
      "int ksu_handle_stat(int *dfd, struct filename **filename, int *flags)\n",
      "defined(CONFIG_KSU_SUSFS) && !defined(CONFIG_KSU_MANUAL_HOOK)\nint ksu_handle_stat(int *dfd, struct filename **filename")

# 3.6 ksud_integration.c：SUSFS 分支用 4.13+ 静态键 API，3.18 走 manual 分支
patch("KernelSU/kernel/runtime/ksud_integration.c",
      "#elif defined(CONFIG_KSU_SUSFS)\n"
      "    DEFINE_STATIC_KEY_TRUE(ksu_is_init_rc_hook_enabled);\n",
      "#elif defined(CONFIG_KSU_SUSFS) && !defined(CONFIG_KSU_MANUAL_HOOK)\n"
      "    DEFINE_STATIC_KEY_TRUE(ksu_is_init_rc_hook_enabled);\n",
      "defined(CONFIG_KSU_SUSFS) && !defined(CONFIG_KSU_MANUAL_HOOK)\n    DEFINE_STATIC_KEY_TRUE(ksu_is_init_rc_hook_enabled)")

# 3.7 dispatch.c：补 susfs.h（susfs_def.h 不含函数原型）
patch("KernelSU/kernel/supercall/dispatch.c",
      "#ifdef CONFIG_KSU_SUSFS\n"
      "#include <linux/susfs_def.h>\n"
      "#endif\n",
      "#ifdef CONFIG_KSU_SUSFS\n"
      "#include <linux/susfs_def.h>\n"
      "#include <linux/susfs.h>\n"
      "#endif\n",
      "#include <linux/susfs.h>")

print()
print("=== 成功 %d / 失败 %d ===" % (sum(1 for r in results if r), sum(1 for r in results if not r)))
sys.exit(0 if all(results) else 1)
