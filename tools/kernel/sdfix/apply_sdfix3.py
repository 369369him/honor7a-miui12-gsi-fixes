#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sdfix3: make the EMUI8 sdcardfs tolerate Android 10 / MIUI mount options.

Root cause (confirmed from 8 BFM AP_PANIC kmsg logs):
  MIUI's `sdcard` daemon passes `default_normal` and `unshared_obb`, which this
  3.18 kernel's sdcardfs does NOT have in sdcardfs_tokens.  parse_options()
  therefore hits the `default:` branch and returns -EINVAL -> "invalid options".
  The sdcard daemon then retries with a reduced option set.  The retry succeeds
  ("mounted on top of /data/media type f2fs") but by then the superblock's
  SELinux blob is already in a bad state, so selinux_set_mnt_opts() dereferences
  a garbage sbsec->sb (observed x2 = 0x00000006000003f7, fault at +0x60 =
  0x600000457) -> AP panic.

Fix: accept and ignore the two unknown-but-harmless options so the FIRST mount
attempt succeeds and no retry ever happens.  sdfix2's NULL/garbage guard in
security/selinux/hooks.c stays as a second line of defence.

Idempotent: safe to re-run.
"""
import sys
import shutil
import re

TARGET = "fs/sdcardfs/main.c"

ENUM_OLD = """\tOpt_gid_derivation,
\tOpt_err,
};"""

ENUM_NEW = """\tOpt_gid_derivation,
\t/* sdfix3: options Android 10 / MIUI sdcard passes that 3.18 sdcardfs lacks.
\t * Accepting them makes the first mount succeed, so the daemon never retries
\t * and the SELinux superblock blob never goes bad. */
\tOpt_default_normal,
\tOpt_unshared_obb,
\tOpt_err,
};"""

TABLE_OLD = """\t{Opt_gid_derivation, "derive_gid"},
\t{Opt_reserved_mb, "reserved_mb=%u"},
\t{Opt_err, NULL}
};"""

TABLE_NEW = """\t{Opt_gid_derivation, "derive_gid"},
\t{Opt_reserved_mb, "reserved_mb=%u"},
\t/* sdfix3: tolerated no-op options (see enum comment) */
\t{Opt_default_normal, "default_normal"},
\t{Opt_unshared_obb, "unshared_obb"},
\t{Opt_err, NULL}
};"""

CASE_OLD = """\t\tcase Opt_gid_derivation:
\t\t\topts->gid_derivation = true;
\t\t\tbreak;
\t\t/* unknown option */"""

CASE_NEW = """\t\tcase Opt_gid_derivation:
\t\t\topts->gid_derivation = true;
\t\t\tbreak;
\t\tcase Opt_default_normal:
\t\t\t/* sdfix3: accepted and ignored; semantics already default */
\t\t\tbreak;
\t\tcase Opt_unshared_obb:
\t\t\t/* sdfix3: accepted and ignored; this kernel has no obb split */
\t\t\tbreak;
\t\t/* unknown option */"""


def apply(src_root):
    path = "%s/%s" % (src_root.rstrip("/"), TARGET)
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()

    if "sdfix3" in text:
        print("SKIP: sdfix3 already applied to %s" % path)
        return 0

    for name, old, new in (
        ("enum", ENUM_OLD, ENUM_NEW),
        ("token table", TABLE_OLD, TABLE_NEW),
        ("switch case", CASE_OLD, CASE_NEW),
    ):
        if old not in text:
            print("FAIL: %s anchor not found in %s" % (name, path))
            return 1
        text = text.replace(old, new, 1)
        print("OK: patched %s" % name)

    shutil.copyfile(path, path + ".pre_sdfix3")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    print("DONE: %s patched (backup: %s.pre_sdfix3)" % (path, path))
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("usage: apply_sdfix3.py <kernel-src-root>")
        sys.exit(2)
    sys.exit(apply(sys.argv[1]))
