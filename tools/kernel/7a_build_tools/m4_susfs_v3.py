#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M4: SUSFS v2.4.0 其余 5 项在 3.18 上的兼容层（ENABLE_LOG / CMDLINE / SUS_MAP / SUS_MOUNT / OPEN_REDIRECT）。

- 复制 v3_src/susfs 的 3 个文件（一份源码承载全部 M4 功能，各自被 CONFIG_KSU_SUSFS_XXX 包住；
  每次编译只打开一个 M4 选项，其余不编译）。
- 给 3.18 内核挂点打补丁；所有新增内核代码都在对应 CONFIG_KSU_SUSFS_XXX 的 #ifdef 内。
- 幂等：每个补丁若目标文本已存在则跳过；否则要求锚点精确命中 1 次。
- 注意锚点针对“已打过 M3 P0 补丁”的源码（fs/namei.c 顶部已有 sus_path 的 include 块）。

用法: python3 m4_susfs_v3.py [KSRC]   (默认 $KSRC 或 ~/kernsrc)
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
V3SRC = os.path.abspath(os.path.join(HERE, "..", "..", "v3_src", "susfs"))
KSRC = os.path.abspath(
    sys.argv[1] if len(sys.argv) > 1
    else os.environ.get("KSRC") or os.path.expanduser("~/kernsrc")
)

results = []


def report(ok, msg):
    print(("  [OK]   " if ok else "  [FAIL] ") + msg)
    results.append(ok)


def patch(rel, old, new, marker=None):
    p = os.path.join(KSRC, rel)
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
        report(False, "%s: 锚点命中 %d 次（期望 1）: %r" % (rel, n, old[:80]))
        return
    s = s.replace(old, new, 1)
    open(p, "w", encoding="utf-8").write(s)
    report(True, "%s: 已打补丁" % rel)


print("== KSRC = %s" % KSRC)
print("== V3SRC = %s" % V3SRC)
print()

