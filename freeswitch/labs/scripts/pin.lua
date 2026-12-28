-- 7400: PIN চেয়ে, ঠিক হলে নম্বর নিয়ে call। Copy: /usr/share/freeswitch/scripts/pin.lua
local PINS = { ["2468"] = "Sales", ["1357"] = "Office" }

if not session:ready() then return end
session:answer()
session:sleep(300)

-- শুধু PINS-এর নম্বরই "ঠিক": তালিকা থেকে regex বানানো হচ্ছে, তাই ৩ বার চেষ্টা FreeSWITCH-ই সামলায়
local list = {}
for p in pairs(PINS) do list[#list + 1] = p end

-- min, max, tries, timeout(ms), terminators, prompt, invalid, regex
local pin = session:playAndGetDigits(4, 4, 3, 5000, "#",
  "ivr/ivr-please_enter_pin_followed_by_pound.wav",
  "ivr/ivr-pin_or_extension_is-invalid.wav", "^(" .. table.concat(list, "|") .. ")$")

local who = PINS[pin]
if not who then
  freeswitch.consoleLog("warning", "pin.lua: ভুল PIN, caller " ..
    (session:getVariable("caller_id_number") or "?") .. "\n")
  session:streamFile("ivr/ivr-access_denied.wav")
  session:hangup("CALL_REJECTED")
  return
end

session:setVariable("accountcode", who)
local num = session:playAndGetDigits(4, 11, 3, 5000, "#",
  "ivr/ivr-enter_destination_telephone_number.wav",
  "ivr/ivr-invalid_number_format.wav", "^(10[01]\\d|01[3-9]\\d{8})$")
if num ~= "" and session:ready() then
  session:execute("transfer", num .. " XML default")
end
