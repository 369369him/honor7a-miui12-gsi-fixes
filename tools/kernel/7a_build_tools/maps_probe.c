/*
 * maps_probe.c —— 无 libc 的 aarch64 静态探针（供 SUS_MAP 验证）
 *
 * 为什么不用 stdio：7A 的内核工具链 aarch64-linux-android-4.9 只有裸 gcc/ld，
 * 没有 sysroot 头文件（stdio.h 不存在），所以这里直接走 aarch64 裸系统调用，
 * 用 -ffreestanding -nostdlib -static 编译。
 *
 * 用法: maps_probe [目标文件路径]   （默认 /data/local/tmp/susmap_test.bin）
 *   1) open + mmap(MAP_PRIVATE, 4096) 目标文件并触碰第一字节
 *   2) 读 /proc/self/maps 按行扫描，命中包含目标路径的行就打印 "MAP_HIT: <整行>"
 *   3) 最后打印 MAPS_TOTAL_LINES=<总行数> 和 MAP_HIT_COUNT=<命中数>
 * 退出码: 0 正常；2 open 目标失败；3 mmap 失败；4 读 maps 失败/为空
 */
typedef unsigned long size_t;
typedef long ssize_t;

#define SYS_openat     56
#define SYS_close      57
#define SYS_read       63
#define SYS_write      64
#define SYS_mmap       222
#define SYS_exit_group 94

#define AT_FDCWD (-100)
#define O_RDONLY 0
#define PROT_READ 1
#define PROT_WRITE 2
#define MAP_PRIVATE 0x02

static inline long sys6(long n, long a0, long a1, long a2, long a3, long a4, long a5)
{
	register long x8 __asm__("x8") = n;
	register long x0 __asm__("x0") = a0;
	register long x1 __asm__("x1") = a1;
	register long x2 __asm__("x2") = a2;
	register long x3 __asm__("x3") = a3;
	register long x4 __asm__("x4") = a4;
	register long x5 __asm__("x5") = a5;
	__asm__ volatile("svc #0"
			 : "+r"(x0)
			 : "r"(x1), "r"(x2), "r"(x3), "r"(x4), "r"(x5), "r"(x8)
			 : "memory", "cc");
	return x0;
}

static long sys_open(const char *path, long flags)
{
	return sys6(SYS_openat, AT_FDCWD, (long)path, flags, 0, 0, 0);
}
static long sys_read(long fd, void *buf, long n)
{
	return sys6(SYS_read, fd, (long)buf, n, 0, 0, 0);
}
static long sys_write(long fd, const void *buf, long n)
{
	return sys6(SYS_write, fd, (long)buf, n, 0, 0, 0);
}
static void sys_close(long fd)
{
	sys6(SYS_close, fd, 0, 0, 0, 0, 0);
}
static long sys_mmap(long addr, long len, long prot, long flags, long fd, long off)
{
	return sys6(SYS_mmap, addr, len, prot, flags, fd, off);
}
static void sys_exit(int code)
{
	sys6(SYS_exit_group, code, 0, 0, 0, 0, 0);
	for (;;)
		;
}

/* gcc 可能把循环优化成对 memcpy/memset 的调用，这里自备；
 * 用 volatile 指针防止 gcc 把这两个函数自身又识别成 memset/memcpy 形成自递归 */
void *memcpy(void *d, const void *s, size_t n)
{
	volatile char *p = (volatile char *)d;
	const volatile char *q = (const volatile char *)s;
	while (n--)
		*p++ = *q++;
	return d;
}
void *memset(void *d, int c, size_t n)
{
	volatile char *p = (volatile char *)d;
	while (n--)
		*p++ = (char)c;
	return d;
}

static size_t s_len(const char *s)
{
	size_t n = 0;
	while (s[n])
		n++;
	return n;
}

static void out_str(const char *s)
{
	sys_write(1, s, (long)s_len(s));
}

static void out_num(const char *prefix, unsigned long v)
{
	char buf[64];
	size_t p = 0, i, len = s_len(prefix);
	char digits[24];
	size_t nd = 0;

	while (prefix[p] && p < sizeof(buf) - 2) {
		buf[p] = prefix[p];
		p++;
	}
	if (v == 0) {
		digits[nd++] = '0';
	} else {
		while (v > 0) {
			digits[nd++] = (char)('0' + (v % 10));
			v /= 10;
		}
	}
	for (i = 0; i < nd; i++)
		buf[p++] = digits[nd - 1 - i];
	buf[p++] = '\n';
	(void)len;
	sys_write(1, buf, (long)p);
}

static int contains(const char *hay, size_t hlen, const char *needle, size_t nlen)
{
	size_t i, j;

	if (nlen == 0 || hlen < nlen)
		return 0;
	for (i = 0; i + nlen <= hlen; i++) {
		j = 0;
		while (j < nlen && hay[i + j] == needle[j])
			j++;
		if (j == nlen)
			return 1;
	}
	return 0;
}

static char maps_buf[262144];

static int probe_main(const char *target)
{
	long fd, mfd, n, total = 0, i, start, len;
	unsigned long lines = 0, hits = 0;
	unsigned long map;
	size_t tlen = s_len(target);

	fd = sys_open(target, O_RDONLY);
	if (fd < 0) {
		out_str("ERR: open target failed\n");
		return 2;
	}
	map = (unsigned long)sys_mmap(0, 4096, PROT_READ | PROT_WRITE,
				      MAP_PRIVATE, fd, 0);
	if (map > (unsigned long)-4096) {
		out_str("ERR: mmap failed\n");
		sys_close(fd);
		return 3;
	}
	/* 触碰一页，确保 VMA 已建立并驻留 */
	{
		volatile char *p = (volatile char *)map;
		volatile char c = p[0];
		(void)c;
	}

	mfd = sys_open("/proc/self/maps", O_RDONLY);
	if (mfd < 0) {
		out_str("ERR: open /proc/self/maps failed\n");
		return 4;
	}
	while (total < (long)sizeof(maps_buf) - 1) {
		n = sys_read(mfd, maps_buf + total,
			     (long)sizeof(maps_buf) - 1 - total);
		if (n <= 0)
			break;
		total += n;
	}
	sys_close(mfd);
	if (total <= 0) {
		out_str("ERR: read /proc/self/maps empty\n");
		return 4;
	}

	i = 0;
	while (i < total) {
		start = i;
		while (i < total && maps_buf[i] != '\n')
			i++;
		len = i - start;
		if (i < total)
			i++; /* skip '\n' */
		lines++;
		if (contains(maps_buf + start, (size_t)len, target, tlen)) {
			hits++;
			out_str("MAP_HIT: ");
			sys_write(1, maps_buf + start, len);
			out_str("\n");
		}
	}
	out_num("MAPS_TOTAL_LINES=", lines);
	out_num("MAP_HIT_COUNT=", hits);
	return 0;
}

void _start(void)
{
	unsigned long *sp;
	long argc;
	char **argv;
	const char *target = "/data/local/tmp/susmap_test.bin";

	__asm__ volatile("mov %0, sp" : "=r"(sp));
	argc = (long)sp[0];
	argv = (char **)(sp + 1);
	if (argc > 1 && argv[1])
		target = argv[1];
	sys_exit(probe_main(target));
}
