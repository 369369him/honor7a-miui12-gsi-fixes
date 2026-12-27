/*
 * SUSFS v2.4.0 interface compat layer for Linux 3.18 (arm64, MSM8937)
 * P0 features: sus_path / sus_kstat / spoof_uname / hide symbols (kallsyms hook)
 * Derived from susfs4ksu v2.4.0 kernel_patches (GPL-2.0).
 */
#include <linux/version.h>
#include <linux/cred.h>
#include <linux/fs.h>
#include <linux/slab.h>
#include <linux/seq_file.h>
#include <linux/printk.h>
#include <linux/namei.h>
#include <linux/list.h>
#include <linux/mutex.h>
#include <linux/seqlock.h>
#include <linux/stat.h>
#include <linux/uaccess.h>
#include <linux/fdtable.h>
#include <linux/statfs.h>
#include <linux/kthread.h>
#include <linux/delay.h>
#include <linux/workqueue.h>
#include <linux/security.h>
#include <linux/limits.h>
#include <linux/rcupdate.h>
#include <linux/rculist.h>
#include <linux/string.h>
#include <linux/hash.h>
#include <linux/susfs.h>
#include "fuse/fuse_i.h"

extern struct cred *ksu_cred;

#if defined(CONFIG_KSU_SUSFS_SUS_MOUNT) || defined(CONFIG_KSU_SUSFS_OPEN_REDIRECT)
extern bool susfs_is_current_ksu_domain(void);
#endif

/*
 * Runtime log switch (CONFIG_KSU_SUSFS_ENABLE_LOG):
 * Unlike upstream (static key default-on), logging is OFF until userspace
 * sends CMD_SUSFS_ENABLE_LOG with enabled=1, so boot stays silent in dmesg.
 */
#ifdef CONFIG_KSU_SUSFS_ENABLE_LOG
static bool susfs_is_log_enabled = false;
#define SUSFS_LOGI(fmt, ...) do { \
	if (unlikely(susfs_is_log_enabled)) \
		pr_info("susfs:[%u][%d][%s] " fmt, current_uid().val, current->pid, __func__, ##__VA_ARGS__); \
} while (0)
#define SUSFS_LOGE(fmt, ...) do { \
	if (unlikely(susfs_is_log_enabled)) \
		pr_err("susfs:[%u][%d][%s] " fmt, current_uid().val, current->pid, __func__, ##__VA_ARGS__); \
} while (0)
#else
#define SUSFS_LOGI(fmt, ...) do { } while (0)
#define SUSFS_LOGE(fmt, ...) do { } while (0)
#endif

/**************/
/* sus_path   */
/**************/
#ifdef CONFIG_KSU_SUSFS_SUS_PATH
static DEFINE_MUTEX(susfs_mutex_lock_sus_path);
static LIST_HEAD(LH_SUS_PATH_LOOP);

