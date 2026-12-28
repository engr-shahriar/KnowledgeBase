-- Kamailio-র routing, Lua-তে। বদলে `kamcmd app_lua.reload` দিলেই চলে, restart লাগে না।
-- নিয়ম: KSR.<module>.<function>(), সফল হলে ফেরত > 0

local PBX = "sip:172.30.0.11:5060"

local function relay()
    if KSR.tm.t_relay() < 0 then KSR.sl.sl_reply_error() end
    KSR.x.exit()
end

local function reply(code, text)
    KSR.sl.sl_send_reply(code, text)
    KSR.x.exit()
end

local function authenticate()
    local realm = KSR.kx.gete_fhost()
    if KSR.auth_db.auth_check(realm, "subscriber", 1) < 0 then
        KSR.auth.auth_challenge(realm, 1)
        KSR.x.exit()
    end
    if not KSR.is_REGISTER() then KSR.auth.consume_credentials() end
end

-- request_route-এর জায়গায়
function ksr_request_route()
    if KSR.maxfwd.process_maxfwd(10) < 0 then reply(483, "Too Many Hops") end
    if KSR.is_CANCEL() then
        if KSR.tm.t_check_trans() > 0 then relay() end
        return 1
    end
    if KSR.siputils.has_totag() > 0 then
        if KSR.rr.loose_route() > 0 then relay() end
        if KSR.is_ACK() then
            if KSR.tm.t_check_trans() > 0 then relay() end
            return 1
        end
        reply(404, "Not here")
    end

    authenticate()
    if KSR.is_REGISTER() then
        KSR.registrar.save("location", 0)
        return 1
    end
    if KSR.is_INVITE() then KSR.rr.record_route() end

    -- রাত ৮টার পরে সব call PBX-এর night menu-তে: Lua-র সাধারণ if দিয়েই
    local hour = tonumber(os.date("%H"))
    if FORCE_NIGHT or hour >= 20 and KSR.kx.gete_ruser() == "300" then
        KSR.pv.sets("$du", PBX)
        relay()
    end

    if KSR.registrar.lookup("location") < 0 then
        KSR.pv.sets("$du", PBX)              -- ফোন নেই: PBX দেখুক
    end
    KSR.tm.t_on_reply("ksr_onreply_log")
    relay()
end

function ksr_onreply_log()
    KSR.info("উত্তর " .. KSR.kx.gets_status() .. " " .. KSR.pv.gete("$fU") .. " → " .. KSR.pv.gete("$tU") .. "\n")
    return 1
end