print("== 1. 复制 V3 susfs 源码到内核树")
for rel in ("include/linux/susfs.h", "include/linux/susfs_def.h", "fs/susfs.c"):
    src = os.path.join(V3SRC, rel)
    dst = os.path.join(KSRC, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    report(True, "复制 %s" % rel)
print()

print("== 2. SPOOF_CMDLINE_OR_BOOTCONFIG: fs/proc/cmdline.c")
patch("fs/proc/cmdline.c",
      "#include <linux/fs.h>\n"
      "#include <linux/init.h>\n"
      "#include <linux/proc_fs.h>\n"
      "#include <linux/seq_file.h>\n"
      "\n"
      "static int cmdline_proc_show(struct seq_file *m, void *v)\n"
      "{\n"
      "\tseq_printf(m, \"%s\\n\", saved_command_line);\n"
      "\treturn 0;\n"
      "}\n",
      "#include <linux/fs.h>\n"
      "#include <linux/init.h>\n"
      "#include <linux/proc_fs.h>\n"
      "#include <linux/seq_file.h>\n"
      "#ifdef CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG\n"
      "extern int susfs_spoof_cmdline_or_bootconfig(struct seq_file *m);\n"
      "#endif\n"
      "\n"
      "static int cmdline_proc_show(struct seq_file *m, void *v)\n"
      "{\n"
      "#ifdef CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG\n"
      "\tif (!susfs_spoof_cmdline_or_bootconfig(m)) {\n"
      "\t\tseq_putc(m, '\\n');\n"
      "\t\treturn 0;\n"
      "\t}\n"
      "#endif\n"
      "\tseq_printf(m, \"%s\\n\", saved_command_line);\n"
      "\treturn 0;\n"
      "}\n",
      "susfs_spoof_cmdline_or_bootconfig(m)")

print("\n== 3. SUS_MAP: fs/proc/task_mmu.c")
patch("fs/proc/task_mmu.c",
      "#include <linux/ctype.h>\n"
      "\n"
      "#include <asm/elf.h>\n",
      "#include <linux/ctype.h>\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MAP\n"
      "#include <linux/susfs_def.h>\n"
      "#endif\n"
      "\n"
      "#include <asm/elf.h>\n",
      "CONFIG_KSU_SUSFS_SUS_MAP\n#include <linux/susfs_def.h>\n#endif\n\n#include <asm/elf.h>")
patch("fs/proc/task_mmu.c",
      "\tif (file) {\n"
      "\t\tstruct inode *inode = file_inode(vma->vm_file);\n"
      "\t\tdev = inode->i_sb->s_dev;\n"
      "\t\tino = inode->i_ino;\n"
      "\t\tpgoff = ((loff_t)vma->vm_pgoff) << PAGE_SHIFT;\n"
      "\t}\n",
      "\tif (file) {\n"
      "\t\tstruct inode *inode = file_inode(vma->vm_file);\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MAP\n"
      "\t\tif (SUSFS_IS_INODE_SUS_MAP(inode))\n"
      "\t\t\treturn;\n"
      "#endif\n"
      "\t\tdev = inode->i_sb->s_dev;\n"
      "\t\tino = inode->i_ino;\n"
      "\t\tpgoff = ((loff_t)vma->vm_pgoff) << PAGE_SHIFT;\n"
      "\t}\n",
      "SUSFS_IS_INODE_SUS_MAP(inode))\n\t\t\treturn;")
patch("fs/proc/task_mmu.c",
      "\tmemset(&mss, 0, sizeof mss);\n"
      "\tmss.vma = vma;\n"
      "\t/* mmap_sem is held in m_start */\n",
      "#ifdef CONFIG_KSU_SUSFS_SUS_MAP\n"
      "\tif (vma->vm_file && SUSFS_IS_INODE_SUS_MAP(file_inode(vma->vm_file)))\n"
      "\t\treturn 0;\n"
      "#endif\n"
      "\tmemset(&mss, 0, sizeof mss);\n"
      "\tmss.vma = vma;\n"
      "\t/* mmap_sem is held in m_start */\n",
      "SUSFS_IS_INODE_SUS_MAP(file_inode(vma->vm_file))")

print("\n== 4. SUS_MOUNT: fs/proc_namespace.c")
patch("fs/proc_namespace.c",
      "#include <linux/fs_struct.h>\n"
      "#include \"proc/internal.h\" /* only for get_proc_task() in ->open() */\n",
      "#include <linux/fs_struct.h>\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "#include <linux/susfs_def.h>\n"
      "extern bool susfs_is_hide_sus_mnts_for_non_su_procs_enabled;\n"
      "extern bool susfs_is_current_ksu_domain(void);\n"
      "#endif\n"
      "#include \"proc/internal.h\" /* only for get_proc_task() in ->open() */\n",
      "susfs_is_hide_sus_mnts_for_non_su_procs_enabled")

SUSFS_SHOW = r'''#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
/*
 * Copies of show_vfsmnt/show_mountinfo/show_vfsstat for non-ksu-domain
 * readers when hide_sus_mnts_for_non_su_procs is enabled.  Every mount whose
 * mnt_id is in the fake ksu range (>= DEFAULT_KSU_MNT_ID) is skipped.
 */
static int susfs_show_vfsmnt(struct seq_file *m, struct vfsmount *mnt)
{
	struct mount *r = real_mount(mnt);
	int err = 0;
	struct path mnt_path = { .dentry = mnt->mnt_root, .mnt = mnt };
	struct super_block *sb = mnt_path.dentry->d_sb;

	if (r->mnt_id >= DEFAULT_KSU_MNT_ID)
		return 0;

	if (sb->s_op->show_devname) {
		err = sb->s_op->show_devname(m, mnt_path.dentry);
		if (err)
			goto out;
	} else {
		mangle(m, r->mnt_devname ? r->mnt_devname : "none");
	}
	seq_putc(m, ' ');
	seq_path(m, &mnt_path, " \t\n\\");
	seq_putc(m, ' ');
	show_type(m, sb);
	seq_puts(m, __mnt_is_readonly(mnt) ? " ro" : " rw");
	err = show_sb_opts(m, sb);
	if (err)
		goto out;
	show_mnt_opts(m, mnt);
	if (sb->s_op->show_options2)
			err = sb->s_op->show_options2(mnt, m, mnt_path.dentry);
	else if (sb->s_op->show_options)
		err = sb->s_op->show_options(m, mnt_path.dentry);
	seq_puts(m, " 0 0\n");
out:
	return err;
}

static int susfs_show_mountinfo(struct seq_file *m, struct vfsmount *mnt)
{
	struct proc_mounts *p = proc_mounts(m);
	struct mount *r = real_mount(mnt);
	struct super_block *sb = mnt->mnt_sb;
	struct path mnt_path = { .dentry = mnt->mnt_root, .mnt = mnt };
	struct path root = p->root;
	int err = 0;

	if (r->mnt_id >= DEFAULT_KSU_MNT_ID)
		return 0;

	seq_printf(m, "%i %i %u:%u ", r->mnt_id, r->mnt_parent->mnt_id,
		   MAJOR(sb->s_dev), MINOR(sb->s_dev));
	if (sb->s_op->show_path)
		err = sb->s_op->show_path(m, mnt->mnt_root);
	else
		seq_dentry(m, mnt->mnt_root, " \t\n\\");
	if (err)
		goto out;
	seq_putc(m, ' ');

	/* mountpoints outside of chroot jail will give SEQ_SKIP on this */
	err = seq_path_root(m, &mnt_path, &root, " \t\n\\");
	if (err)
		goto out;

	seq_puts(m, mnt->mnt_flags & MNT_READONLY ? " ro" : " rw");
	show_mnt_opts(m, mnt);

	/* Tagged fields ("foo:X" or "bar") */
	if (IS_MNT_SHARED(r))
		seq_printf(m, " shared:%i", r->mnt_group_id);
	if (IS_MNT_SLAVE(r)) {
		int master = r->mnt_master->mnt_group_id;
		int dom = get_dominating_id(r, &p->root);
		seq_printf(m, " master:%i", master);
		if (dom && dom != master)
			seq_printf(m, " propagate_from:%i", dom);
	}
	if (IS_MNT_UNBINDABLE(r))
		seq_puts(m, " unbindable");

	/* Filesystem specific data */
	seq_puts(m, " - ");
	show_type(m, sb);
	seq_putc(m, ' ');
	if (sb->s_op->show_devname)
		err = sb->s_op->show_devname(m, mnt->mnt_root);
	else
		mangle(m, r->mnt_devname ? r->mnt_devname : "none");
	if (err)
		goto out;
	seq_puts(m, sb->s_flags & MS_RDONLY ? " ro" : " rw");
	err = show_sb_opts(m, sb);
	if (err)
		goto out;
	if (sb->s_op->show_options2) {
		err = sb->s_op->show_options2(mnt, m, mnt->mnt_root);
	} else if (sb->s_op->show_options)
		err = sb->s_op->show_options(m, mnt->mnt_root);
	seq_putc(m, '\n');
out:
	return err;
}

static int susfs_show_vfsstat(struct seq_file *m, struct vfsmount *mnt)
{
	struct mount *r = real_mount(mnt);
	struct path mnt_path = { .dentry = mnt->mnt_root, .mnt = mnt };
	struct super_block *sb = mnt_path.dentry->d_sb;
	int err = 0;

	if (r->mnt_id >= DEFAULT_KSU_MNT_ID)
		return 0;

	/* device */
	if (sb->s_op->show_devname) {
		seq_puts(m, "device ");
		err = sb->s_op->show_devname(m, mnt_path.dentry);
	} else {
		if (r->mnt_devname) {
			seq_puts(m, "device ");
			mangle(m, r->mnt_devname);
		} else
			seq_puts(m, "no device");
	}

	/* mount point */
	seq_puts(m, " mounted on ");
	seq_path(m, &mnt_path, " \t\n\\");
	seq_putc(m, ' ');

	/* file system type */
	seq_puts(m, "with fstype ");
	show_type(m, sb);

	/* optional statistics */
	if (sb->s_op->show_stats) {
		seq_putc(m, ' ');
		if (!err)
			err = sb->s_op->show_stats(m, mnt_path.dentry);
	}

	seq_putc(m, '\n');
	return err;
}
#endif /* CONFIG_KSU_SUSFS_SUS_MOUNT */

'''
patch("fs/proc_namespace.c",
      "static int mounts_open_common(struct inode *inode, struct file *file,\n",
      SUSFS_SHOW + "static int mounts_open_common(struct inode *inode, struct file *file,\n",
      "susfs_show_mountinfo(struct seq_file *m, struct vfsmount *mnt)")

patch("fs/proc_namespace.c",
      "static int mounts_open(struct inode *inode, struct file *file)\n"
      "{\n"
      "\treturn mounts_open_common(inode, file, show_vfsmnt);\n"
      "}\n"
      "\n"
      "static int mountinfo_open(struct inode *inode, struct file *file)\n"
      "{\n"
      "\treturn mounts_open_common(inode, file, show_mountinfo);\n"
      "}\n"
      "\n"
      "static int mountstats_open(struct inode *inode, struct file *file)\n"
      "{\n"
      "\treturn mounts_open_common(inode, file, show_vfsstat);\n"
      "}\n",
      "static int mounts_open(struct inode *inode, struct file *file)\n"
      "{\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "\tif (susfs_is_hide_sus_mnts_for_non_su_procs_enabled &&\n"
      "\t    !susfs_is_current_ksu_domain())\n"
      "\t\treturn mounts_open_common(inode, file, susfs_show_vfsmnt);\n"
      "#endif\n"
      "\treturn mounts_open_common(inode, file, show_vfsmnt);\n"
      "}\n"
      "\n"
      "static int mountinfo_open(struct inode *inode, struct file *file)\n"
      "{\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "\tif (susfs_is_hide_sus_mnts_for_non_su_procs_enabled &&\n"
      "\t    !susfs_is_current_ksu_domain())\n"
      "\t\treturn mounts_open_common(inode, file, susfs_show_mountinfo);\n"
      "#endif\n"
      "\treturn mounts_open_common(inode, file, show_mountinfo);\n"
      "}\n"
      "\n"
      "static int mountstats_open(struct inode *inode, struct file *file)\n"
      "{\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "\tif (susfs_is_hide_sus_mnts_for_non_su_procs_enabled &&\n"
      "\t    !susfs_is_current_ksu_domain())\n"
      "\t\treturn mounts_open_common(inode, file, susfs_show_vfsstat);\n"
      "#endif\n"
      "\treturn mounts_open_common(inode, file, show_vfsstat);\n"
      "}\n",
      "mounts_open_common(inode, file, susfs_show_vfsstat)")

print("\n== 5. SUS_MOUNT: fs/namespace.c")
patch("fs/namespace.c",
      "#include \"pnode.h\"\n"
      "#include \"internal.h\"\n"
      "\n"
      "static unsigned int m_hash_mask __read_mostly;\n",
      "#include \"pnode.h\"\n"
      "#include \"internal.h\"\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "#include <linux/susfs_def.h>\n"
      "extern bool susfs_is_current_ksu_domain(void);\n"
      "#endif\n"
      "\n"
      "static unsigned int m_hash_mask __read_mostly;\n",
      "CONFIG_KSU_SUSFS_SUS_MOUNT\n#include <linux/susfs_def.h>\nextern bool susfs_is_current_ksu_domain(void);\n#endif\n\nstatic unsigned int m_hash_mask")

patch("fs/namespace.c",
      "static int mnt_alloc_id(struct mount *mnt)\n"
      "{\n"
      "\tint res;\n"
      "\n"
      "retry:\n"
      "\tida_pre_get(&mnt_id_ida, GFP_KERNEL);\n"
      "\tspin_lock(&mnt_id_lock);\n"
      "\tres = ida_get_new_above(&mnt_id_ida, mnt_id_start, &mnt->mnt_id);\n"
      "\tif (!res)\n"
      "\t\tmnt_id_start = mnt->mnt_id + 1;\n"
      "\tspin_unlock(&mnt_id_lock);\n"
      "\tif (res == -EAGAIN)\n"
      "\t\tgoto retry;\n"
      "\n"
      "\treturn res;\n"
      "}\n"
      "\n"
      "static void mnt_free_id(struct mount *mnt)\n"
      "{\n"
      "\tint id = mnt->mnt_id;\n"
      "\tspin_lock(&mnt_id_lock);\n"
      "\tida_remove(&mnt_id_ida, id);\n"
      "\tif (mnt_id_start > id)\n"
      "\t\tmnt_id_start = id;\n"
      "\tspin_unlock(&mnt_id_lock);\n"
      "}\n",
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "/*\n"
      " * Allocate fake mnt_id in [DEFAULT_KSU_MNT_ID, ..] for ksu-domain mounts\n"
      " * (and clones of fake-id mounts).  Deliberately does NOT touch\n"
      " * mnt_id_start so normal system mounts keep using 0,1,2,... without gaps.\n"
      " */\n"
      "static int susfs_mnt_alloc_fake_id(struct mount *mnt)\n"
      "{\n"
      "\tint res;\n"
      "\n"
      "retry:\n"
      "\tida_pre_get(&mnt_id_ida, GFP_KERNEL);\n"
      "\tspin_lock(&mnt_id_lock);\n"
      "\tres = ida_get_new_above(&mnt_id_ida, DEFAULT_KSU_MNT_ID, &mnt->mnt_id);\n"
      "\tspin_unlock(&mnt_id_lock);\n"
      "\tif (res == -EAGAIN)\n"
      "\t\tgoto retry;\n"
      "\n"
      "\treturn res;\n"
      "}\n"
      "#endif\n"
      "\n"
      "static int mnt_alloc_id(struct mount *mnt)\n"
      "{\n"
      "\tint res;\n"
      "\n"
      "retry:\n"
      "\tida_pre_get(&mnt_id_ida, GFP_KERNEL);\n"
      "\tspin_lock(&mnt_id_lock);\n"
      "\tres = ida_get_new_above(&mnt_id_ida, mnt_id_start, &mnt->mnt_id);\n"
      "\tif (!res)\n"
      "\t\tmnt_id_start = mnt->mnt_id + 1;\n"
      "\tspin_unlock(&mnt_id_lock);\n"
      "\tif (res == -EAGAIN)\n"
      "\t\tgoto retry;\n"
      "\n"
      "\treturn res;\n"
      "}\n"
      "\n"
      "static void mnt_free_id(struct mount *mnt)\n"
      "{\n"
      "\tint id = mnt->mnt_id;\n"
      "\tspin_lock(&mnt_id_lock);\n"
      "\tida_remove(&mnt_id_ida, id);\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "\t/* Never rewind mnt_id_start for fake ids, or normal mounts would jump to 2e9. */\n"
      "\tif (id < DEFAULT_KSU_MNT_ID && mnt_id_start > id)\n"
      "\t\tmnt_id_start = id;\n"
      "#else\n"
      "\tif (mnt_id_start > id)\n"
      "\t\tmnt_id_start = id;\n"
      "#endif\n"
      "\tspin_unlock(&mnt_id_lock);\n"
      "}\n",
      "susfs_mnt_alloc_fake_id(struct mount *mnt)")

patch("fs/namespace.c",
      "static struct mount *alloc_vfsmnt(const char *name)\n"
      "{\n"
      "\tstruct mount *mnt = kmem_cache_zalloc(mnt_cache, GFP_KERNEL);\n"
      "\tif (mnt) {\n"
      "\t\tint err;\n"
      "\n"
      "\t\terr = mnt_alloc_id(mnt);\n"
      "\t\tif (err)\n"
      "\t\t\tgoto out_free_cache;\n",
      "static struct mount *alloc_vfsmnt(const char *name, bool susfs_force_fake_id)\n"
      "{\n"
      "\tstruct mount *mnt = kmem_cache_zalloc(mnt_cache, GFP_KERNEL);\n"
      "\tif (mnt) {\n"
      "\t\tint err;\n"
      "\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "\t\tif (susfs_force_fake_id || unlikely(susfs_is_current_ksu_domain()))\n"
      "\t\t\terr = susfs_mnt_alloc_fake_id(mnt);\n"
      "\t\telse\n"
      "#endif\n"
      "\t\t\terr = mnt_alloc_id(mnt);\n"
      "\t\tif (err)\n"
      "\t\t\tgoto out_free_cache;\n",
      "bool susfs_force_fake_id")

patch("fs/namespace.c",
      "\tmnt = alloc_vfsmnt(name);\n"
      "\tif (!mnt)\n"
      "\t\treturn ERR_PTR(-ENOMEM);\n"
      "\n"
      "\tmnt->mnt.data = NULL;\n",
      "\tmnt = alloc_vfsmnt(name, false);\n"
      "\tif (!mnt)\n"
      "\t\treturn ERR_PTR(-ENOMEM);\n"
      "\n"
      "\tmnt->mnt.data = NULL;\n",
      "alloc_vfsmnt(name, false)")

patch("fs/namespace.c",
      "\tstruct mount *mnt;\n"
      "\tint err;\n"
      "\n"
      "\tmnt = alloc_vfsmnt(old->mnt_devname);\n"
      "\tif (!mnt)\n"
      "\t\treturn ERR_PTR(-ENOMEM);\n",
      "\tstruct mount *mnt;\n"
      "\tint err;\n"
      "\tbool susfs_force_fake_id = false;\n"
      "\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "\tif (old->mnt_id >= DEFAULT_KSU_MNT_ID)\n"
      "\t\tsusfs_force_fake_id = true;\n"
      "#endif\n"
      "\tmnt = alloc_vfsmnt(old->mnt_devname, susfs_force_fake_id);\n"
      "\tif (!mnt)\n"
      "\t\treturn ERR_PTR(-ENOMEM);\n",
      "susfs_force_fake_id = true")

patch("fs/namespace.c",
      "const struct proc_ns_operations mntns_operations = {\n"
      "\t.name\t\t= \"mnt\",\n"
      "\t.type\t\t= CLONE_NEWNS,\n"
      "\t.get\t\t= mntns_get,\n"
      "\t.put\t\t= mntns_put,\n"
      "\t.install\t= mntns_install,\n"
      "\t.inum\t\t= mntns_inum,\n"
      "};\n",
      "const struct proc_ns_operations mntns_operations = {\n"
      "\t.name\t\t= \"mnt\",\n"
      "\t.type\t\t= CLONE_NEWNS,\n"
      "\t.get\t\t= mntns_get,\n"
      "\t.put\t\t= mntns_put,\n"
      "\t.install\t= mntns_install,\n"
      "\t.inum\t\t= mntns_inum,\n"
      "};\n"
      "\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "/* Walk up to the nearest non-fake ancestor mount and return its mnt_id. */\n"
      "int susfs_get_non_sus_mnt_id_from_mnt(struct mount *orig_mnt)\n"
      "{\n"
      "\tstruct mount *mnt = orig_mnt;\n"
      "\tint mnt_id;\n"
      "\n"
      "\tif (!mnt)\n"
      "\t\treturn 0;\n"
      "\tif (mnt->mnt_id < DEFAULT_KSU_MNT_ID)\n"
      "\t\treturn mnt->mnt_id;\n"
      "\n"
      "\tlock_mount_hash();\n"
      "\tfor (; mnt && mnt->mnt_parent && mnt != mnt->mnt_parent &&\n"
      "\t       mnt->mnt_id >= DEFAULT_KSU_MNT_ID; mnt = mnt->mnt_parent)\n"
      "\t\t;\n"
      "\tmnt_id = mnt->mnt_id;\n"
      "\tunlock_mount_hash();\n"
      "\treturn mnt_id;\n"
      "}\n"
      "#endif\n",
      "susfs_get_non_sus_mnt_id_from_mnt(struct mount *orig_mnt)")

print("\n== 6. SUS_MOUNT: fs/proc/fd.c (fdinfo mnt_id leak)")
patch("fs/proc/fd.c",
      "#include \"../mount.h\"\n"
      "#include \"internal.h\"\n"
      "#include \"fd.h\"\n",
      "#include \"../mount.h\"\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "#include <linux/susfs_def.h>\n"
      "extern bool susfs_is_current_ksu_domain(void);\n"
      "extern int susfs_get_non_sus_mnt_id_from_mnt(struct mount *orig_mnt);\n"
      "#endif\n"
      "#include \"internal.h\"\n"
      "#include \"fd.h\"\n",
      "struct mount *orig_mnt")
patch("fs/proc/fd.c",
      "\tif (!ret) {\n"
      "\t\tseq_printf(m, \"pos:\\t%lli\\nflags:\\t0%o\\nmnt_id:\\t%i\\n\",\n"
      "\t\t\t   (long long)file->f_pos, f_flags,\n"
      "\t\t\t   real_mount(file->f_path.mnt)->mnt_id);\n"
      "\t\tif (file->f_op->show_fdinfo)\n",
      "\tif (!ret) {\n"
      "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
      "\t\t{\n"
      "\t\t\tstruct mount *__mnt = real_mount(file->f_path.mnt);\n"
      "\t\t\tint __mnt_id = __mnt->mnt_id;\n"
      "\n"
      "\t\t\tif (__mnt_id >= DEFAULT_KSU_MNT_ID &&\n"
      "\t\t\t    !susfs_is_current_ksu_domain())\n"
      "\t\t\t\t__mnt_id = susfs_get_non_sus_mnt_id_from_mnt(__mnt);\n"
      "\t\t\tseq_printf(m, \"pos:\\t%lli\\nflags:\\t0%o\\nmnt_id:\\t%i\\n\",\n"
      "\t\t\t\t   (long long)file->f_pos, f_flags,\n"
      "\t\t\t\t   __mnt_id);\n"
      "\t\t}\n"
      "#else\n"
      "\t\tseq_printf(m, \"pos:\\t%lli\\nflags:\\t0%o\\nmnt_id:\\t%i\\n\",\n"
      "\t\t\t   (long long)file->f_pos, f_flags,\n"
      "\t\t\t   real_mount(file->f_path.mnt)->mnt_id);\n"
      "#endif\n"
      "\t\tif (file->f_op->show_fdinfo)\n",
      "__mnt_id = susfs_get_non_sus_mnt_id_from_mnt(__mnt)")

print("\n== 7. OPEN_REDIRECT: fs/namei.c (do_filp_open)")
# Insert AFTER '#include "internal.h"' so that the exact "new" text written by
# m3_susfs_p0.py for fs/namei.c stays a substring of the file.  Otherwise a
# second stage3 run (next feature) would see m3's "already applied" check fail.
patch("fs/namei.c",
      "#include \"internal.h\"\n"
      "#include \"mount.h\"\n",
      "#include \"internal.h\"\n"
      "#ifdef CONFIG_KSU_SUSFS_OPEN_REDIRECT\n"
      "extern bool susfs_open_redirect_active;\n"
      "extern bool susfs_open_redirect_find(struct inode *inode, char *buf, size_t buflen);\n"
      "#endif\n"
      "#include \"mount.h\"\n",
      "susfs_open_redirect_find(struct inode *inode, char *buf, size_t buflen);")
patch("fs/namei.c",
      "struct file *do_filp_open(int dfd, struct filename *pathname,\n"
      "\t\tconst struct open_flags *op)\n"
      "{\n"
      "\tstruct nameidata nd;\n"
      "\tint flags = op->lookup_flags;\n"
      "\tstruct file *filp;\n"
      "\n"
      "\tfilp = path_openat(dfd, pathname, &nd, op, flags | LOOKUP_RCU);\n"
      "\tif (unlikely(filp == ERR_PTR(-ECHILD)))\n"
      "\t\tfilp = path_openat(dfd, pathname, &nd, op, flags);\n"
      "\tif (unlikely(filp == ERR_PTR(-ESTALE)))\n"
      "\t\tfilp = path_openat(dfd, pathname, &nd, op, flags | LOOKUP_REVAL);\n"
      "\treturn filp;\n"
      "}\n",
      "struct file *do_filp_open(int dfd, struct filename *pathname,\n"
      "\t\tconst struct open_flags *op)\n"
      "{\n"
      "\tstruct nameidata nd;\n"
      "\tint flags = op->lookup_flags;\n"
      "\tstruct file *filp;\n"
      "\n"
      "#ifdef CONFIG_KSU_SUSFS_OPEN_REDIRECT\n"
      "\t/*\n"
      "\t * Phase-1 3.18 hook: resolve the original pathname once; if its inode\n"
      "\t * matches an open_redirect entry and the current process satisfies the\n"
      "\t * entry's uid scheme, open the redirected path instead.  When the table\n"
      "\t * is empty this is a single predicted-not-taken branch.\n"
      "\t */\n"
      "\tif (unlikely(susfs_open_redirect_active)) {\n"
      "\t\tchar *pathbuf;\n"
      "\t\tstruct nameidata rnd;\n"
      "\t\tstruct filename *redirect = NULL;\n"
      "\n"
      "\t\tpathbuf = kmalloc(SUSFS_MAX_LEN_PATHNAME, GFP_KERNEL);\n"
      "\t\tif (pathbuf) {\n"
      "\t\t\tif (!filename_lookup(dfd, pathname, LOOKUP_FOLLOW, &rnd)) {\n"
      "\t\t\t\tstruct inode *inode = d_inode(rnd.path.dentry);\n"
      "\n"
      "\t\t\t\tif (inode && susfs_open_redirect_find(inode, pathbuf, SUSFS_MAX_LEN_PATHNAME)) {\n"
      "\t\t\t\t\tstruct filename *tmp = getname_kernel(pathbuf);\n"
      "\n"
      "\t\t\t\t\tif (!IS_ERR(tmp))\n"
      "\t\t\t\t\t\tredirect = tmp;\n"
      "\t\t\t\t}\n"
      "\t\t\t\tpath_put(&rnd.path);\n"
      "\t\t\t}\n"
      "\t\t\tkfree(pathbuf);\n"
      "\t\t}\n"
      "\t\tif (redirect) {\n"
      "\t\t\tfilp = path_openat(dfd, redirect, &nd, op, flags | LOOKUP_RCU);\n"
      "\t\t\tif (unlikely(filp == ERR_PTR(-ECHILD)))\n"
      "\t\t\t\tfilp = path_openat(dfd, redirect, &nd, op, flags);\n"
      "\t\t\tif (unlikely(filp == ERR_PTR(-ESTALE)))\n"
      "\t\t\t\tfilp = path_openat(dfd, redirect, &nd, op, flags | LOOKUP_REVAL);\n"
      "\t\t\tputname(redirect);\n"
      "\t\t\treturn filp;\n"
      "\t\t}\n"
      "\t}\n"
      "#endif\n"
      "\n"
      "\tfilp = path_openat(dfd, pathname, &nd, op, flags | LOOKUP_RCU);\n"
      "\tif (unlikely(filp == ERR_PTR(-ECHILD)))\n"
      "\t\tfilp = path_openat(dfd, pathname, &nd, op, flags);\n"
      "\tif (unlikely(filp == ERR_PTR(-ESTALE)))\n"
      "\t\tfilp = path_openat(dfd, pathname, &nd, op, flags | LOOKUP_REVAL);\n"
      "\treturn filp;\n"
      "}\n",
      "susfs_open_redirect_active) {\n\t\tchar *pathbuf;")

print()
print("=== 成功 %d / 失败 %d ===" % (
    sum(1 for r in results if r), sum(1 for r in results if not r)))
sys.exit(0 if all(results) else 1)
