"""Guard MIUI SubscriptionController setters against invalid negative subIds.

On this port without an active subscription, MIUI/QTI injectors call setters such
as setMccMncInternal(..., -1) / setCountryIso(..., -1). Those build
content://telephony/siminfo/-1; Android's UriMatcher 'siminfo/#' only accepts
nonnegative decimal ids, so TelephonyProvider.update throws
UnsupportedOperationException. Valid subscription ids are unchanged; only
negative ids return early (0 / void) before any provider update.
"""
import os, shutil, re
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "smali_telephony")
DST = os.path.join(HERE, "smali_telephony_patched")
if os.path.exists(DST): shutil.rmtree(DST)
shutil.copytree(SRC, DST)
rel = r"com\android\internal\telephony\SubscriptionController.smali"
p = os.path.join(DST, rel)
lines = open(p, encoding="utf-8").read().splitlines()
# (method name, subId parameter register, return kind)
targets = {
    "databaseUpdateHelper": ("p2", "int"),
    "setSubscriptionPropertyIntoContentResolver": ("p1", "int"),
    "setAssociatedPlmns": ("p3", "void"),
    "setCarrierId": ("p2", "int"),
    "setCarrierText": ("p2", "int"),
    "setCountryIso": ("p2", "int"),
    "setDisplayNameUsingSrc": ("p2", "int"),
    "setDisplayNumber": ("p2", "int"),
    "setIconTint": ("p2", "int"),
    "setImsi": ("p2", "int"),
    "setMccMncInternal": ("p2", "int"),
}
# find method spans in original line list
methods = []
i = 0
while i < len(lines):
    if lines[i].startswith(".method "):
        j = i + 1
        while j < len(lines) and lines[j].strip() != ".end method": j += 1
        methods.append((i, j))
        i = j
    i += 1
inserts = []
for a, b in methods:
    header = lines[a]
    found = None
    for name in targets:
        if re.search(r"\s" + re.escape(name) + r"\(", header): found = name; break
    if not found: continue
    reg, kind = targets[found]
    # insertion point: after all .param directives, before first .line/.registers? Keep .param block with method.
    k = a + 1
    while k < b and not lines[k].strip().startswith(".line"): k += 1
    assert k < b, found
    label = ":cond_subid_valid_" + found
    if kind == "void":
        guard = ["    if-gez %s, %s" % (reg, label), "    return-void", "    " + label]
    else:
        guard = ["    if-gez %s, %s" % (reg, label), "    const/4 v0, 0x0", "    return v0", "    " + label]
    inserts.append((k, guard, found, header))
print("guards", [(x[2], x[0] + 1) for x in inserts])
assert len(inserts) == len(targets), (len(inserts), len(targets))
# insert from bottom so line numbers stay valid
for k, guard, found, header in sorted(inserts, key=lambda x: -x[0]):
    lines[k:k] = guard
open(p, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print("patched", p)
