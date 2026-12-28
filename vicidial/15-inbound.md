# Module 15: Inbound: DID, in-group ও blended

[⬅ পূর্ববর্তী: List-এর কৌশল](14-list-strategy.md) | [Course home](README.md) | [পরবর্তী: Call Menu ➡](16-call-menu-ivr.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Inbound call-এর পথ](images/inbound.svg)

## 15.1 তিনটা শব্দ

| শব্দ | মানে | দোকানের তুলনা |
|---|---|---|
| **DID** | গ্রাহক যে নম্বরে ফোন করেন | দোকানের দরজা |
| **In-Group** | একটা লাইন (queue) | কোন কাউন্টারের লাইন |
| **Closer / Agent** | যে ধরে | কাউন্টারের লোক |

## 15.2 In-Group বানানো

**Inbound → Add A New In-Group**

| ঘর | মান | মানে |
|---|---|---|
| Group ID | `SUPPORT` | ২ থেকে ২০ অক্ষর, পরে বদলানো যায় না |
| Group Name | Support Bangla | |
| Group Color | হালকা সবুজ | ⭐ Agent রং দেখে বোঝেন কোন লাইনের call |
| Active | Y | |
| **Next Agent Call** | `longest_wait_time` | কে আগে পাবে |
| **Queue Priority** | 0 | VIP লাইনে বেশি (যেমন ৫০) |
| **Drop Call Seconds** | 360 | এতক্ষণ দাঁড়ালে হাল ছাড়া |
| **Drop Action** | VOICEMAIL | তারপর কোথায় |
| **Call Time** | `9am-9pm` | খোলা কখন (server-এর সময়) |
| **After Hours Action** | MESSAGE বা VOICEMAIL | বন্ধ থাকলে |
| **No Agents No Queueing** | `N` বা `NO_PAUSED` | কেউ login না থাকলে লাইনে দাঁড় করাবে না |
| **Welcome Message** | `support_welcome` | শুরুর বার্তা |
| **Music On Hold** | `default` | |
| **On Hold Prompt** | ৯ সেকেন্ডের কম | ⚠️ লম্বা হলে routing আটকে যেতে পারে |

⭐ On-hold বার্তা সরাসরি music file-এর ভেতরে রেকর্ড করে দেওয়া সবচেয়ে ভালো: ৩০ সেকেন্ড music, একটা বার্তা, আবার music। VICIdial-এর নিজের help-ও এটাই বলে।

## 15.3 DID জোড়া

**Inbound → Add A New DID**

| ঘর | মান |
|---|---|
| **DID Extension** | Provider যেভাবে পাঠায় হুবহু সেভাবে (`8809612345678` নাকি `09612345678`?) |
| DID Route | `IN_GROUP` |
| In-Group ID | `SUPPORT` |
| Record Call | N (recording campaign বা in-group থেকে) |

কীভাবে পাঠায় জানতে একটা call করে:

```bash
sngrep port 5060
```

`INVITE sip:....@` এর পরের অংশটাই DID। না মিললে call যাবে **`default`** নামের বিশেষ DID-তে। তাই `default` DID সবসময় কোথাও ভদ্রভাবে পাঠান, ফেলে রাখবেন না।

| DID Route | কোথায় |
|---|---|
| `IN_GROUP` | লাইনে |
| `CALLMENU` | IVR ([Module 16](16-call-menu-ivr.md)) |
| `AGENT` | নির্দিষ্ট agent |
| `PHONE` | একটা ফোন |
| `VOICEMAIL` | |
| `EXTEN` | নিজের dialplan |

## 15.4 Agent-কে লাইনে বসানো

Inbound call নিতে agent-এর তিন জায়গায় টিক লাগে:

1. **Campaign**: `Allow Inbound and Blended = Y`, নিচে **Allowed Inbound Groups**-এ `SUPPORT` টিক।
2. **User**: Inbound Groups-এ `SUPPORT` টিক, অথবা Agent Choose Ingroups = 1।
3. **Login**-এর সময় in-group বাছাই পর্দা (চালু থাকলে)।

শুধু inbound করার জন্য campaign: Dial Method `INBOUND_MAN`, Auto Dial Level `1`। (⚠️ level ০ থাকলে inbound call-ও agent-এর কাছে আসে না।)

## 15.5 Blended: দুই কাজ এক মানুষে

একই campaign-এ Dial Method `RATIO`/`ADAPT` + `Allow Inbound and Blended = Y`। Agent-এর login-এ **BLENDED** টিক।

Inbound যেন আগে পায়: in-group-এর **Queue Priority** campaign-এর Queue Priority-র চেয়ে বেশি রাখুন। গ্রাহক নিজে ফোন করেছেন, তাঁর দাম বেশি।

