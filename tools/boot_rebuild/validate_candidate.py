#!/usr/bin/env python3
"""Stage C1 static validator for the staged Honeywell/Honor 7A ART boot image.

Read-only over PC copies of the candidate and input jars. Device-side layout and
oatdump checks are separate. Never writes to the device.
"""
import argparse
import hashlib
import os
import struct
import sys
import zipfile
import zlib

ORDER = [
    "/apex/com.android.runtime/javalib/core-oj.jar",
    "/apex/com.android.runtime/javalib/core-libart.jar",
    "/apex/com.android.runtime/javalib/okhttp.jar",
    "/apex/com.android.runtime/javalib/bouncycastle.jar",
    "/apex/com.android.runtime/javalib/apache-xml.jar",
    "/system/framework/QPerformance.jar",
    "/system/framework/UxPerformance.jar",
    "/system/framework/framework.jar",
    "/system/framework/ext.jar",
    "/system/framework/telephony-common.jar",
    "/system/framework/voip-common.jar",
    "/system/framework/ims-common.jar",
    "/system/framework/miuisdk@boot.jar",
    "/system/framework/miuisystemsdk@boot.jar",
    "/system/framework/android.test.base.jar",
    "/system/framework/tcmiface.jar",
    "/system/framework/WfdCommon.jar",
    "/system/framework/telephony-ext.jar",
    "/system/framework/com.qualcomm.qti.camera.jar",
    "/system/framework/qcom.fmradio.jar",
    "/system/framework/com.nxp.nfc.nq.jar",
]
EXPECTED_FEATURES = "a53,crc,-lse,-fp16,-dotprod"
ARM64_ENUM = 2
BASE = 0x70000000
PAGE = 4096
PATCHED_TELEPHONY_CRC = 0x2C1A1154
OLD_TELEPHONY_CRC = 0x95980356
OLD_TELEPHONY_OAT_CHECKSUM = 0x11757161


