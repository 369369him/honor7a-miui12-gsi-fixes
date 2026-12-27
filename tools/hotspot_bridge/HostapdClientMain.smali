.class public Lcom/honor7a/hostapdbridge/HostapdClientMain;
.super Ljava/lang/Object;
.source "HostapdClientMain.java"

# Minimal HIDL client diagnostic: call the same generated getService() used by
# wifi-service.jar's HostapdHal, print result class, then perform a ping RPC.
.method public constructor <init>()V
    .registers 1
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    return-void
.end method

.method public static main([Ljava/lang/String;)V
    .registers 5
    :try_start
    invoke-static {}, Landroid/hardware/wifi/hostapd/V1_0/IHostapd;->getService()Landroid/hardware/wifi/hostapd/V1_0/IHostapd;
    move-result-object v0
    sget-object v1, Ljava/lang/System;->out:Ljava/io/PrintStream;
    if-nez v0, :cond_null
    const-string v2, "CLIENT_GETSERVICE_NULL"
    invoke-virtual {v1, v2}, Ljava/io/PrintStream;->println(Ljava/lang/String;)V
    return-void
    :cond_null
    const-string v2, "CLIENT_GETSERVICE_OK"
    invoke-virtual {v1, v2}, Ljava/io/PrintStream;->println(Ljava/lang/String;)V
    invoke-interface {v0}, Landroid/hardware/wifi/hostapd/V1_0/IHostapd;->ping()V
    sget-object v1, Ljava/lang/System;->out:Ljava/io/PrintStream;
    const-string v2, "CLIENT_PING_OK"
    invoke-virtual {v1, v2}, Ljava/io/PrintStream;->println(Ljava/lang/String;)V
    :try_end
    .catch Ljava/lang/Throwable; {:try_start .. :try_end} :catch_all
    return-void
    :catch_all
    move-exception v0
    sget-object v1, Ljava/lang/System;->out:Ljava/io/PrintStream;
    const-string v2, "CLIENT_EXCEPTION"
    invoke-virtual {v1, v2}, Ljava/io/PrintStream;->println(Ljava/lang/String;)V
    invoke-virtual {v0, v1}, Ljava/lang/Throwable;->printStackTrace(Ljava/io/PrintStream;)V
    return-void
.end method