void susfs_add_sus_path(void __user **user_info)
{
	struct st_susfs_sus_path info = {0};
	struct path path;
	struct inode *inode = NULL;
	struct fuse_inode *fi = NULL;

	if (copy_from_user(&info, (struct st_susfs_sus_path __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	info.err = kern_path(info.target_pathname, LOOKUP_FOLLOW, &path);
	if (info.err) {
		SUSFS_LOGE("failed opening file '%s'\n", info.target_pathname);
		goto out_copy_to_user;
	}

	inode = d_inode(path.dentry);
	if (!inode || !inode->i_mapping) {
		SUSFS_LOGE("inode || inode->i_mapping is NULL\n");
		info.err = -ENOENT;
		goto out_path_put_path;
	}

	if (inode->i_sb->s_magic == FUSE_SUPER_MAGIC) {
		fi = get_fuse_inode(inode);
		if (!fi || !fi->inode.i_mapping) {
			SUSFS_LOGE("fi || fi->inode.i_mapping is NULL\n");
			info.err = -ENOENT;
			goto out_path_put_path;
		}
		set_bit(AS_FLAGS_SUS_PATH, &fi->inode.i_mapping->flags);
		set_bit(AS_FLAGS_SUS_PATH, &inode->i_mapping->flags);
		SUSFS_LOGI("flagged AS_FLAGS_SUS_PATH (fuse) on '%s', ino: %lu\n",
				info.target_pathname, inode->i_ino);
		info.err = 0;
		goto out_path_put_path;
	}

	set_bit(AS_FLAGS_SUS_PATH, &inode->i_mapping->flags);
	SUSFS_LOGI("flagged AS_FLAGS_SUS_PATH on '%s', ino: %lu\n",
			info.target_pathname, inode->i_ino);
	info.err = 0;
out_path_put_path:
	path_put(&path);
out_copy_to_user:
	if (copy_to_user(&((struct st_susfs_sus_path __user *)*user_info)->err, &info.err, sizeof(info.err))) {
		info.err = -EFAULT;
	}
	SUSFS_LOGI("CMD_SUSFS_ADD_SUS_PATH -> ret: %d\n", info.err);
}

void susfs_add_sus_path_loop(void __user **user_info)
{
	struct st_susfs_sus_path_list *new_list = NULL;
	struct st_susfs_sus_path info = {0};

	if (copy_from_user(&info, (struct st_susfs_sus_path __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	if (*info.target_pathname == '\0') {
		SUSFS_LOGE("target_pathname cannot be empty\n");
		info.err = -EINVAL;
		goto out_copy_to_user;
	}

	new_list = kzalloc(sizeof(struct st_susfs_sus_path_list), GFP_KERNEL);
	if (!new_list) {
		info.err = -ENOMEM;
		goto out_copy_to_user;
	}
	strscpy(new_list->info.target_pathname, info.target_pathname, SUSFS_MAX_LEN_PATHNAME - 1);
	strscpy(new_list->target_pathname, info.target_pathname, SUSFS_MAX_LEN_PATHNAME - 1);
	INIT_LIST_HEAD(&new_list->list);
	mutex_lock(&susfs_mutex_lock_sus_path);
	list_add_tail(&new_list->list, &LH_SUS_PATH_LOOP);
	mutex_unlock(&susfs_mutex_lock_sus_path);
	SUSFS_LOGI("target_pathname: '%s', added to LH_SUS_PATH_LOOP\n", new_list->target_pathname);
	info.err = 0;
out_copy_to_user:
	if (copy_to_user(&((struct st_susfs_sus_path __user *)*user_info)->err, &info.err, sizeof(info.err))) {
		info.err = -EFAULT;
	}
	SUSFS_LOGI("CMD_SUSFS_ADD_SUS_PATH_LOOP -> ret: %d\n", info.err);
}

static void susfs_run_sus_path_loop(void)
{
	struct st_susfs_sus_path_list *cursor = NULL;
	struct path path;
	struct inode *inode;
	struct fuse_inode *fi = NULL;
	const struct cred *saved = NULL;

	if (ksu_cred)
		saved = override_creds(ksu_cred);

	mutex_lock(&susfs_mutex_lock_sus_path);
	list_for_each_entry(cursor, &LH_SUS_PATH_LOOP, list) {
		if (!kern_path(cursor->target_pathname, 0, &path)) {
			inode = d_inode(path.dentry);
			if (!inode || !inode->i_mapping) {
				path_put(&path);
				continue;
			}
			if (inode->i_sb->s_magic == FUSE_SUPER_MAGIC) {
				fi = get_fuse_inode(inode);
				if (!fi || !fi->inode.i_mapping) {
					path_put(&path);
					continue;
				}
				set_bit(AS_FLAGS_SUS_PATH, &fi->inode.i_mapping->flags);
				set_bit(AS_FLAGS_SUS_PATH, &inode->i_mapping->flags);
			} else {
				set_bit(AS_FLAGS_SUS_PATH, &inode->i_mapping->flags);
			}
			SUSFS_LOGI("re-flag AS_FLAGS_SUS_PATH on '%s'\n", cursor->target_pathname);
			path_put(&path);
		}
	}
	mutex_unlock(&susfs_mutex_lock_sus_path);

	if (saved)
		revert_creds(saved);
}

__attribute__((hot)) bool susfs_is_inode_sus_path(struct inode *inode)
{
	uid_t uid = current_uid().val % 100000;
	struct fuse_inode *fi = NULL;

	if (uid < 10000)
		return false;

	if (!inode || !inode->i_mapping)
		return false;

	if (inode->i_sb->s_magic == FUSE_SUPER_MAGIC) {
		fi = get_fuse_inode(inode);
		if (!fi || !fi->inode.i_mapping)
			return false;
		if (unlikely(test_bit(AS_FLAGS_SUS_PATH, &fi->inode.i_mapping->flags)))
			return true;
		return false;
	}

	if (unlikely(test_bit(AS_FLAGS_SUS_PATH, &inode->i_mapping->flags)))
		return true;

	return false;
}
#endif /* CONFIG_KSU_SUSFS_SUS_PATH */

/**************/
/* sus_kstat  */
/**************/
#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT
static DEFINE_MUTEX(susfs_mutex_lock_sus_kstat);
static DEFINE_HASHTABLE(SUS_KSTAT_HLIST, 14);

static int susfs_mark_inode_sus_kstat(char *target_pathname,
				      struct st_susfs_sus_kstat_hlist *new_entry,
				      bool is_update)
{
	struct path path;
	struct inode *inode = NULL;
	struct fuse_inode *fi = NULL;
	int err;

	err = kern_path(target_pathname, 0, &path);
	if (err) {
		SUSFS_LOGE("failed opening file '%s'\n", target_pathname);
		return err;
	}

	inode = d_inode(path.dentry);
	if (!inode || !inode->i_mapping) {
		SUSFS_LOGE("inode || inode->i_mapping is NULL\n");
		err = -ENOENT;
		goto out;
	}

	if (inode->i_sb->s_magic == FUSE_SUPER_MAGIC) {
		fi = get_fuse_inode(inode);
		if (!fi || !fi->inode.i_mapping) {
			SUSFS_LOGE("fi || fi->inode.i_mapping is NULL\n");
			err = -ENOENT;
			goto out;
		}
		if (is_update)
			new_entry->info.spoofed_size = inode->i_size;
		new_entry->is_fuse = true;
		new_entry->target_dev = fi->inode.i_sb->s_dev;
		set_bit(AS_FLAGS_SUS_KSTAT, &fi->inode.i_mapping->flags);
		set_bit(AS_FLAGS_SUS_KSTAT, &inode->i_mapping->flags);
		SUSFS_LOGI("marked AS_FLAGS_SUS_KSTAT (fuse) on '%s'\n", target_pathname);
		goto out;
	}

	if (is_update)
		new_entry->info.spoofed_size = inode->i_size;
	new_entry->is_fuse = false;
	new_entry->target_dev = inode->i_sb->s_dev;
	set_bit(AS_FLAGS_SUS_KSTAT, &inode->i_mapping->flags);
	SUSFS_LOGI("marked AS_FLAGS_SUS_KSTAT on '%s', ino: %lu\n",
			target_pathname, inode->i_ino);
out:
	path_put(&path);
	return err;
}

static void susfs_add_sus_kstat_common(void __user **user_info)
{
	struct st_susfs_sus_kstat info = {0};
	struct st_susfs_sus_kstat_hlist *new_entry, *tmp_entry;
	struct hlist_node *tmp_hlist_node;

	if (copy_from_user(&info, (struct st_susfs_sus_kstat __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	if (*info.target_pathname == '\0') {
		info.err = -EINVAL;
		goto out_copy_to_user;
	}

	new_entry = kzalloc(sizeof(struct st_susfs_sus_kstat_hlist), GFP_KERNEL);
	if (!new_entry) {
		info.err = -ENOMEM;
		goto out_copy_to_user;
	}

#if defined(__ARCH_WANT_STAT64) || defined(__ARCH_WANT_COMPAT_STAT64)
	info.spoofed_dev = huge_decode_dev(info.spoofed_dev);
#else
	info.spoofed_dev = old_decode_dev(info.spoofed_dev);
#endif

	new_entry->target_ino = info.target_ino;
	memcpy(&new_entry->info, &info, sizeof(info));

	mutex_lock(&susfs_mutex_lock_sus_kstat);
	hash_for_each_possible_safe(SUS_KSTAT_HLIST, tmp_entry, tmp_hlist_node, node, info.target_ino) {
		if (!strcmp(tmp_entry->info.target_pathname, info.target_pathname)) {
			info.err = susfs_mark_inode_sus_kstat(new_entry->info.target_pathname, new_entry, false);
			if (info.err) {
				mutex_unlock(&susfs_mutex_lock_sus_kstat);
				kfree(new_entry);
				goto out_copy_to_user;
			}
			new_entry->target_ino = info.target_ino;
			hash_del_rcu(&tmp_entry->node);
			hash_add_rcu(SUS_KSTAT_HLIST, &new_entry->node, info.target_ino);
			mutex_unlock(&susfs_mutex_lock_sus_kstat);
			synchronize_rcu();
			kfree(tmp_entry);
			info.err = 0;
			goto out_copy_to_user;
		}
	}

	info.err = susfs_mark_inode_sus_kstat(new_entry->info.target_pathname, new_entry, false);
	if (info.err) {
		mutex_unlock(&susfs_mutex_lock_sus_kstat);
		kfree(new_entry);
		goto out_copy_to_user;
	}
	new_entry->target_ino = info.target_ino;
	hash_add_rcu(SUS_KSTAT_HLIST, &new_entry->node, info.target_ino);
	mutex_unlock(&susfs_mutex_lock_sus_kstat);
	info.err = 0;

out_copy_to_user:
	if (copy_to_user(&((struct st_susfs_sus_kstat __user *)*user_info)->err, &info.err, sizeof(info.err)))
		info.err = -EFAULT;
	SUSFS_LOGI("CMD_SUSFS_ADD_SUS_KSTAT -> ret: %d\n", info.err);
}

void susfs_add_sus_kstat(void __user **user_info)
{
	susfs_add_sus_kstat_common(user_info);
}

void susfs_update_sus_kstat(void __user **user_info)
{
	struct st_susfs_sus_kstat info = {0};
	struct st_susfs_sus_kstat_hlist *new_entry, *tmp_entry;
	struct hlist_node *tmp_hlist_node;
	int bkt;

	if (copy_from_user(&info, (struct st_susfs_sus_kstat __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	new_entry = kzalloc(sizeof(struct st_susfs_sus_kstat_hlist), GFP_KERNEL);
	if (!new_entry) {
		info.err = -ENOMEM;
		goto out_copy_to_user;
	}

	mutex_lock(&susfs_mutex_lock_sus_kstat);
	hash_for_each_safe(SUS_KSTAT_HLIST, bkt, tmp_hlist_node, tmp_entry, node) {
		if (!strcmp(tmp_entry->info.target_pathname, info.target_pathname)) {
			memcpy(&new_entry->info, &tmp_entry->info, sizeof(tmp_entry->info));
			new_entry->info.target_ino = info.target_ino;
			new_entry->target_ino = info.target_ino;
			new_entry->is_fuse = tmp_entry->is_fuse;
			info.err = susfs_mark_inode_sus_kstat(new_entry->info.target_pathname, new_entry, true);
			if (info.err) {
				mutex_unlock(&susfs_mutex_lock_sus_kstat);
				kfree(new_entry);
				goto out_copy_to_user;
			}
			hash_del_rcu(&tmp_entry->node);
			hash_add_rcu(SUS_KSTAT_HLIST, &new_entry->node, info.target_ino);
			mutex_unlock(&susfs_mutex_lock_sus_kstat);
			synchronize_rcu();
			kfree(tmp_entry);
			info.err = 0;
			goto out_copy_to_user;
		}
	}
	mutex_unlock(&susfs_mutex_lock_sus_kstat);
	kfree(new_entry);
	info.err = -ENOENT;

out_copy_to_user:
	if (copy_to_user(&((struct st_susfs_sus_kstat __user *)*user_info)->err, &info.err, sizeof(info.err)))
		info.err = -EFAULT;
	SUSFS_LOGI("CMD_SUSFS_UPDATE_SUS_KSTAT -> ret: %d\n", info.err);
}

/* Called from vfs_getattr_nosec() after attributes are filled (app uid only). */
void susfs_sus_kstat_spoof_inode(struct inode *inode, struct kstat *stat)
{
	struct st_susfs_sus_kstat_hlist *entry = NULL;
	struct fuse_inode *fi = NULL;
	unsigned long target_ino;
	dev_t target_dev;
	bool is_fuse = false;

	if (!inode || !stat)
		return;

	/* Upstream spoofs kstat for app processes only (uid >= 10000). */
	if (!susfs_is_current_app_uid())
		return;

	if (inode->i_sb->s_magic == FUSE_SUPER_MAGIC) {
		fi = get_fuse_inode(inode);
		if (!fi || !fi->inode.i_mapping)
			return;
		target_ino = fi->inode.i_ino;
		target_dev = fi->inode.i_sb->s_dev;
		is_fuse = true;
	} else {
		if (!inode->i_mapping)
			return;
		target_ino = inode->i_ino;
		target_dev = inode->i_sb->s_dev;
	}

	rcu_read_lock();
	hash_for_each_possible_rcu(SUS_KSTAT_HLIST, entry, node, target_ino) {
		if (entry->target_dev == target_dev && entry->is_fuse == is_fuse) {
			SUSFS_LOGI("spoofing kstat, target_ino: %lu, target_dev: %u\n",
					target_ino, target_dev);
			if (entry->info.flags & KSTAT_SPOOF_INO)
				stat->ino = entry->info.spoofed_ino;
			if (entry->info.flags & KSTAT_SPOOF_DEV)
				stat->dev = entry->info.spoofed_dev;
			if (entry->info.flags & KSTAT_SPOOF_NLINK)
				stat->nlink = entry->info.spoofed_nlink;
			if (entry->info.flags & KSTAT_SPOOF_SIZE)
				stat->size = entry->info.spoofed_size;
			if (entry->info.flags & KSTAT_SPOOF_ATIME_TV_SEC)
				stat->atime.tv_sec = entry->info.spoofed_atime_tv_sec;
			if (entry->info.flags & KSTAT_SPOOF_ATIME_TV_NSEC)
				stat->atime.tv_nsec = entry->info.spoofed_atime_tv_nsec;
			if (entry->info.flags & KSTAT_SPOOF_MTIME_TV_SEC)
				stat->mtime.tv_sec = entry->info.spoofed_mtime_tv_sec;
			if (entry->info.flags & KSTAT_SPOOF_MTIME_TV_NSEC)
				stat->mtime.tv_nsec = entry->info.spoofed_mtime_tv_nsec;
			if (entry->info.flags & KSTAT_SPOOF_CTIME_TV_SEC)
				stat->ctime.tv_sec = entry->info.spoofed_ctime_tv_sec;
			if (entry->info.flags & KSTAT_SPOOF_CTIME_TV_NSEC)
				stat->ctime.tv_nsec = entry->info.spoofed_ctime_tv_nsec;
			if (entry->info.flags & KSTAT_SPOOF_BLKSIZE)
				stat->blksize = entry->info.spoofed_blksize;
			if (entry->info.flags & KSTAT_SPOOF_BLOCKS)
				stat->blocks = entry->info.spoofed_blocks;
			rcu_read_unlock();
			return;
		}
	}
	rcu_read_unlock();
}
#endif /* CONFIG_KSU_SUSFS_SUS_KSTAT */

/**************/
/* spoof_uname */
/**************/
#ifdef CONFIG_KSU_SUSFS_SPOOF_UNAME
static struct st_susfs_uname my_uname = {0};
static DEFINE_SEQLOCK(susfs_uname_seqlock);
static bool susfs_is_uname_spoof_buffer_set = false;

void susfs_set_uname(void __user **user_info)
{
	struct st_susfs_uname info = {0};

	if (copy_from_user(&info, (struct st_susfs_uname __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	if (*info.release == '\0' || *info.version == '\0') {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	write_seqlock(&susfs_uname_seqlock);
	if (!strcmp(info.release, "default")) {
		strscpy(my_uname.release, utsname()->release, __NEW_UTS_LEN);
	} else {
		strscpy(my_uname.release, info.release, __NEW_UTS_LEN);
	}
	if (!strcmp(info.version, "default")) {
		strscpy(my_uname.version, utsname()->version, __NEW_UTS_LEN);
	} else {
		strscpy(my_uname.version, info.version, __NEW_UTS_LEN);
	}
	write_sequnlock(&susfs_uname_seqlock);

	susfs_is_uname_spoof_buffer_set = true;

	SUSFS_LOGI("set spoofed release: '%s', version: '%s'\n",
			my_uname.release, my_uname.version);

	info.err = 0;
out_copy_to_user:
	if (copy_to_user(&((struct st_susfs_uname __user *)*user_info)->err, &info.err, sizeof(info.err)))
		info.err = -EFAULT;
	SUSFS_LOGI("CMD_SUSFS_SET_UNAME -> ret: %d\n", info.err);
}

void susfs_spoof_uname(struct new_utsname *tmp)
{
	unsigned seq;

	if (!susfs_is_uname_spoof_buffer_set)
		return;

	do {
		seq = read_seqbegin(&susfs_uname_seqlock);
		strscpy(tmp->release, my_uname.release, __NEW_UTS_LEN);
		strscpy(tmp->version, my_uname.version, __NEW_UTS_LEN);
	} while (read_seqretry(&susfs_uname_seqlock, seq));
}
#endif /* CONFIG_KSU_SUSFS_SPOOF_UNAME */

/* enable_log */
#ifdef CONFIG_KSU_SUSFS_ENABLE_LOG
void susfs_enable_log(void __user **user_info)
{
	struct st_susfs_log info = {0};

	if (copy_from_user(&info, (struct st_susfs_log __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	susfs_is_log_enabled = info.enabled;
	info.err = 0;
out_copy_to_user:
	if (copy_to_user(&((struct st_susfs_log __user *)*user_info)->err, &info.err, sizeof(info.err)))
		info.err = -EFAULT;
}
#endif /* CONFIG_KSU_SUSFS_ENABLE_LOG */

/* sus_mount */
#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
bool susfs_is_hide_sus_mnts_for_non_su_procs_enabled = false;

void susfs_set_hide_sus_mnts_for_non_su_procs(void __user **user_info)
{
	struct st_susfs_hide_sus_mnts_for_non_su_procs info = {0};

	if (copy_from_user(&info, (struct st_susfs_hide_sus_mnts_for_non_su_procs __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	susfs_is_hide_sus_mnts_for_non_su_procs_enabled = info.enabled;
	SUSFS_LOGI("susfs_is_hide_sus_mnts_for_non_su_procs_enabled: %d\n", info.enabled);
	info.err = 0;
out_copy_to_user:
	if (copy_to_user(&((struct st_susfs_hide_sus_mnts_for_non_su_procs __user *)*user_info)->err, &info.err, sizeof(info.err)))
		info.err = -EFAULT;
	SUSFS_LOGI("CMD_SUSFS_HIDE_SUS_MNTS_FOR_NON_SU_PROCS -> ret: %d\n", info.err);
}
#endif /* CONFIG_KSU_SUSFS_SUS_MOUNT */

/* spoof_cmdline_or_bootconfig */
#ifdef CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG
static char *fake_cmdline_or_bootconfig = NULL;
static bool susfs_is_fake_cmdline_or_bootconfig_set = false;
static DEFINE_MUTEX(susfs_mutex_lock_cmdline_or_bootconfig);

void susfs_set_cmdline_or_bootconfig(void __user **user_info)
{
	struct st_susfs_spoof_cmdline_or_bootconfig *info;
	int err = 0;

	info = kzalloc(sizeof(*info), GFP_KERNEL);
	if (!info) {
		err = -ENOMEM;
		if (copy_to_user(&((struct st_susfs_spoof_cmdline_or_bootconfig __user *)*user_info)->err, &err, sizeof(err)))
			err = -EFAULT;
		return;
	}

	if (copy_from_user(info, (struct st_susfs_spoof_cmdline_or_bootconfig __user *)*user_info, sizeof(*info))) {
		err = -EFAULT;
		goto out_copy_to_user;
	}

	info->fake_cmdline_or_bootconfig[SUSFS_FAKE_CMDLINE_OR_BOOTCONFIG_SIZE - 1] = '\0';
	if (*info->fake_cmdline_or_bootconfig == '\0') {
		err = -EINVAL;
		goto out_copy_to_user;
	}

	mutex_lock(&susfs_mutex_lock_cmdline_or_bootconfig);
	if (!fake_cmdline_or_bootconfig) {
		fake_cmdline_or_bootconfig = kzalloc(SUSFS_FAKE_CMDLINE_OR_BOOTCONFIG_SIZE, GFP_KERNEL);
		if (!fake_cmdline_or_bootconfig) {
			mutex_unlock(&susfs_mutex_lock_cmdline_or_bootconfig);
			err = -ENOMEM;
			goto out_copy_to_user;
		}
	}
	strscpy(fake_cmdline_or_bootconfig, info->fake_cmdline_or_bootconfig,
		SUSFS_FAKE_CMDLINE_OR_BOOTCONFIG_SIZE - 1);
	susfs_is_fake_cmdline_or_bootconfig_set = true;
	mutex_unlock(&susfs_mutex_lock_cmdline_or_bootconfig);

	err = 0;
out_copy_to_user:
	if (copy_to_user(&((struct st_susfs_spoof_cmdline_or_bootconfig __user *)*user_info)->err, &err, sizeof(err)))
		err = -EFAULT;
	kfree(info);
	SUSFS_LOGI("CMD_SUSFS_SET_CMDLINE_OR_BOOTCONFIG -> ret: %d\n", err);
}

/* Returns 0 (and writes the fake cmdline) once a fake cmdline has been set. */
int susfs_spoof_cmdline_or_bootconfig(struct seq_file *m)
{
	if (!susfs_is_fake_cmdline_or_bootconfig_set || !fake_cmdline_or_bootconfig)
		return -ENOENT;
	seq_puts(m, fake_cmdline_or_bootconfig);
	return 0;
}
#endif /* CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG */

/* sus_map */
#ifdef CONFIG_KSU_SUSFS_SUS_MAP
void susfs_add_sus_map(void __user **user_info)
{
	struct st_susfs_sus_map info = {0};
	struct path path;
	struct inode *inode = NULL;

	if (copy_from_user(&info, (struct st_susfs_sus_map __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	if (*info.target_pathname == '\0') {
		info.err = -EINVAL;
		goto out_copy_to_user;
	}

	info.err = kern_path(info.target_pathname, LOOKUP_FOLLOW, &path);
	if (info.err) {
		SUSFS_LOGE("failed opening file '%s'\n", info.target_pathname);
		goto out_copy_to_user;
	}

	inode = d_inode(path.dentry);
	if (!inode || !inode->i_mapping) {
		SUSFS_LOGE("inode || inode->i_mapping is NULL\n");
		info.err = -ENOENT;
		goto out_path_put_path;
	}

	set_bit(AS_FLAGS_SUS_MAP, &inode->i_mapping->flags);
	SUSFS_LOGI("pathname: '%s', is flagged as AS_FLAGS_SUS_MAP\n", info.target_pathname);
	info.err = 0;
out_path_put_path:
	path_put(&path);
out_copy_to_user:
	if (copy_to_user(&((struct st_susfs_sus_map __user *)*user_info)->err, &info.err, sizeof(info.err)))
		info.err = -EFAULT;
	SUSFS_LOGI("CMD_SUSFS_ADD_SUS_MAP -> ret: %d\n", info.err);
}
#endif /* CONFIG_KSU_SUSFS_SUS_MAP */

/* open_redirect (phase 1: open/openat/execve redirect via do_filp_open only) */
#ifdef CONFIG_KSU_SUSFS_OPEN_REDIRECT
struct susfs_open_redirect_entry {
	struct list_head list;
	unsigned long target_ino;
	dev_t target_dev;
	char target_pathname[SUSFS_MAX_LEN_PATHNAME];
	char redirected_pathname[SUSFS_MAX_LEN_PATHNAME];
	int uid_scheme;
};

static LIST_HEAD(susfs_open_redirect_list);
static DEFINE_MUTEX(susfs_mutex_lock_open_redirect);
bool susfs_open_redirect_active = false;

static bool susfs_open_redirect_scheme_match(int uid_scheme)
{
	switch (uid_scheme) {
	case UID_NON_APP_PROC:
		return (current_uid().val % 100000) < 10000;
	case UID_ROOT_PROC_EXCEPT_SU_PROC:
		return current_uid().val == 0 && !susfs_is_current_ksu_domain();
	case UID_NON_SU_PROC:
		return !susfs_is_current_ksu_domain();
	case UID_UMOUNTED_APP_PROC:
		return susfs_is_current_proc_umounted_app();
	case UID_UMOUNTED_PROC:
		return susfs_is_current_proc_umounted();
	default:
		return false;
	}
}

void susfs_add_open_redirect(void __user **user_info)
{
	struct st_susfs_open_redirect info = {0};
	struct path target_path, redirected_path;
	struct inode *target_inode = NULL, *redirected_inode = NULL;
	struct susfs_open_redirect_entry *new_entry = NULL, *tmp = NULL, *next = NULL;

	if (copy_from_user(&info, (struct st_susfs_open_redirect __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	if (*info.target_pathname == '\0' || *info.redirected_pathname == '\0') {
		info.err = -EINVAL;
		SUSFS_LOGE("target_pathname or redirected_pathname cannot be empty\n");
		goto out_copy_to_user;
	}

	if (info.uid_scheme < UID_NON_APP_PROC || info.uid_scheme > UID_UMOUNTED_PROC) {
		info.err = -EINVAL;
		SUSFS_LOGE("invalid uid scheme: %d\n", info.uid_scheme);
		goto out_copy_to_user;
	}

	info.err = kern_path(info.redirected_pathname, 0, &redirected_path);
	if (info.err) {
		SUSFS_LOGE("failed opening redirected file '%s'\n", info.redirected_pathname);
		goto out_copy_to_user;
	}

	info.err = kern_path(info.target_pathname, 0, &target_path);
	if (info.err) {
		SUSFS_LOGE("failed opening target file '%s'\n", info.target_pathname);
		goto out_path_put_redirected;
	}

	redirected_inode = d_inode(redirected_path.dentry);
	target_inode = d_inode(target_path.dentry);
	if (!redirected_inode || !redirected_inode->i_mapping) {
		info.err = -ENOENT;
		goto out_path_put_target;
	}
	if (!target_inode || !target_inode->i_mapping) {
		info.err = -ENOENT;
		goto out_path_put_target;
	}

	if (redirected_inode->i_sb->s_magic == FUSE_SUPER_MAGIC ||
	    target_inode->i_sb->s_magic == FUSE_SUPER_MAGIC) {
		SUSFS_LOGE("FUSE fs is not supported for open_redirect feature\n");
		info.err = -EINVAL;
		goto out_path_put_target;
	}

	new_entry = kzalloc(sizeof(*new_entry), GFP_KERNEL);
	if (!new_entry) {
		info.err = -ENOMEM;
		goto out_path_put_target;
	}

	new_entry->target_ino = target_inode->i_ino;
	new_entry->target_dev = target_inode->i_sb->s_dev;
	strscpy(new_entry->target_pathname, info.target_pathname, SUSFS_MAX_LEN_PATHNAME - 1);
	strscpy(new_entry->redirected_pathname, info.redirected_pathname, SUSFS_MAX_LEN_PATHNAME - 1);
	new_entry->uid_scheme = info.uid_scheme;

	mutex_lock(&susfs_mutex_lock_open_redirect);
	list_for_each_entry_safe(tmp, next, &susfs_open_redirect_list, list) {
		if (tmp->target_ino == new_entry->target_ino &&
		    tmp->target_dev == new_entry->target_dev) {
			list_del(&tmp->list);
			kfree(tmp);
		}
	}
	list_add_tail(&new_entry->list, &susfs_open_redirect_list);
	susfs_open_redirect_active = true;
	mutex_unlock(&susfs_mutex_lock_open_redirect);

	SUSFS_LOGI("added open_redirect '%s' -> '%s', uid_scheme: %d\n",
		   new_entry->target_pathname, new_entry->redirected_pathname, new_entry->uid_scheme);
	info.err = 0;
out_path_put_target:
	path_put(&target_path);
out_path_put_redirected:
	path_put(&redirected_path);
out_copy_to_user:
	if (copy_to_user(&((struct st_susfs_open_redirect __user *)*user_info)->err, &info.err, sizeof(info.err)))
		info.err = -EFAULT;
	SUSFS_LOGI("CMD_SUSFS_ADD_OPEN_REDIRECT -> ret: %d\n", info.err);
}

/*
 * Called from do_filp_open() after resolving the original pathname.  If the
 * target inode matches an entry and the current process satisfies its uid
 * scheme, copies the redirect path into buf and returns true.
 */
bool susfs_open_redirect_find(struct inode *inode, char *buf, size_t buflen)
{
	struct susfs_open_redirect_entry *entry;
	bool found = false;

	if (!inode || !inode->i_sb || !buf || !buflen)
		return false;

	mutex_lock(&susfs_mutex_lock_open_redirect);
	list_for_each_entry(entry, &susfs_open_redirect_list, list) {
		if (entry->target_ino == inode->i_ino &&
		    entry->target_dev == inode->i_sb->s_dev) {
			if (susfs_open_redirect_scheme_match(entry->uid_scheme)) {
				strscpy(buf, entry->redirected_pathname, buflen - 1);
				found = true;
			}
			break;
		}
	}
	mutex_unlock(&susfs_mutex_lock_open_redirect);
	return found;
}
#endif /* CONFIG_KSU_SUSFS_OPEN_REDIRECT */

/* susfs avc log spoofing (P0: state only; no avc hooks) */
static bool susfs_is_avc_log_spoofing_enabled = false;

void susfs_set_avc_log_spoofing(void __user **user_info)
{
	struct st_susfs_avc_log_spoofing info = {0};

	if (copy_from_user(&info, (struct st_susfs_avc_log_spoofing __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	susfs_is_avc_log_spoofing_enabled = info.enabled;
	info.err = 0;
out_copy_to_user:
	if (copy_to_user(&((struct st_susfs_avc_log_spoofing __user *)*user_info)->err, &info.err, sizeof(info.err)))
		info.err = -EFAULT;
	SUSFS_LOGI("CMD_SUSFS_ENABLE_AVC_LOG_SPOOFING -> ret: %d\n", info.err);
}

/* get susfs enabled features */
static int copy_config_to_buf(const char *config_string, char *buf_ptr, size_t *copied_size, size_t bufsize)
{
	size_t tmp_size = strlen(config_string);

	*copied_size += tmp_size;
	if (*copied_size >= bufsize) {
		SUSFS_LOGE("bufsize is not big enough to hold the string.\n");
		return -EINVAL;
	}
	memcpy(buf_ptr, config_string, tmp_size);
	return 0;
}

void susfs_get_enabled_features(void __user **user_info)
{
	struct st_susfs_enabled_features *info = kzalloc(sizeof(struct st_susfs_enabled_features), GFP_KERNEL);
	char *buf_ptr = NULL;
	size_t copied_size = 0;
	int err = 0;

	if (!info) {
		err = -ENOMEM;
		if (copy_to_user(&((struct st_susfs_enabled_features __user *)*user_info)->err, &err, sizeof(err)))
			err = -EFAULT;
		return;
	}

	if (copy_from_user(info, (struct st_susfs_enabled_features __user *)*user_info, sizeof(struct st_susfs_enabled_features))) {
		info->err = -EFAULT;
		goto out_copy_to_user;
	}

	buf_ptr = info->enabled_features;

#ifdef CONFIG_KSU_SUSFS_SUS_PATH
	info->err = copy_config_to_buf("CONFIG_KSU_SUSFS_SUS_PATH\n", buf_ptr, &copied_size, SUSFS_ENABLED_FEATURES_SIZE);
	if (info->err) goto out_copy_to_user;
	buf_ptr = info->enabled_features + copied_size;
#endif
#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
	info->err = copy_config_to_buf("CONFIG_KSU_SUSFS_SUS_MOUNT\n", buf_ptr, &copied_size, SUSFS_ENABLED_FEATURES_SIZE);
	if (info->err) goto out_copy_to_user;
	buf_ptr = info->enabled_features + copied_size;
#endif
#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT
	info->err = copy_config_to_buf("CONFIG_KSU_SUSFS_SUS_KSTAT\n", buf_ptr, &copied_size, SUSFS_ENABLED_FEATURES_SIZE);
	if (info->err) goto out_copy_to_user;
	buf_ptr = info->enabled_features + copied_size;
#endif
#ifdef CONFIG_KSU_SUSFS_SPOOF_UNAME
	info->err = copy_config_to_buf("CONFIG_KSU_SUSFS_SPOOF_UNAME\n", buf_ptr, &copied_size, SUSFS_ENABLED_FEATURES_SIZE);
	if (info->err) goto out_copy_to_user;
	buf_ptr = info->enabled_features + copied_size;
#endif
#ifdef CONFIG_KSU_SUSFS_ENABLE_LOG
	info->err = copy_config_to_buf("CONFIG_KSU_SUSFS_ENABLE_LOG\n", buf_ptr, &copied_size, SUSFS_ENABLED_FEATURES_SIZE);
	if (info->err) goto out_copy_to_user;
	buf_ptr = info->enabled_features + copied_size;
#endif
#ifdef CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS
	info->err = copy_config_to_buf("CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS\n", buf_ptr, &copied_size, SUSFS_ENABLED_FEATURES_SIZE);
	if (info->err) goto out_copy_to_user;
	buf_ptr = info->enabled_features + copied_size;
#endif
#ifdef CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG
	info->err = copy_config_to_buf("CONFIG_KSU_SUSFS_SPOOF_CMDLINE_OR_BOOTCONFIG\n", buf_ptr, &copied_size, SUSFS_ENABLED_FEATURES_SIZE);
	if (info->err) goto out_copy_to_user;
	buf_ptr = info->enabled_features + copied_size;
#endif
#ifdef CONFIG_KSU_SUSFS_OPEN_REDIRECT
	info->err = copy_config_to_buf("CONFIG_KSU_SUSFS_OPEN_REDIRECT\n", buf_ptr, &copied_size, SUSFS_ENABLED_FEATURES_SIZE);
	if (info->err) goto out_copy_to_user;
	buf_ptr = info->enabled_features + copied_size;
#endif
#ifdef CONFIG_KSU_SUSFS_SUS_MAP
	info->err = copy_config_to_buf("CONFIG_KSU_SUSFS_SUS_MAP\n", buf_ptr, &copied_size, SUSFS_ENABLED_FEATURES_SIZE);
	if (info->err) goto out_copy_to_user;
	buf_ptr = info->enabled_features + copied_size;
#endif

	info->err = 0;
out_copy_to_user:
	if (copy_to_user((struct st_susfs_enabled_features __user *)*user_info, info, sizeof(struct st_susfs_enabled_features)))
		info->err = -EFAULT;
	kfree(info);
}

/* show_variant */
void susfs_show_variant(void __user **user_info)
{
	struct st_susfs_variant info = {0};

	if (copy_from_user(&info, (struct st_susfs_variant __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	strscpy(info.susfs_variant, SUSFS_VARIANT, SUSFS_MAX_VARIANT_BUFSIZE - 1);
	info.err = 0;
out_copy_to_user:
	if (copy_to_user((struct st_susfs_variant __user *)*user_info, &info, sizeof(info)))
		info.err = -EFAULT;
}

/* show version */
void susfs_show_version(void __user **user_info)
{
	struct st_susfs_version info = {0};

	if (copy_from_user(&info, (struct st_susfs_version __user *)*user_info, sizeof(info))) {
		info.err = -EFAULT;
		goto out_copy_to_user;
	}

	strscpy(info.susfs_version, SUSFS_VERSION, SUSFS_MAX_VERSION_BUFSIZE - 1);
	info.err = 0;
out_copy_to_user:
	if (copy_to_user((struct st_susfs_version __user *)*user_info, &info, sizeof(info)))
		info.err = -EFAULT;
}

/* P0: sdcard monitor not implemented (no fsnotify/mount-id compat) */
void susfs_start_sdcard_monitor_fn(void)
{
	SUSFS_LOGI("sdcard monitor not implemented in P0\n");
}

/* deferred extra works scheduled after do_umount in ksu_handle_setuid() */
struct work_struct susfs_extra_works;

static void susfs_run_extra_works(struct work_struct *work)
{
	if (!ksu_cred)
		return;
#ifdef CONFIG_KSU_SUSFS_SUS_PATH
	susfs_run_sus_path_loop();
#endif
}

void susfs_init(void)
{
	SUSFS_LOGI("Initializing susfs_extra_works\n");
	INIT_WORK(&susfs_extra_works, susfs_run_extra_works);
	pr_info("susfs: initialized! version: " SUSFS_VERSION " (3.18 P0)\n");
}