def align_up(x, a=PAGE):
    return (x + a - 1) // a * a


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_oat(path):
    d = open(path, "rb").read()
    o = d.find(b"oat\n170\x00")
    if o < 0:
        raise ValueError("OAT magic/version 170 not found")
    if o != 0x1000:
        raise ValueError("unexpected OAT header file offset 0x%x" % o)
    if d[:4] != b"\x7fELF":
        raise ValueError("OAT is not ELF")
    if d[4] != 2 or d[5] != 1:
        raise ValueError("OAT is not ELF64 little-endian")
    if struct.unpack_from("<H", d, 18)[0] != 183:
        raise ValueError("OAT ELF machine is not AArch64")
    f = struct.unpack_from("<11I", d, o + 8)
    (checksum, isa, feats, dex_count, dexoff, execoff, jni, generic_jni,
     imt, resolution, bridge) = f
    kvs_size = u32(d, o + 52)
    kv_bytes = d[o + 56:o + 56 + kvs_size]
    kvs = {}
    pos = 0
    while pos < len(kv_bytes):
        if kv_bytes[pos] == 0:
            if pos + 1 != len(kv_bytes):
                raise ValueError("non trailing bytes after KVS terminator")
            break
        end = kv_bytes.find(b"\x00", pos)
        if end < 0:
            raise ValueError("unterminated KVS key")
        key = kv_bytes[pos:end].decode("ascii")
        pos = end + 1
        end = kv_bytes.find(b"\x00", pos)
        if end < 0:
            raise ValueError("unterminated KVS value")
        val = kv_bytes[pos:end].decode("ascii")
        pos = end + 1
        if key in kvs:
            raise ValueError("duplicate KVS key " + key)
        kvs[key] = val
    # OatDexFile records are consecutive: u32 locsize + loc + 8*u32.
    recs = []
    p = o + dexoff
    for _ in range(dex_count):
        if p + 4 > len(d):
            raise ValueError("OatDexFile record outside file")
        n = u32(d, p)
        p += 4
        if n == 0 or n > 512 or p + n + 32 > len(d):
            raise ValueError("implausible OatDexFile location length %d" % n)
        loc = d[p:p + n].decode("ascii")
        p += n
        vals = struct.unpack_from("<8I", d, p)
        p += 32
        recs.append({"location": loc, "checksum": vals[0], "vals": vals})
    # ELF section offsets used to cross-check runtime address math.
    secs = []
    shoff = struct.unpack_from("<Q", d, 40)[0]
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", d, 58)
    for i in range(shnum):
        s = shoff + i * shentsize
        nameoff = u32(d, s)
        sh_type = u32(d, s + 4)
        sh_flags = struct.unpack_from("<Q", d, s + 8)[0]
        sh_addr, sh_offset, sh_size = struct.unpack_from("<QQQ", d, s + 16)
        secs.append({"nameoff": nameoff, "type": sh_type, "flags": sh_flags,
                     "addr": sh_addr, "offset": sh_offset, "size": sh_size})
    # Section names from .shstrtab section.
    shstr = secs[shstrndx]
    names = d[shstr["offset"]:shstr["offset"] + shstr["size"]]
    for s in secs:
        end = names.find(b"\x00", s["nameoff"])
        s["name"] = names[s["nameoff"]:end].decode("ascii", "replace")
    # ELF PT_LOAD segments: the runtime reservation for each OAT is the page-rounded
    # end of the highest loaded virtual address. NOBITS sections (.bss, and .dex when
    # the dex is extracted into the VDEX) reserve memory beyond the on-disk file size.
    phoff = struct.unpack_from("<Q", d, 32)[0]
    phentsize, phnum = struct.unpack_from("<HH", d, 54)
    loads = []
    for i in range(phnum):
        q = phoff + i * phentsize
        p_type, p_flags = struct.unpack_from("<II", d, q)
        p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_align = struct.unpack_from("<6Q", d, q + 8)
        if p_type == 1:  # PT_LOAD
            loads.append({"offset": p_offset, "vaddr": p_vaddr, "filesz": p_filesz,
                          "memsz": p_memsz, "flags": p_flags})
    loaded_top = max((x["vaddr"] + x["memsz"] for x in loads), default=0)
    return {
        "file": os.path.basename(path), "size": len(d), "magic": d[o:o + 4].decode(),
        "version": d[o + 4:o + 8], "checksum": checksum, "isa": isa, "features_bitmap": feats,
        "dex_count": dex_count, "oat_dex_files_offset": dexoff, "executable_offset": execoff,
        "trampolines": [jni, generic_jni, imt, resolution, bridge], "kvs_size": kvs_size,
        "kvs": kvs, "records": recs, "sections": secs, "loads": loads,
        "loaded_size_expected": align_up(loaded_top, PAGE),
    }


def parse_art(path):
    d = open(path, "rb").read()
    if len(d) < 0x130:
        raise ValueError("ART header too short")
    magic, ver = d[:4], d[4:8]
    f = struct.unpack_from("<14I", d, 8)
    names = ["reservation_size", "component_count", "image_begin", "image_size",
             "image_checksum", "oat_checksum", "oat_file_begin", "oat_data_begin",
             "oat_data_end", "oat_file_end", "boot_image_begin", "boot_image_size",
             "image_roots", "pointer_size"]
    h = dict(zip(names, f))
    h["sections"] = [tuple(struct.unpack_from("<II", d, 64 + 8 * i)) for i in range(12)]
    h.update({"file": os.path.basename(path), "length": len(d), "magic": magic, "version": ver})
    return h


def parse_vdex(path):
    d = open(path, "rb").read()
    if len(d) < 40:
        raise ValueError("VDEX too short (%d)" % len(d))
    magic, vdver, dexsec = d[:4], d[4:8], d[8:12]
    count, deps_size, bcp_size, clc_size = struct.unpack_from("<4I", d, 12)
    checksums = list(struct.unpack_from("<%dI" % count, d, 28)) if count <= 64 else []
    return {"file": os.path.basename(path), "size": len(d), "magic": magic,
            "verifier_deps_version": vdver, "dex_section_version": dexsec,
            "dex_count": count, "verifier_deps_size": deps_size,
            "bootclasspath_checksums_size": bcp_size,
            "class_loader_context_size": clc_size, "checksums": checksums}


