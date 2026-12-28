# Module 29: CIS Benchmark, OpenSCAP ও Ansible: ১০০ server এক নিয়মে

[⬅ পূর্ববর্তী: Backup ও Ransomware](28-backup-ransomware.md) | [Course home](README.md) | [পরবর্তী: Incident Response ➡](30-incident-response.md)

**Level:** Expert · **সময়:** ৪ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 29.1 হাতে করলে যা হয়

একটা server হাতে শক্ত করলেন। ২০টা? কোনোটায় একটা ধাপ বাদ যাবেই। আর ছয় মাস পর কেউ "একটু পরীক্ষা করতে" কিছু খুলে রেখে যাবে (**drift**)।

সমাধান: **নিয়ম code-এ লিখুন, machine দিয়ে প্রয়োগ ও যাচাই করুন।**

---

## 29.2 CIS Benchmark: দুনিয়ার সম্মিলিত checklist

[CIS](https://www.cisecurity.org/cis-benchmarks) প্রতিটা OS-এর জন্য কয়েকশ পাতার নিয়ম ছাপে, free PDF।

| Level | কার জন্য |
|---|---|
| **Level 1** | প্রায় সব server; কাজ ভাঙে না |
| **Level 2** | বেশি গোপনীয় জায়গা; কিছু জিনিস ভাঙতে পারে |

২০২৬-এর শেষে Ubuntu 26.04 LTS (v1.0.0), Debian 13 (v1.1.0), RHEL/Alma/Rocky 9 (v3.0.0)-এর benchmark আছে।

⭐ CIS-কে অন্ধভাবে ১০০% করবেন না। প্রতিটা "না" কেন, সেটা এক লাইনে লিখে রাখুন (exception তালিকা)। Auditor-ও এটাই চান।

---

## 29.3 স্বয়ংক্রিয় যাচাই

🔴 **OpenSCAP**

```bash
sudo dnf install openscap-scanner scap-security-guide
oscap info /usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml | grep -i cis
sudo oscap xccdf eval --profile xccdf_org.ssgproject.content_profile_cis_server_l1 \
  --report /root/cis-report.html /usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml
```

| অংশ | মানে |
|---|---|
| `xccdf eval` | checklist ধরে পরীক্ষা করো |
| `--profile ...cis_server_l1` | কোন checklist |
| `--report` | সুন্দর HTML ফল |

⚠️ `--remediate` দিলে নিজে ঠিকও করে, SSH/firewall সহ। আগে VM-এ।

🟠 **Ubuntu Pro (USG):**

```bash
sudo pro enable usg && sudo apt install usg
sudo usg audit cis_level1_server
```

সবখানে: `lynis audit system` আর আমাদের `audit.sh`।

---

## 29.4 Ansible দিয়ে hardening ⭐

পুরো playbook: [`labs/ansible/hardening.yml`](labs/ansible/hardening.yml)। একটা অংশ ভেঙে:

```yaml
    - name: Harden sshd
      ansible.builtin.copy:
        src: ../conf/00-hardening-sshd.conf
        dest: /etc/ssh/sshd_config.d/00-hardening.conf
        mode: "0600"
        validate: /usr/sbin/sshd -t -f %s
      notify: Restart ssh
```

| লাইন | মানে |
|---|---|
| `name` | মানুষের জন্য নাম |
| `copy` | এই file ওই server-এ রাখো |
| `validate` | বসানোর **আগে** বানান পরীক্ষা; ভুল হলে বসাবে না ⭐ |
| `notify` | শুধু file বদলালে তবেই restart |

Playbook-এর প্রথম কাজটা খেয়াল করুন: admin-এর SSH key server-এ আছে কি না দেখে, না থাকলে **থেমে যায়**। নিজেকে আটকে ফেলার আগে নিরাপত্তা-জাল।

```bash
pipx install --include-deps ansible
cd labs/ansible
nano inventory.ini hardening.yml                                  # নিজের IP, admin_user, office_ip ⚠️
ansible-playbook -i inventory.ini hardening.yml --check --diff    # কী বদলাবে, শুধু দেখাও
ansible-playbook -i inventory.ini hardening.yml                   # প্রয়োগ
```

দ্বিতীয়বার চালালে `changed=0` আসা উচিত: এটাই **idempotent**। পরে কোনোদিন `changed=1` এলে মানে কেউ হাত দিয়েছিল।

⚠️ এই playbook-এর syntax ও lint পরীক্ষা করা, কিন্তু আপনার server আপনার মতো। আগে একটা VM, তারপর একটা staging, তারপর `serial: 1` দিয়ে একটা একটা করে production।

💡 আরও পূর্ণ role চাইলে: `devsec.hardening` collection (dev-sec.io) বা ansible-lockdown-এর CIS role। আগে পড়ুন, version বেঁধে দিন। Ansible নতুন হলে [DevOps course-এর Ansible guide](../devops/README.md)।

---

## 29.5 Golden image: জন্ম থেকেই শক্ত

প্রতিবার নতুন server শক্ত না করে, একবার শক্ত image বানান (Packer + Ansible), সব server সেখান থেকে। Patch মানে নতুন image, পুরনোটা ফেলে দেওয়া (**immutable infrastructure**)। কেউ hack করলেও পরের deploy-এ মুছে যায়।

---

## 29.6 CI-তে পরীক্ষা

Firewall config Git-এ থাকলে push-এর আগেই ভুল ধরুন:

```yaml
# .github/workflows/firewall.yml
name: check-firewall
on: [push, pull_request]
permissions:
  contents: read
jobs:
  test:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4
      - run: sudo apt-get update && sudo apt-get install -y nftables
      - run: sudo nft -c -f nftables.conf
```

---

## 29.7 প্রমাণ রাখা

| কী | কত ঘন ঘন |
|---|---|
| `audit.sh` ফল, তারিখসহ | সাপ্তাহিক |
| CIS report | মাসিক |
| User ও sudo তালিকা পর্যালোচনা | ত্রৈমাসিক |
| Restore মহড়া | ত্রৈমাসিক |
| Exception তালিকা পর্যালোচনা | ষান্মাসিক |

ISO 27001, PCI DSS, SOC 2: সব auditor মূলত এই প্রমাণগুলোই চান।

---

## ✅ Checkpoint

- [ ] CIS Level 1 বনাম 2
- [ ] Exception লিখে রাখা
- [ ] `--check --diff` আগে
- [ ] Idempotent ও drift
- [ ] Golden image

## 🧪 Practice

1. VM-এ `audit.sh` → playbook → আবার `audit.sh`। কত নম্বর বাড়ল?
2. Playbook দ্বিতীয়বার চালিয়ে `changed=0` দেখুন, তারপর হাতে একটা setting বদলে আবার চালান।
3. CIS PDF থেকে ৫টা নিয়ম বেছে কেন আছে, নিজের ভাষায় লিখুন।

---

[⬅ পূর্ববর্তী: Backup ও Ransomware](28-backup-ransomware.md) | [Course home](README.md) | [পরবর্তী: Incident Response ➡](30-incident-response.md)
