"""Patch current MIUI wifi-service.dex (already contains v27 DataIntegrityChecker fix)
to tolerate EMUI8 legacy wpa_supplicant HIDL cipher masks for arbitrary WPA/WPA2-PSK networks.

Rewrite only:
  SupplicantStaNetworkHal.wifiConfigurationToSupplicantGroupCipherMask(BitSet)I
  SupplicantStaNetworkHal.wifiConfigurationToSupplicantPairwiseCipherMask(BitSet)I

Original maps every MIUI allowed bit to supplicant mask; EMUI8 supplicant rejects unsupported
WEP/GCMP_256/WAPI bits with FAILURE_ARGS_INVALID, so the whole network config fails to save.
New: ignore unsupported bits and emit only TKIP+CCMP masks.
Group: MIUI bits 2(TKIP)->0x08, 3(CCMP)->0x10.
Pairwise: bits 1(TKIP)->0x08, 2(CCMP)->0x10.
"""
import os, re, hashlib, zipfile
HERE=os.path.dirname(os.path.abspath(__file__))
SMALI=os.path.join(HERE,"smali_wifi","com","android","server","wifi","SupplicantStaNetworkHal.smali")
s=open(SMALI,"r",encoding="utf-8").read()
GROUP_NEW='''.method private static wifiConfigurationToSupplicantGroupCipherMask(Ljava/util/BitSet;)I
    .registers 4
    .param p0, "groupCipherMask"    # Ljava/util/BitSet;

    # Honor7A / EMUI8 supplicant compatibility:
    # only advertise TKIP (MIUI bit 2 -> supplicant 0x08) and
    # CCMP (MIUI bit 3 -> supplicant 0x10). Ignore unsupported WEP/GCMP_256 bits.
    const/4 v0, 0x0

    const/4 v1, 0x2
    invoke-virtual {p0, v1}, Ljava/util/BitSet;->nextSetBit(I)I
    move-result v1
    const/4 v2, 0x2
    if-ne v1, v2, :not_tkip
    or-int/lit8 v0, v0, 0x8
    :not_tkip
    const/4 v1, 0x3
    invoke-virtual {p0, v1}, Ljava/util/BitSet;->nextSetBit(I)I
    move-result v1
    const/4 v2, 0x3
    if-ne v1, v2, :done
    or-int/lit8 v0, v0, 0x10
    :done
    return v0
.end method'''
PAIR_NEW='''.method private static wifiConfigurationToSupplicantPairwiseCipherMask(Ljava/util/BitSet;)I
    .registers 4
    .param p0, "pairwiseCipherMask"    # Ljava/util/BitSet;

    # Honor7A / EMUI8 supplicant compatibility:
    # only advertise TKIP (MIUI bit 1 -> supplicant 0x08) and
    # CCMP (MIUI bit 2 -> supplicant 0x10). Ignore unsupported GCMP_256 bit.
    const/4 v0, 0x0

    const/4 v1, 0x1
    invoke-virtual {p0, v1}, Ljava/util/BitSet;->nextSetBit(I)I
    move-result v1
    const/4 v2, 0x1
    if-ne v1, v2, :not_tkip
    or-int/lit8 v0, v0, 0x8
    :not_tkip
    const/4 v1, 0x2
    invoke-virtual {p0, v1}, Ljava/util/BitSet;->nextSetBit(I)I
    move-result v1
    const/4 v2, 0x2
    if-ne v1, v2, :done
    or-int/lit8 v0, v0, 0x10
    :done
    return v0
.end method'''
def repl(s,name,new):
    pat=re.compile(r"\.method private static "+name+r"\(Ljava/util/BitSet;\)I\n.*?\.end method",re.S)
    ms=list(pat.finditer(s)); assert len(ms)==1,(name,len(ms))
    return s[:ms[0].start()]+new+s[ms[0].end():]
s=repl(s,"wifiConfigurationToSupplicantGroupCipherMask",GROUP_NEW)
s=repl(s,"wifiConfigurationToSupplicantPairwiseCipherMask",PAIR_NEW)
open(SMALI,"w",encoding="utf-8",newline="\n").write(s)
print("smali patched")