def inspect_pool(jars_dir):
    pool = {}
    for loc in ORDER:
        name = loc.rsplit("/", 1)[1]
        p = os.path.join(jars_dir, name)
        entries = []
        with zipfile.ZipFile(p) as z:
            dexnames = [n for n in z.namelist() if n.endswith(".dex")]
            # classes.dex first, then classes2.dex ... in natural order.
            def key(n):
                base = os.path.basename(n)
                if base == "classes.dex":
                    return (0, 0)
                tail = base[len("classes"):-len(".dex")]
                return (1, int(tail)) if tail.isdigit() else (2, base)
            dexnames.sort(key=key)
            for n in dexnames:
                b = z.read(n)
                crc = z.getinfo(n).CRC & 0xFFFFFFFF
                adler = zlib.adler32(b[12:]) & 0xFFFFFFFF
                stored = u32(b, 8)
                entries.append({"name": n, "size": len(b), "magic": b[:4], "version": b[4:8],
                                "crc32": crc, "adler32": adler, "stored_adler32": stored})
        pool[loc] = {"zip": p, "sha256": sha256_file(p), "entries": entries}
    return pool


def check_candidate(root, jars_dir, orig_dir=None, report_path=None):
    lines = []
    failures = []
    notes = []

    def out(s=""):
        lines.append(s)
        print(s)

    def check(cond, msg):
        if not cond:
            failures.append(msg)
            out("FAIL " + msg)
        return cond

    out("=== C1 static validation of staged ART boot image ===")
    cand = os.path.join(root, "arm64")
    pool = inspect_pool(jars_dir)
    out("input jars inspected: %d" % len(pool))
    for loc in ORDER:
        e = pool[loc]["entries"]
        out("  jar %-64s sha256=%s dex=%s" % (loc, pool[loc]["sha256"][:16],
            ",".join("%s[crc=%08x,adler=%08x,stored=%08x]" % (x["name"], x["crc32"], x["adler32"], x["stored_adler32"]) for x in e)))
        for x in e:
            check(x["stored_adler32"] == x["adler32"], "jar internal adler mismatch %s %s" % (loc, x["name"]))
    tjar = pool["/system/framework/telephony-common.jar"]
    check(tjar["sha256"] == "06b1783308516558499e53b970e3e07d61e9deb1ce15b4b800e04d3fc8a38229", "telephony jar sha256 is not patched v3")
    check(len(tjar["entries"]) == 1 and tjar["entries"][0]["crc32"] == PATCHED_TELEPHONY_CRC, "telephony classes.dex CRC != patched 0x2c1a1154")
    check(tjar["entries"][0]["crc32"] != OLD_TELEPHONY_CRC, "telephony CRC equals old unpatched dex")

    # Expected stems: primary boot, then boot-<jar stem> for indices 1..20.
    stems = []
    for i, loc in enumerate(ORDER):
        if i == 0:
            stems.append("boot")
        else:
            jar = loc.rsplit("/", 1)[1]
            stems.append("boot-" + jar[:-4])

    arts, oats, vdexs = {}, {}, {}
    for stem in stems:
        for ext, store in (("art", arts), ("oat", oats), ("vdex", vdexs)):
            p = os.path.join(cand, stem + "." + ext)
            if not os.path.isfile(p):
                check(False, "missing candidate file %s" % os.path.relpath(p, root))
                continue
            store[stem] = p
    check(len(arts) == 21 and len(oats) == 21 and len(vdexs) == 21, "candidate must have 21 art/oat/vdex")

    parsed_art, parsed_oat, parsed_vdex = {}, {}, {}
    for stem in stems:
        if stem in oats:
            try:
                o = parse_oat(oats[stem])
            except Exception as ex:
                check(False, "%s oat parse failed: %s" % (stem, ex))
                continue
            parsed_oat[stem] = o
            check(o["version"] == b"170\x00", "%s OAT version != 170" % stem)
            check(o["isa"] == ARM64_ENUM, "%s OAT isa=%d != Arm64(2)" % (stem, o["isa"]))
            check(o["features_bitmap"] == 0x3, "%s OAT feature bitmap=0x%x != 0x3" % (stem, o["features_bitmap"]))
            idx = stems.index(stem)
            loc = ORDER[idx]
            j = pool[loc]
            check(o["dex_count"] == len(j["entries"]), "%s dex_count=%d != jar dex entries %d" % (stem, o["dex_count"], len(j["entries"])))
            check(len(o["records"]) == o["dex_count"], "%s OatDexFile record count mismatch" % stem)
            for ri, rec in enumerate(o["records"]):
                je = j["entries"][ri]
                exp_loc = loc if ri == 0 else (loc + "!" + je["name"])
                check(rec["location"] == exp_loc, "%s record%d location %r != expected %r" % (stem, ri, rec["location"], exp_loc))
                # ART's dex location checksum is the zip-entry CRC32 of the classes*.dex
                # (verified on the original GSI boot images too), not the dex header Adler32.
                check(rec["checksum"] == je["crc32"], "%s record%d checksum 0x%08x != dex entry CRC32 0x%08x" % (stem, ri, rec["checksum"], je["crc32"]))
            out("OAT %-36s size=%9d checksum=%08x isa=%d feats=%x dex=%d execoff=%08x dexoff=%08x kvssize=%d" % (stem, o["size"], o["checksum"], o["isa"], o["features_bitmap"], o["dex_count"], o["executable_offset"], o["oat_dex_files_offset"], o["kvs_size"]))
            for rec in o["records"]:
                out("      OatDexFile loc=%s checksum=%08x" % (rec["location"], rec["checksum"]))
            if stem == "boot":
                check(o["kvs"].get("bootclasspath") == ":".join(ORDER), "primary OAT bootclasspath KVS != canonical 21-entry order")
                check(list(o["kvs"].keys())[0] == "bootclasspath", "primary KVS first key not bootclasspath")
                check(o["kvs"].get("compiler-filter") == "speed", "primary compiler-filter != speed")
                check(o["kvs"].get("concurrent-copying") == "true", "primary concurrent-copying != true")
                check(o["kvs"].get("debuggable") == "false", "primary debuggable != false")
                check(o["kvs"].get("native-debuggable") == "false", "primary native-debuggable != false")
                check("dex2oat-cmdline" not in o["kvs"], "primary unexpectedly has dex2oat-cmdline")
                out("      KVS keys=%s" % ",".join(o["kvs"].keys()))
            else:
                check(o["kvs_size"] == 0 and not o["kvs"], "%s component KVS should be empty" % stem)
            # ELF section static checks.
            secs = {s["name"]: s for s in o["sections"]}
            for required in (".rodata", ".text", ".dynsym", ".dynstr", ".hash", ".dynamic", ".gnu_debugdata"):
                check(required in secs, "%s OAT missing ELF section %s" % (stem, required))
            if ".text" in secs:
                check(secs[".text"]["flags"] & 0x4 != 0, "%s .text not executable" % stem)
                check(o["executable_offset"] == secs[".text"]["offset"] - 0x1000, "%s executable_offset inconsistent with .text" % stem)
            if ".note.gnu.build-id" in secs:
                out("      ELF .text@0x%x size=0x%x .gnu_debugdata=0x%x build-id@0x%x" % (secs[".text"]["offset"], secs[".text"]["size"], secs[".gnu_debugdata"]["size"], secs[".note.gnu.build-id"]["offset"]))
            else:
                out("      WARNING no .note.gnu.build-id section")

        if stem in arts:
            try:
                a = parse_art(arts[stem])
            except Exception as ex:
                check(False, "%s art parse failed: %s" % (stem, ex))
                continue
            parsed_art[stem] = a
            check(a["magic"] == b"art\n" and a["version"] == b"074\x00", "%s ART magic/version wrong %r %r" % (stem, a["magic"], a["version"]))
            check(a["pointer_size"] == 8, "%s ART pointer_size=%d" % (stem, a["pointer_size"]))
            check(a["boot_image_size"] == 0 and a["boot_image_begin"] == 0, "%s ART marked as app image" % stem)
            check(a["length"] >= a["image_size"] and a["length"] % PAGE == 0, "%s ART file size vs image_size invalid" % stem)
            check(a["image_begin"] % PAGE == 0, "%s ART base not page aligned" % stem)
            check(a["image_size"] > 0, "%s ART image_size zero" % stem)
            # Sections 0..10 are inside the header-declared image extent. The trailing
            # kSectionImageBitmap (index 11) is serialized after image_size: its offset is
            # the page-aligned end of the image and the file ends at the bitmap end.
            for si, (soff, ssize) in enumerate(a["sections"]):
                if si < 11:
                    check(soff + ssize <= a["image_size"], "%s ART section %d exceeds image_size (%x+%x > %x)" % (stem, si, soff, ssize, a["image_size"]))
            bit_off, bit_size = a["sections"][11]
            expected_bit_off = align_up(a["image_size"], PAGE)
            check(bit_off == expected_bit_off, "%s ART bitmap offset 0x%x != align_up(image_size) 0x%x" % (stem, bit_off, expected_bit_off))
            check(bit_off % PAGE == 0, "%s ART bitmap offset not page aligned" % stem)
            check(a["length"] == bit_off + bit_size, "%s ART file length %d != bitmap end %d" % (stem, a["length"], bit_off + bit_size))
            check(a["length"] % PAGE == 0, "%s ART file length not page aligned" % stem)
            if stem == "boot":
                check(a["component_count"] == 21, "primary ART component_count=%d != 21" % a["component_count"])
                check(a["image_begin"] == BASE, "primary ART base=0x%x != 0x70000000" % a["image_begin"])
                check(a["reservation_size"] > a["image_size"] and a["reservation_size"] % PAGE == 0, "primary reservation invalid")
            else:
                check(a["component_count"] == 0, "%s ART component_count=%d should be 0" % (stem, a["component_count"]))
                check(a["reservation_size"] == 0, "%s ART reservation_size=%d should be 0" % (stem, a["reservation_size"]))
                check(BASE <= a["image_begin"] < BASE + parsed_art["boot"]["reservation_size"], "%s ART base outside primary reservation" % stem)
            if stem in parsed_oat:
                check(a["oat_checksum"] == parsed_oat[stem]["checksum"], "%s ART.oat_checksum 0x%08x != OAT checksum 0x%08x" % (stem, a["oat_checksum"], parsed_oat[stem]["checksum"]))
                check(a["oat_file_begin"] % PAGE == 0, "%s ART oat_file_begin not page aligned" % stem)
                check(a["oat_data_begin"] == a["oat_file_begin"] + 0x1000, "%s ART oat_data_begin != oat_file_begin+0x1000" % stem)
                oat_extent = a["oat_data_end"] - a["oat_data_begin"]
                # OAT in-memory data size is derived from ART header; must be positive and within loaded OAT extent.
                check(oat_extent > 0 and a["oat_data_end"] <= a["oat_file_end"], "%s ART oat_data extent invalid %x..%x..%x" % (stem, a["oat_data_begin"], a["oat_data_end"], a["oat_file_end"]))
                out("ART %-36s len=%9d begin=%08x img_size=%08x oat_ck=%08x oat_load=%08x..%08x data=%08x..%08x (%d bytes)" % (stem, a["length"], a["image_begin"], a["image_size"], a["oat_checksum"], a["oat_file_begin"], a["oat_file_end"], a["oat_data_begin"], a["oat_data_end"], oat_extent))

        if stem in vdexs:
            try:
                v = parse_vdex(vdexs[stem])
            except Exception as ex:
                check(False, "%s vdex parse failed: %s" % (stem, ex))
                continue
            parsed_vdex[stem] = v
            check(v["magic"] == b"vdex" and v["verifier_deps_version"] == b"021\x00", "%s VDEX magic/version wrong %r %r" % (stem, v["magic"], v["verifier_deps_version"]))
            check(v["dex_section_version"] in (b"000\x00", b"002\x00"), "%s VDEX dex section version unexpected %r" % (stem, v["dex_section_version"]))
            if stem in parsed_oat:
                o = parsed_oat[stem]
                check(v["dex_count"] == o["dex_count"], "%s VDEX dex_count %d != OAT %d" % (stem, v["dex_count"], o["dex_count"]))
                check(v["checksums"] == [r["checksum"] for r in o["records"]], "%s VDEX checksums %s != OAT record checksums %s" % (stem, [hex(x) for x in v["checksums"]], [hex(r["checksum"]) for r in o["records"]]))
            out("VDEX %-35s size=%9d ver=%r dexsec=%r dex_count=%d deps=%d bcp=%d clc=%d checksums=%s" % (stem, v["size"], v["verifier_deps_version"], v["dex_section_version"], v["dex_count"], v["verifier_deps_size"], v["bootclasspath_checksums_size"], v["class_loader_context_size"], [hex(x) for x in v["checksums"]]))
            if stem == "boot":
                check("dex2oat-cmdline" not in parsed_oat[stem]["kvs"], "sanity")

    # Address-space layout consistency across all components.
    if len(parsed_art) == 21 and all(s in parsed_oat for s in stems):
        by_addr_art = sorted(stems, key=lambda s: parsed_art[s]["image_begin"])
        cursor = BASE
        for s in by_addr_art:
            a = parsed_art[s]
            check(a["image_begin"] == cursor, "ART layout gap/overlap before %s: expected begin %08x got %08x" % (s, cursor, a["image_begin"]))
            # Components are laid out back-to-back using the in-image size, NOT the
            # trailing bitmap bytes stored at the end of each .art file.
            cursor = align_up(a["image_begin"] + a["image_size"], PAGE)
        out("ART contiguous layout: %08x .. %08x (in-image sizes rounded per component)" % (BASE, cursor))
        check(parsed_art["boot"]["reservation_size"] > cursor - BASE, "primary reservation does not cover all ART images")
        by_addr_oat = sorted(stems, key=lambda s: parsed_art[s]["oat_file_begin"])
        cursor = by_addr_oat[0] and parsed_art[by_addr_oat[0]]["oat_file_begin"]
        for s in by_addr_oat:
            a = parsed_art[s]
            check(a["oat_file_begin"] == cursor, "OAT load layout gap/overlap before %s: expected %08x got %08x" % (s, cursor, a["oat_file_begin"]))
            o = parsed_oat[s]
            loaded = a["oat_file_end"] - a["oat_file_begin"]
            # Loaded extent must equal the page-rounded end of the highest PT_LOAD.
            # It may exceed the on-disk size because of NOBITS .bss/.dex reservations.
            check(loaded == o["loaded_size_expected"], "%s OAT loaded extent 0x%x != ELF PT_LOAD extent 0x%x" % (s, loaded, o["loaded_size_expected"]))
            # Tiny components legitimately omit the executable segment (empty .text,
            # e.g. tcmiface: 4 PT_LOAD) or the writable .bss segment (5 PT_LOAD).
            check(4 <= len(o["loads"]) <= 6, "%s OAT unexpected PT_LOAD count %d" % (s, len(o["loads"])))
            file_backed = max((x["offset"] + x["filesz"] for x in o["loads"] if x["filesz"] > 0), default=0)
            check(file_backed <= o["size"], "%s file-backed PT_LOAD end %d beyond file size %d" % (s, file_backed, o["size"]))
            # Text executable file offset lies within the loaded image.
            secs = {x["name"]: x for x in o["sections"]}
            check(secs[".text"]["offset"] + secs[".text"]["size"] <= loaded, "%s .text beyond loaded ELF extent" % s)
            check(secs[".rodata"]["offset"] == 0x1000 and secs[".rodata"]["addr"] == 0x1000, "%s .rodata not at vaddr 0x1000" % s)
            check(a["oat_data_begin"] - a["oat_file_begin"] == secs[".rodata"]["offset"], "%s OAT data begin mismatch" % s)
            if s == "boot-telephony-common":
                out("      ELF PT_LOAD=%s; file=%d loaded_extent=%d (.dex NOBITS=%d)" % ([(hex(x["vaddr"]), hex(x["memsz"])) for x in o["loads"]], o["size"], loaded, secs[".dex"]["size"]))
            cursor = a["oat_file_end"]
        out("OAT contiguous load layout: %08x .. %08x" % (parsed_art[by_addr_oat[0]]["oat_file_begin"], cursor))
        out("ART published reservation: base=%08x size=0x%x end=%08x" % (BASE, parsed_art["boot"]["reservation_size"], BASE + parsed_art["boot"]["reservation_size"]))
        # Cross-check final OAT end matches ART oat_file_end of last load.
        last = by_addr_oat[-1]
        out("Last loaded OAT end: %08x (%s); primary reservation end: %08x" % (parsed_art[last]["oat_file_end"], last, BASE + parsed_art["boot"]["reservation_size"]))

    # Target-specific proofs.
    tstem = "boot-telephony-common"
    if tstem in parsed_oat and tstem in parsed_art and tstem in parsed_vdex:
        to = parsed_oat[tstem]
        tj = tjar["entries"][0]
        check(len(to["records"]) == 1, "telephony candidate must contain exactly one dex")
        check(to["records"][0]["checksum"] == PATCHED_TELEPHONY_CRC, "telephony OAT checksum 0x%08x != patched dex CRC32 0x%08x" % (to["records"][0]["checksum"], PATCHED_TELEPHONY_CRC))
        # The ART header links to the OAT header, which carries the dex checksum.
        check(parsed_art[tstem]["oat_checksum"] == to["checksum"], "telephony ART does not link to telephony OAT")
        check(to["checksum"] != OLD_TELEPHONY_OAT_CHECKSUM, "telephony OAT checksum equals old unpatched component")
        check(parsed_vdex[tstem]["checksums"] == [PATCHED_TELEPHONY_CRC], "telephony VDEX checksum not bound to patched dex CRC32")
        check(to["records"][0]["checksum"] != OLD_TELEPHONY_CRC, "telephony OAT still carries old unpatched dex checksum")
        out("TELEPHONY BINDING: jar sha256=%s classes.dex crc32=%08x adler32=%08x -> OAT location=%s checksum=%08x -> ART.oat_checksum=%08x -> VDEX checksum=%08x" % (tjar["sha256"], tj["crc32"], tj["adler32"], to["records"][0]["location"], to["records"][0]["checksum"], parsed_art[tstem]["oat_checksum"], parsed_vdex[tstem]["checksums"][0]))
        tdsec = {x["name"]: x for x in to["sections"]}
        out("TELEPHONY VDEX: dex_section=%r size=%d deps=%d (embedded dex copy %d bytes; .dex NOBITS in OAT ELF)" % (parsed_vdex[tstem]["dex_section_version"], parsed_vdex[tstem]["size"], parsed_vdex[tstem]["verifier_deps_size"], tdsec[".dex"]["size"]))

    # Summary table for human review.
    out("")
    out("=== candidate file hashes ===")
    for stem in stems:
        for ext, store in (("art", arts), ("oat", oats), ("vdex", vdexs)):
            if stem in store:
                out("%s  %s.%s" % (sha256_file(store[stem]), stem, ext))
    out("")
    out("CHECKS_RUN  FAILURES=%d" % len(failures))
    if failures:
        out("RESULT=FAIL")
        for m in failures:
            out("  - " + m)
    else:
        out("RESULT=PASS")
    if report_path:
        with open(report_path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
    return 0 if not failures else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--jars", required=True)
    ap.add_argument("--report")
    a = ap.parse_args()
    sys.exit(check_candidate(a.root, a.jars, report_path=a.report))


if __name__ == "__main__":
    main()
