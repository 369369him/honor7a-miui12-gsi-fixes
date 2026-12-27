.class public Lcom/honor7a/hostapdbridge/HostapdMain;
.super Ljava/lang/Object;
.source "HostapdMain.java"

# Minimal entry point for feasibility: instantiate the unmodified official phh
# Hostapd class from TrebleApp, register its HIDL stub as "default", then stay alive.
.method public constructor <init>()V
    .registers 1
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    return-void
.end method

.method public static main([Ljava/lang/String;)V
    .registers 5
    new-instance v0, Lme/phh/treble/app/Hostapd;
    invoke-direct {v0}, Lme/phh/treble/app/Hostapd;-><init>()V
    invoke-virtual {v0}, Lme/phh/treble/app/Hostapd;->getHostapdSvc()Landroid/hardware/wifi/hostapd/V1_0/IHostapd$Stub;
    move-result-object v1
    const-string v2, "default"
    invoke-virtual {v1, v2}, Landroid/hardware/wifi/hostapd/V1_0/IHostapd$Stub;->registerAsService(Ljava/lang/String;)V
    :loop
    const-wide/32 v2, 0xea60
    invoke-static {v2, v3}, Ljava/lang/Thread;->sleep(J)V
    goto :loop
.end method
