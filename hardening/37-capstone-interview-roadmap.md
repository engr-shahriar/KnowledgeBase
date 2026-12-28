# Module 37: Capstone, Interview ও Expert Roadmap

[⬅ পূর্ববর্তী: Troubleshooting Playbook ও Cheatsheet](36-troubleshooting-cheatsheet.md) | [Course home](README.md)

**Level:** Expert · **সময়:** ১–২ সপ্তাহ · **Hands-on:** হ্যাঁ

---

## 37.1 Capstone: "দোকান" রক্ষা করুন

তিনটা VM:

```
Internet ─► [edge] nginx + WireGuard ─► [app] web app + Docker ─► [db] PostgreSQL
             public IP                    private                  private
```

**কাজ:**

1. তিনটাতেই Module 35-এর checklist
2. `edge`: nftables, 80/443 সবার, 51820/udp, SSH শুধু `wg0`
3. `app`: শুধু `edge` থেকে 8080; container rootless বা `cap_drop: ALL`
4. `db`: শুধু `app` থেকে 5432; internet-এ বের হওয়ার পথ নেই
5. সব log একটা জায়গায়, ৫টা alert
6. Encrypted backup, একটা কপি মোছা যায় না এমন
7. সবটা Ansible-এ, Git-এ
8. **হামলা:** বন্ধু (বা আপনি) বাইরের VM থেকে `nmap`, brute-force, `.env` খোঁজা, port-scan। কোনটা ধরা পড়ল, কত মিনিটে?
9. **দুর্যোগ:** `db` মুছে ফেলুন। কত মিনিটে ফিরল?
10. ৫ পাতার report: নকশা, প্রমাণ, exception, শেখা

| নম্বর | |
|---|---|
| Firewall ও network ভাগ | ২৫ |
| Access (SSH, sudo, VPN) | ২০ |
| App ও container | ১৫ |
| Detection | ১৫ |
| Backup ও restore | ১৫ |
| Automation ও report | ১০ |

৮০+ পেলে আপনি চাকরির জন্য প্রস্তুত।

---

## 37.2 ২৭টা interview প্রশ্ন

1. **নতুন Linux server-এ প্রথম ৫ কাজ?** Update, নিজের user + key, SSH hardening, firewall default deny, monitoring/backup।
2. **DROP বনাম REJECT?** চুপ বনাম জানানো; বাইরে DROP, ভেতরে REJECT সুবিধাজনক।
3. **Stateful firewall কী?** conntrack দিয়ে চেনা connection-এর উত্তর নিজে থেকে চেনে।
4. **iptables-এর table ও chain?** filter, nat, mangle, raw, security; PREROUTING, INPUT, FORWARD, OUTPUT, POSTROUTING।
5. **iptables ও nftables-এর পার্থক্য?** `inet` family, set/map, atomic, এক tool; একই kernel hook।
6. **nftables-এ `accept` কি চূড়ান্ত?** না, একই hook-এর পরের base chain আবার drop করতে পারে। `drop` চূড়ান্ত।
7. **`iptables -P INPUT DROP; iptables -F` চালালে?** নিয়ম যায়, policy থাকে: lockout।
8. **Docker কেন ufw এড়ায়?** DNAT + FORWARD পথ; সমাধান 127.0.0.1-এ publish বা `DOCKER-USER`।
9. **sshd_config-এ একই option দুবার?** প্রথমটা জেতে; `sshd -T` দিয়ে যাচাই।
10. **Port 22 বদলানো কি security?** শব্দ কমায়; আসল সুরক্ষা key + source IP সীমা।
11. **SYN flood ও প্রতিরোধ?** আধা-খোলা connection; syncookies, synproxy, upstream scrubbing।
12. **SUID কী, ঝুঁকি?** মালিকের ক্ষমতায় চলে; baseline ও `nosuid`।
13. **SELinux কিছু আটকালে?** AVC দেখা → restorecon/fcontext → boolean → port; বন্ধ নয়।
14. **sudo-তে `vim` দেওয়ায় সমস্যা?** Shell escape; `sudoedit`।
15. **`docker` group-এর ঝুঁকি?** কার্যত root।
16. **fail2ban-এর সীমা?** হাজার IP-র ধীর হামলা, proxy-র পেছনের IP; key-only login আসল সমাধান।
17. **Backport কী?** পুরনো version-এ patch; শুধু version নম্বর দেখে scanner ভুল বলতে পারে।
18. **Hacked server দেখলে প্রথমে?** বিচ্ছিন্ন করা, প্রমাণ, reboot নয়; root গেলে নতুন করে বানানো।
19. **Ransomware-এর বিরুদ্ধে সেরা প্রস্তুতি?** Immutable/offline backup + পরীক্ষিত restore।
20. **Defense in depth উদাহরণ?** Cloud SG → host firewall → SSH key/VPN → least privilege → MAC → audit → backup।
21. **mangle কখন লাগে?** MARK দিয়ে আলাদা route, CONNMARK দিয়ে উত্তর একই পথে, VPN-এ TCPMSS clamp, DSCP।
22. **nat table-এ কেন DROP নয়?** সে connection-এর শুধু প্রথম packet দেখে; iptables নিজেই DROP নিতে অস্বীকার করে।
23. **Port forward-এ FORWARD নিয়মে কোন port?** ভেতরের নতুনটা, কারণ DNAT PREROUTING-এ আগেই হয়ে গেছে।
24. **ipset কেন, আর সেটা কি firewall?** Hash দিয়ে খোঁজা, তালিকা বড় হলেও গতি প্রায় এক; নিজে আটকায় না, iptables নিয়ম আটকায়।
25. **Blocklist চলন্ত অবস্থায় কীভাবে বদলাবেন?** নতুন set, `ipset swap`, পুরনো destroy; `flush` নয়।
26. **Reboot-এ iptables + ipset ফেরানো?** `ipset-persistent` ও `iptables-persistent`; set আগে, rule পরে।
27. **ufw, firewalld, nftables: কোনটা কখন?** ছোট Ubuntu, Red Hat পরিবার, router/বড় তালিকা/automation।

