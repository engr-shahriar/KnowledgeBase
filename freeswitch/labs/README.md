# FreeSWITCH labs

[⬅ Course home](../README.md)

⚠️ শুধু শেখার VM-এ। `install.sh` আগে `/etc/freeswitch`-এর backup নেয়।

```bash
sudo ./ops/build-from-source.sh      # FreeSWITCH না থাকলে (Module 02)
sudo ./install.sh
sudo systemctl restart freeswitch
sudo cat /root/freeswitch-lab.txt    # SIP ও Event Socket-এর password
```

| File | কী | Module |
|---|---|---|
| [`install.sh`](install.sh) | Vanilla config-এর উপর lab বসায় | 02 |
| [`conf/`](conf/dialplan/default/00_lab.xml) | Dialplan 7000-7700, IVR, queue, gateway | 06-13 |
| [`scripts/pin.lua`](scripts/pin.lua) | PIN দিয়ে call | 17 |
| [`esl/esl.py`](esl/esl.py) | ছোট Event Socket client, package লাগে না | 18 |
| [`esl/monitor.py`](esl/monitor.py) | Live call দেখা | 18 |
| [`esl/outbound_ivr.py`](esl/outbound_ivr.py) | Python IVR (7500) | 19 |
| [`esl/dialer.py`](esl/dialer.py) | নিয়ম মানা dialer | 19 |
| [`esl/xmlcurl_server.py`](esl/xmlcurl_server.py) | User database থেকে | 20 |
| [`esl/cdr_receiver.py`](esl/cdr_receiver.py) | CDR → SQLite, report | 15 |
| [`esl/ai_bridge.py`](esl/ai_bridge.py) | কণ্ঠ AI-এর কাছে (7700) | 23 |
| [`webrtc/`](webrtc/index.html) | Browser phone | 22 |
| [`sipp/register-call.xml`](sipp/register-call.xml) | Load test | 27 |
| [`ops/`](ops/backup.sh) | Build, Docker, backup, metrics, fail2ban, keepalived | 24, 28, 29 |

Python 3.10+ যথেষ্ট, কোনো `pip install` নেই। `provider1.xml` আর `provider2.xml`-এ `CHANGE_ME` ও নমুনা ঠিকানা বদলে নিজের provider বসান; না বদলালে gateway `FAIL_WAIT` দেখাবে, বাকি lab চলবে।
