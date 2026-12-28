# Module 15: CDR: call-এর হিসাব ও report

[⬅ পূর্ববর্তী: Recording](14-recording-sounds-tts.md) | [Course home](README.md) | [পরবর্তী: NAT ➡](16-nat-codec-media.md)

**Level:** Intermediate · **সময়:** ১.৫ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![CDR-এর পথ](images/cdr.svg)

## 15.1 CDR কী

**Call Detail Record**: প্রতিটা call শেষে এক লাইনের হিসাব: কে, কাকে, কখন, কতক্ষণ, কীভাবে শেষ। Bill, report, ঝগড়া মেটানো, আর fraud ধরা, সব এখান থেকে।

| সময়ের ঘর | মানে |
|---|---|
| `start_stamp` | শুরু |
| `answer_stamp` | ধরা (ফাঁকা মানে ধরেনি) |
| `end_stamp` | শেষ |
| `duration` | শুরু থেকে শেষ |
| ⭐ `billsec` | ধরার পর থেকে শেষ, bill-এর জন্য |

## 15.2 তিন রকম module

| Module | কোথায় লেখে | কখন |
|---|---|---|
| `mod_cdr_csv` | `/var/log/freeswitch/cdr-csv/Master.csv` | Vanilla-তে চালু। ছোট অফিস |
| ⭐ `mod_json_cdr` | আপনার web server-এ JSON | নিজের database, dashboard |
| `mod_xml_cdr` | একই, XML | FusionPBX |

CSV এখনই দেখুন:

```bash
tail -3 /var/log/freeswitch/cdr-csv/Master.csv
```

কী কী ঘর লেখা হবে, `autoload_configs/cdr_csv.conf.xml`-এর template-এ।

## 15.3 নিজের CDR server

`labs/esl/cdr_receiver.py`: ৭০ লাইনের Python, SQLite-এ রাখে।

`autoload_configs/json_cdr.conf.xml`:

```xml
<param name="url" value="http://127.0.0.1:8091/cdr"/>
<param name="log-b-leg" value="true"/>
<param name="encode" value="false"/>
<param name="retries" value="2"/>
<param name="timeout" value="5"/>
<param name="err-log-dir" value="$${log_dir}/json_cdr_failed"/>
<param name="log-errors-to-disk" value="true"/>
```

```bash
cd labs/esl
python3 cdr_receiver.py &
fs_cli -x 'load mod_json_cdr'
```

একটা call করুন:

```
2026-12-28 17:58:41 1001 -> 7001 NORMAL_CLEARING 4
```

⭐ **Receiver বন্ধ থাকলে কী হয়?** Call-এর কিছু হয় না। FreeSWITCH দুবার চেষ্টা করে file হিসেবে `json_cdr_failed/`-এ রেখে দেয়। পরে:

```bash
python3 cdr_receiver.py import /var/log/freeswitch/json_cdr_failed
```

একই CDR দুবার এলেও এক row থাকে (`uuid` হলো primary key)। এই তিন জিনিস (retry, disk, এক row) ছাড়া billing বানাবেন না।

## 15.4 A-leg, B-leg, আর দুবার গোনা

এক call-এ দুটো CDR: caller-এর leg (`direction=inbound`) আর যাকে করা হলো তার (`outbound`)। IVR, queue, transfer হলে আরও।

⚠️ মোট call গুনতে শুধু `direction='inbound'` নিন, না হলে দ্বিগুণ দেখাবে। দুটোকে জোড়ে `bridge_uuid` বা `originating_leg_uuid`।

## 15.5 Report

```bash
python3 cdr_receiver.py report
```

```
দিন         call  ধরেছে  ASR%  গড় কথা(s)
```

| মাপ | মানে | স্বাভাবিক |
|---|---|---|
| **ASR** | ১০০ call-এ কয়টা ধরল | মোবাইলে ৪০-৭০%। হঠাৎ অর্ধেক হলে provider দেখুন |
| **ACD** | গড় কথা | হঠাৎ ১০ সেকেন্ডের নিচে = শব্দ সমস্যা |
| **PDD** | ডায়াল থেকে রিং পর্যন্ত | ৩-৫ সেকেন্ড |

উপযোগী SQL:

```sql
SELECT hangup_cause, COUNT(*) FROM cdr
WHERE start_stamp >= date('now','-1 day') GROUP BY 1 ORDER BY 2 DESC;

SELECT caller, COUNT(*), SUM(billsec) FROM cdr
WHERE callee LIKE '00%' GROUP BY 1 ORDER BY 3 DESC LIMIT 10;
```

দ্বিতীয়টা **fraud ধরার** query: কে হঠাৎ অনেক বিদেশি call করছে।

## 15.6 Hangup cause পড়া

| Cause | SIP | মানে |
|---|---|---|
| `NORMAL_CLEARING` | 200/BYE | স্বাভাবিক শেষ |
| `USER_BUSY` | 486 | ব্যস্ত |
| `NO_ANSWER` | 480 | ধরেনি |
| `ORIGINATOR_CANCEL` | 487 | Caller নিজেই কেটেছে |
| `CALL_REJECTED` | 603/403 | কেটে দিয়েছে বা নিষেধ |
| `UNALLOCATED_NUMBER` | 404 | নম্বর নেই |
| `NO_ROUTE_DESTINATION` | 404 | কোনো নিয়ম মেলেনি |
| `NORMAL_TEMPORARY_FAILURE` | 503 | Provider এখন পারছে না |
| `INCOMPATIBLE_DESTINATION` | 488 | Codec মেলেনি |
| `RECOVERY_ON_TIMER_EXPIRE` | 408/504 | উত্তরই আসেনি |
| `MEDIA_TIMEOUT` | | `rtp-timeout-sec` ধরে কণ্ঠ আসেনি |

কে আগে রেখেছে: `sip_hangup_disposition`। `recv_bye` মানে ওপাশ, `send_bye` মানে আমরা।

**শব্দের মান:** `rtp_audio_in_mos` ঘরটা দেখুন (৫ সেরা)। ৩.৫-এর নিচে বারবার এলে network।

নিজের তথ্য CDR-এ ঢোকাতে শুধু `set` করুন, প্রতিটা channel variable JSON-এ যায়:

```xml
<action application="set" data="campaign=eid2026"/>
```

## Practice

1. Receiver বন্ধ রেখে ৩টা call করুন, চালু করে `import` করুন, একই command দ্বিতীয়বার চালান। Row বাড়ে?
2. এক সপ্তাহের service level বের করার SQL লিখুন (`cc_queue_*` ঘরগুলো `COLS`-এ যোগ করে)।

**Checkpoint:** `billsec` আর `duration`-এর তফাত, আর কেন শুধু `inbound` গুনি।

---

[⬅ পূর্ববর্তী: Recording](14-recording-sounds-tts.md) | [Course home](README.md) | [পরবর্তী: NAT ➡](16-nat-codec-media.md)
