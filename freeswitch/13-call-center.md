# Module 13: Call center: queue ও agent

[⬅ পূর্ববর্তী: Conference](12-conference.md) | [Course home](README.md) | [পরবর্তী: Recording ➡](14-recording-sounds-tts.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![Queue কীভাবে কাজ করে](images/queue.svg)

## 13.1 তিনটা জিনিস

| জিনিস | মানে | ব্যাংকের তুলনা |
|---|---|---|
| **Queue** | অপেক্ষার লাইন | টোকেন নেওয়া মানুষ |
| **Agent** | যিনি ধরেন | কাউন্টারের কর্মী |
| **Tier** | কোন agent কোন queue-তে, কোন স্তরে | কোন কর্মী কোন সেবা দেন |

Module: `mod_callcenter`। Vanilla-তে বন্ধ থাকে, course-এর `install.sh` চালু করে।

(`mod_fifo` নামে আরেকটা সহজ queue আছে। ছোট কাজে চলে, কিন্তু agent-এর অবস্থা ও report-এর জন্য `mod_callcenter`।)

## 13.2 Config, line ধরে

`autoload_configs/callcenter.conf.xml`:

```xml
<configuration name="callcenter.conf" description="CallCenter">
  <settings/>
  <queues>
    <queue name="support@lab">
      <param name="strategy" value="longest-idle-agent"/>
      <param name="moh-sound" value="$${hold_music}"/>
      <param name="record-template" value="$${recordings_dir}/queue/${strftime(%Y-%m-%d)}/${uuid}.wav"/>
      <param name="max-wait-time" value="120"/>
      <param name="max-wait-time-with-no-agent" value="30"/>
      <param name="max-wait-time-with-no-agent-time-reached" value="5"/>
      <param name="tier-rules-apply" value="false"/>
      <param name="discard-abandoned-after" value="60"/>
    </queue>
  </queues>
  <agents>
    <agent name="1001@lab" type="callback" contact="[leg_timeout=12]user/1001@$${domain}"
           status="Logged Out" max-no-answer="3" wrap-up-time="5"
           reject-delay-time="10" busy-delay-time="30"/>
  </agents>
  <tiers>
    <tier agent="1001@lab" queue="support@lab" level="1" position="1"/>
  </tiers>
</configuration>
```

| Queue param | মানে |
|---|---|
| `strategy` | কাকে আগে, নিচে দেখুন |
| `max-wait-time` | এত সেকেন্ডের বেশি অপেক্ষা নয়, তারপর পরের dialplan line |
| ⭐ `max-wait-time-with-no-agent` | কেউ login নেই, তবু কতক্ষণ রাখবে |
| `record-template` | প্রতি কথার recording |

| Agent param | মানে |
|---|---|
| `leg_timeout=12` | ১২ সেকেন্ড বাজবে |
| `max-no-answer=3` | পরপর ৩ বার না ধরলে নিজে থেকে `On Break` |
| `wrap-up-time=5` | কথা শেষে নোট লেখার সময় |
| `reject-delay-time` | কেটে দিলে এত পরে আবার |

| Strategy | কাকে দেয় | কখন |
|---|---|---|
| ⭐ `longest-idle-agent` | যে সবচেয়ে বেশি বসে | ন্যায্য, বেশির ভাগ দলের জন্য |
| `agent-with-least-talk-time` | যে কম কথা বলেছে | |
| `agent-with-fewest-calls` | যে কম call নিয়েছে | |
| `ring-all` | সবাই একসাথে | ৩-৪ জনের ছোট দল |
| `top-down` | তালিকার উপর থেকে | সেরা জন আগে |
| `sequentially-by-agent-order` | Tier-এর position ধরে | |

## 13.3 Dialplan

```xml
<action application="answer"/>
<action application="callcenter" data="support@lab"/>
<action application="playback" data="voicemail/vm-goodbye.wav"/>
```

`callcenter`-এর পরের line চলে **কেউ না ধরলে বা সময় শেষ হলে**। সেখানে voicemail বা callback নিন, শুধু goodbye নয়।

**Agent login**, `7210`:

```xml
<action application="answer"/>
<action application="set" data="res=${callcenter_config(agent set status ${sip_auth_username}@lab Available)}"/>
<action application="playback" data="tone_stream://%(200,100,600);%(200,0,900)"/>
<action application="hangup"/>
```

🔴 অনেক guide-এ এখানে `${caller_id_number}` লেখা। Caller ID ফোনের setting-এ বদলানো যায়, তাই একজন আরেকজনকে logout করে দিতে পারে। `${sip_auth_username}` password দিয়ে যাচাই করা, সেটাই নিন।

## 13.4 চালানো ও দেখা

```bash
fs_cli -x 'callcenter_config agent list'
fs_cli -x 'callcenter_config queue list members support@lab'
fs_cli -x 'callcenter_config queue list agents support@lab'
fs_cli -x 'callcenter_config queue count members support@lab'
fs_cli -x "callcenter_config agent set status 1001@lab 'On Break'"
```

| Status (মানুষ ঠিক করে) | মানে |
|---|---|
| `Available` | Call দিন |
| `Available (On Demand)` | একটা নিয়ে আবার বিরতি |
| `On Break` | বিরতি |
| `Logged Out` | নেই |

| State (system ঠিক করে) | মানে |
|---|---|
| `Waiting` | খালি, call নিতে তৈরি |
| `Receiving` | বাজছে |
| `In a queue call` | কথা বলছে |

⚠️ বাজে না কেন? প্রায় সবসময় এই তিনটার একটা: status `Logged Out`/`On Break`, tier নেই, অথবা ফোনই login করা নেই।

নতুন agent, restart ছাড়া:

```bash
fs_cli -x "callcenter_config agent add 1003@lab callback"
fs_cli -x "callcenter_config agent set contact 1003@lab [leg_timeout=12]user/1003@192.168.1.10"
fs_cli -x "callcenter_config tier add support@lab 1003@lab 1 1"
```

⭐ এগুলো `/var/lib/freeswitch/db/callcenter.db`-তে থাকে। Config file-এ লেখা agent **module load হওয়ার সময়** DB-তে ঢোকে। দুই জায়গার গোলমাল এড়াতে একটাকেই আসল ধরুন: ছোট হলে file, বড় হলে নিজের software দিয়ে command।

## 13.5 Tier: দক্ষতা অনুযায়ী ধাপ

```
Level 1: Bangla support দল (৩ জন)
Level 2: Senior (২ জন), ৩০ সেকেন্ড পরে
```

```xml
<param name="tier-rules-apply" value="true"/>
<param name="tier-rule-wait-second" value="30"/>
<param name="tier-rule-wait-multiply-level" value="true"/>
<param name="tier-rule-no-agent-no-wait" value="true"/>
```

Level 1-এর কেউ না পেলে ৩০ সেকেন্ড পর Level 2। `no-agent-no-wait`: Level 1-এ কেউ login-ই না থাকলে অপেক্ষা না করেই উপরে।

**VIP আগে:**

```xml
<action application="set" data="cc_base_score=1000"/>
<action application="callcenter" data="support@lab"/>
```

Score মানে অপেক্ষার সেকেন্ড, তাই VIP যেন ১০০০ সেকেন্ড আগে এসেছে।

## 13.6 ঘোষণা ও report

Position বা "ধন্যবাদ, অপেক্ষা করুন" বারবার শোনানোর সহজ উপায়: queue-র param

```xml
<param name="announce-sound" value="ivr/ivr-hold_connect_call.wav"/>
<param name="announce-frequency" value="30"/>
```

প্রতি call-এর CDR-এ থাকে:

| Variable | মানে |
|---|---|
| `cc_queue` | কোন queue |
| `cc_agent` | কে ধরল |
| `cc_queue_joined_epoch` | কখন ঢুকল |
| `cc_queue_answered_epoch` | কখন ধরা হলো |
| `cc_cause` | `answered` না `cancel` |

⭐ **Service level** ("৮০% call ২০ সেকেন্ডে"): `answered - joined <= 20`-এর সংখ্যা ভাগ মোট call। [Module 15](15-cdr-reports.md)-এর database-এ এক line-এর SQL।

Live দেখা: `labs/esl/monitor.py` ([Module 18](18-event-socket-inbound.md)) প্রতিটা queue ঘটনা ছাপে।

## Practice

1. দুই agent login করিয়ে (`7210`) তৃতীয় ফোন থেকে `7200`। কে আগে বাজে?
2. ৩ বার না ধরে দেখুন status নিজে থেকে `On Break` হয় কি না।
3. কেউ না থাকলে ৩৫ সেকেন্ড পর voicemail, এমন করুন।

**Checkpoint:** Status আর state-এর তফাত, আর `caller_id_number` দিয়ে login কেন বিপদ।

---

[⬅ পূর্ববর্তী: Conference](12-conference.md) | [Course home](README.md) | [পরবর্তী: Recording ➡](14-recording-sounds-tts.md)
