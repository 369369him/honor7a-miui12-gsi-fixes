#!/system/bin/sh
# Honor 7A MIUI12 GSI: select the preinstalled QTI/CAF IMS service as the
# device IMS service for both slots. Keep the carrier override unchanged
# (Google CarrierServices) so MIUI treats org.codeaurora.ims as a device
# service and creates MmTel features for every slot.
LOG=/data/local/tmp/caf_ims_boot.log
exec >>"$LOG" 2>&1
echo "caf_ims_boot start $(date)"
i=0
while [ "$(getprop sys.boot_completed)" != "1" ] && [ $i -lt 120 ]; do
    sleep 1
    i=$((i + 1))
done
# Give Telephony/Phone process time to register its IMS resolver.
sleep 12
stable=0
i=0
while [ $i -lt 80 ]; do
    i=$((i + 1))
    cmd phone ims set-ims-service -s 0 -d org.codeaurora.ims >/dev/null 2>&1
    cmd phone ims set-ims-service -s 1 -d org.codeaurora.ims >/dev/null 2>&1
    sleep 2
    d0=$(cmd phone ims get-ims-service -s 0 -d 2>/dev/null | head -n 1)
    d1=$(cmd phone ims get-ims-service -s 1 -d 2>/dev/null | head -n 1)
    echo "attempt=$i slot0=$d0 slot1=$d1"
    if [ "$d0" = "org.codeaurora.ims" ] && [ "$d1" = "org.codeaurora.ims" ]; then
        stable=$((stable + 1))
        [ $stable -ge 3 ] && break
    else
        stable=0
    fi
    sleep 3
done
echo "caf_ims_boot done $(date) stable=$stable attempts=$i"
