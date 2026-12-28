# Kamailio-র routing, Python-এ (app_python3s)
import KSR

PBX = "sip:172.30.0.11:5060"


def relay():
    if KSR.tm.t_relay() < 0:
        KSR.sl.sl_reply_error()
    return 1


def ksr_request_route():
    if KSR.maxfwd.process_maxfwd(10) < 0:
        KSR.sl.sl_send_reply(483, "Too Many Hops")
        return 1
    if KSR.is_CANCEL():
        return relay() if KSR.tm.t_check_trans() > 0 else 1
    if KSR.siputils.has_totag() > 0:
        if KSR.rr.loose_route() > 0:
            return relay()
        if KSR.is_ACK():
            return relay() if KSR.tm.t_check_trans() > 0 else 1
        KSR.sl.sl_send_reply(404, "Not here")
        return 1

    realm = KSR.kx.gete_fhost()
    if KSR.auth_db.auth_check(realm, "subscriber", 1) < 0:
        KSR.auth.auth_challenge(realm, 1)
        return 1
    if KSR.is_REGISTER():
        KSR.registrar.save("location", 0)
        return 1
    KSR.auth.consume_credentials()
    if KSR.is_INVITE():
        KSR.rr.record_route()
    if KSR.registrar.lookup("location") < 0:
        KSR.pv.sets("$du", PBX)
    return relay()