⚠️ সকাল ১০টায় inbound-এর ভিড় হলে outbound-এর drop বাড়ে, কারণ agent-রা হঠাৎ inbound-এ চলে গেছেন। ভিড়ের সময় level কমান বা কয়েকজনকে শুধু inbound-এ রাখুন।

## 15.6 লাইনে দাঁড়ানো মানুষকে সম্মান

| ঘর | কাজ |
|---|---|
| Place In Line | "আপনার আগে ৩ জন" |
| Estimated Hold Time | আনুমানিক কত মিনিট |
| **Wait Time Option** | X সেকেন্ডের পর "১ চাপুন, আমরা ফোন করব" (`PRESS_CALLBACK_QUEUE`) |
| Hold Time Option | অপেক্ষা খুব লম্বা হলে শুরুতেই অন্য পথ |

⭐ Callback queue (জায়গা রেখে ফোন রাখা) গ্রাহকের রাগ সবচেয়ে বেশি কমায়। VICIdial-এর `docs/INBOUND_CALLBACK_QUEUE.txt`-এ সব ধাপ।

## 15.7 দক্ষতা অনুযায়ী ভাগ (skill routing)

User-এর পাতায় প্রতি in-group-এ **rank** (−৯ থেকে ৯) আর **grade** আছে। Next Agent Call = `inbound_group_rank` দিলে যার rank বেশি সে আগে পায়। যেমন ইংরেজি জানা agent `SUPPORT_EN`-এ rank ৯, `SUPPORT`-এ ০।

## 15.8 একটা inbound দিনের মাপকাঠি

| মাপ | ভালো | কোথায় |
|---|---|---|
| **Service Level** | ৮০% call ২০ সেকেন্ডে ধরা | Inbound Service Level Report |
| **Abandon** | ৫%-এর কম | Inbound Report |
| **গড় অপেক্ষা** | ৩০ সেকেন্ডের কম | Real-Time |

কতজন agent লাগবে তার একটা ছোট হিসাব (Erlang C):

```python
import math

def erlang_c(calls_per_hour, talk_sec, agents, target_sec=20):
    a = calls_per_hour * talk_sec / 3600          # traffic (Erlang)
    if agents <= a:
        return 0.0
    top = a ** agents / math.factorial(agents) * agents / (agents - a)
    p_wait = top / (sum(a ** k / math.factorial(k) for k in range(agents)) + top)
    return 1 - p_wait * math.exp(-(agents - a) * target_sec / talk_sec)

for n in range(9, 15):
    print(n, "agent:", f"{erlang_c(120, 240, n):.0%}", "২০ সেকেন্ডে ধরা")
```

ঘণ্টায় ১২০ call, গড়ে ৪ মিনিট কথা হলে output:

```
9 agent: 40% ২০ সেকেন্ডে ধরা
10 agent: 65% ২০ সেকেন্ডে ধরা
11 agent: 81% ২০ সেকেন্ডে ধরা
12 agent: 90% ২০ সেকেন্ডে ধরা
13 agent: 95% ২০ সেকেন্ডে ধরা
14 agent: 98% ২০ সেকেন্ডে ধরা
```

তার সাথে বিরতি, ছুটির জন্য ৩০% বাড়তি ধরুন। এটাই VICIdial-এর Erlang report-ও (**Reports**-এর মধ্যে) করে।

## 15.9 Call আসে কিন্তু agent পায় না

1. Reports → **Inbound DID Report**: call আদৌ ঢুকেছে? না হলে carrier/firewall।
2. Carrier-এর context `trunkinbound` তো?
3. DID route ঠিক in-group-এ?
4. In-group Call Time এখন খোলা?
5. Agent-এর তিন জায়গার টিক?
6. Agent READY, আর campaign-এর Dial Level ০ নয়?

## ✅ Checkpoint

- [ ] DID, in-group, agent-এর সম্পর্ক আঁকতে পারি
- [ ] Agent-এর তিন জায়গার টিক জানি
- [ ] Blended-এ inbound আগে দেওয়া জানি
- [ ] Service level কী জানি

## 🧪 Practice

`SUPPORT` আর `VIP` দুটো in-group বানান, দুটো DID। একজন agent, তিনটা call একসাথে (দুটো `SUPPORT`, শেষে একটা `VIP`)। VIP যেন আগে agent পায়, এমন setting করে প্রমাণ করুন।

---

[⬅ পূর্ববর্তী: List-এর কৌশল](14-list-strategy.md) | [Course home](README.md) | [পরবর্তী: Call Menu ➡](16-call-menu-ivr.md)