---

## 37.3 ৯০ দিনের roadmap

| সপ্তাহ | কাজ |
|---|---|
| ১–২ | Module 01–06, নিজের VM শক্ত করা |
| ৩–৫ | Module 07–20, প্রতিদিন ৩০ মিনিট netlab |
| ৬–৭ | Module 21–25 |
| ৮–৯ | Module 26–28 |
| ১০–১১ | Module 29–32, Wazuh |
| ১২–১৩ | Module 33–37, capstone |

---

## 37.4 এর পর কোথায়?

| দিক | অনুশীলন | Certificate (দরকার হলে) |
|---|---|---|
| Defensive / SOC | LetsDefend, Blue Team Labs Online | Security+, CySA+, BTL1 |
| Linux security | SadServers, OverTheWire (Bandit) | RHCSA → RHCE, LFCS |
| Offensive | TryHackMe → Hack The Box | eJPT → OSCP |
| Cloud | নিজের free-tier lab | AWS Security Specialty, CKS |

অনুমতি ছাড়া কোনো আসল server-এ কখনো নয়। ভুল পেলে company-র bug bounty বা `security.txt` দিয়ে জানান।

---

## 37.5 খবর রাখার জায়গা

- নিজের distro-র security mailing list (Ubuntu USN, Debian DSA, RHEL errata) ⭐
- [CISA KEV](https://www.cisa.gov/known-exploited-vulnerabilities-catalog): যেগুলো সত্যিই ব্যবহার হচ্ছে, আগে এগুলো সারান
- [oss-security](https://www.openwall.com/lists/oss-security/)
- [nftables wiki](https://wiki.nftables.org/), [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks), [Mozilla SSL config generator](https://ssl-config.mozilla.org/)

---

## 37.6 ২০ বছরের অভিজ্ঞতা, ১০ লাইনে

1. Update দিন। সত্যিই, শুধু এটা করলেই অর্ধেক জেতা।
2. যা বোঝেন না তা production-এ copy-paste নয়।
3. দ্বিতীয় দরজা খোলা না রেখে firewall ছোঁবেন না।
4. সহজ firewall > চালাক firewall।
5. যা মাপেন না, তা জানেন না: বাইরে থেকে scan করুন।
6. SELinux/AppArmor বন্ধ করা সমাধান নয়।
7. Restore না করা backup, backup নয়।
8. Log এমন জায়গায় রাখুন যেখানে hacker পৌঁছায় না।
9. প্রতিটা ব্যতিক্রমের কারণ ও মেয়াদ লিখুন।
10. নিরাপত্তা একবারের কাজ নয়, অভ্যাস।

---

## ✅ শেষ Checkpoint

- [ ] Capstone সম্পূর্ণ, report লেখা
- [ ] একজন নতুন মানুষকে Module 07-এর দারোয়ানের গল্প শিখিয়েছি
- [ ] নিজের সব server-এ Module 35 করা

অভিনন্দন! 🎉 এখন আপনার server-এর দরজায় টোকা পড়লে আপনি জানবেন কে, কোথা থেকে, আর কেন সে ঢুকতে পারেনি।

---

[⬅ পূর্ববর্তী: Troubleshooting Playbook ও Cheatsheet](36-troubleshooting-cheatsheet.md) | [Course home](README.md)
