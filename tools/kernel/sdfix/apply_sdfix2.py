#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sdfix v2：修复 sdcardfs 挂载时 selinux_set_mnt_opts() 空指针 panic。

背景（v30 panic kmsg + vmlinux 反汇编核实）：
  PC = selinux_set_mnt_opts+0x4c，指令 LDR X2,[X2,#0x60]
  X2 = sbsec->sb（偏移 0），sb->s_security 偏移 0xA0，sb->s_root 偏移 0x60
  => 崩在 sbsec->sb->s_root，sbsec->sb == NULL
  => 这块 blob 是 kzalloc 出来但从未被 superblock_alloc_security() 初始化（全 0）

修法：不跳过打标（跳过会让 superblock 永远没有 SE_SBINITIALIZED，后续
selinux_sb_clone_mnt_opts 会 BUG_ON），而是原地按 superblock_alloc_security()
的方式把这块 blob 重挂到当前 sb，再走正常打标流程。
同时给 selinux_get_mnt_opts() 里同样的 sbsec->sb->s_root 解引用加保护。

幂等：已打过补丁则直接退出。
用法：python3 apply_sdfix2.py /root/kernsrc
"""
import os
import sys

KSRC = sys.argv[1] if len(sys.argv) > 1 else "/root/kernsrc"
HOOKS = os.path.join(KSRC, "security", "selinux", "hooks.c")

MARK = "sdfix2: re-attach"
OLD_MARK = "sdfix: sdcardfs/esdfs kern_mount"

OLD_BLOCK = """	/* sdfix: sdcardfs/esdfs kern_mount may reach here with an uninitialized or
	 * foreign SELinux superblock blob (sbsec->sb != sb). Skip labeling rather
	 * than dereferencing garbage (NULL/paging kernel panic at boot ~38s). */
	if (!sbsec || sbsec->sb != sb || !sb->s_root)
		return 0;
	inode = sb->s_root->d_inode;
	if (!inode || !inode->i_security)
		return 0;
	root_isec = inode->i_security;
"""

NEW_BLOCK = """	/* sdfix2: re-attach an uninitialized SELinux superblock blob.
	 * sdcardfs kern_mount (process "sdcard", boot ~38s) reaches here with a
	 * kzalloc'ed but never initialized superblock_security_struct, i.e.
	 * sbsec->sb == NULL.  The stock code dereferences sbsec->sb->s_root and
	 * panics with a NULL deref at +0x60 (PC selinux_set_mnt_opts+0x4c).
	 * Skip nothing: rebuild the blob exactly like superblock_alloc_security()
	 * does, then fall through to the normal labeling path so the mount still
	 * gets a valid sid / behavior / SE_SBINITIALIZED.  No lock is held here
	 * (superblock_doinit() does not take sbsec->lock). */
	if (!sbsec)
		return 0;
	if (sbsec->sb != sb) {
		pr_warn("SELinux: sdfix2: re-attach superblock blob %p to %s sb %p (was %p)\\n",
			sbsec, sb->s_type->name, sb, sbsec->sb);
		mutex_init(&sbsec->lock);
		INIT_LIST_HEAD(&sbsec->isec_head);
		spin_lock_init(&sbsec->isec_lock);
		sbsec->sb = sb;
		sbsec->sid = SECINITSID_UNLABELED;
		sbsec->def_sid = SECINITSID_FILE;
		sbsec->mntpoint_sid = SECINITSID_UNLABELED;
		sbsec->behavior = 0;
		sbsec->flags = 0;
	}
	if (!sb->s_root)
		return 0;
	inode = sb->s_root->d_inode;
	if (!inode || !inode->i_security)
		return 0;
	root_isec = inode->i_security;
"""

OLD_GETOPTS = """	if (sbsec->flags & ROOTCONTEXT_MNT) {
		struct inode *root = sbsec->sb->s_root->d_inode;
		struct inode_security_struct *isec = root->i_security;
"""

NEW_GETOPTS = """	if (sbsec->flags & ROOTCONTEXT_MNT) {
		struct inode *root;
		struct inode_security_struct *isec;

		/* sdfix2: same NULL-sbsec guard as selinux_set_mnt_opts() */
		if (!sbsec->sb || !sbsec->sb->s_root ||
		    !sbsec->sb->s_root->d_inode ||
		    !sbsec->sb->s_root->d_inode->i_security)
			goto out_free;
		root = sbsec->sb->s_root->d_inode;
		isec = root->i_security;
"""


def main():
    if not os.path.isfile(HOOKS):
        print("[sdfix2] ERROR: 找不到", HOOKS)
        sys.exit(1)
    s = open(HOOKS, encoding="utf-8", errors="replace").read()

    if MARK in s:
        print("[sdfix2] 已打过补丁，跳过")
        return

    changed = 0

    if OLD_BLOCK in s:
        s = s.replace(OLD_BLOCK, NEW_BLOCK, 1)
        print("[sdfix2] 已替换旧的 sdfix 跳过式保护 -> 重挂式修复")
        changed += 1
    else:
        # 退路：源码里还是原始未打补丁版本
        anchor = "\tstruct inode *inode = sbsec->sb->s_root->d_inode;\n\tstruct inode_security_struct *root_isec = inode->i_security;\n"
        if anchor not in s:
            print("[sdfix2] ERROR: 找不到 selinux_set_mnt_opts 的锚点（既没有旧 sdfix 块，也没有原始声明）")
            sys.exit(1)
        decl_old = "\tstruct inode *inode = sbsec->sb->s_root->d_inode;\n\tstruct inode_security_struct *root_isec = inode->i_security;\n"
        decl_new = "\tstruct inode *inode;\n\tstruct inode_security_struct *root_isec;\n"
        s = s.replace(decl_old, decl_new, 1)
        # 在 num_opts 声明之后插入保护块
        hook = "\tint num_opts = opts->num_mnt_opts;\n"
        if hook not in s:
            print("[sdfix2] ERROR: 找不到 num_opts 声明锚点")
            sys.exit(1)
        s = s.replace(hook, hook + "\n" + NEW_BLOCK, 1)
        print("[sdfix2] 已从原始源码打上重挂式修复")
        changed += 1

    if OLD_GETOPTS in s:
        s = s.replace(OLD_GETOPTS, NEW_GETOPTS, 1)
        print("[sdfix2] 已给 selinux_get_mnt_opts 的 sbsec->sb->s_root 加保护")
        changed += 1
    elif NEW_GETOPTS in s:
        print("[sdfix2] selinux_get_mnt_opts 保护已存在")
    else:
        print("[sdfix2] WARN: 没找到 selinux_get_mnt_opts 的 ROOTCONTEXT_MNT 块（未改动）")

    open(HOOKS, "w", encoding="utf-8").write(s)
    print("[sdfix2] 写入完成，changed=%d" % changed)


main()
