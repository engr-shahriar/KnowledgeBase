# Ansible ১: কেন, install, inventory ও ad-hoc command

[Ansible guide](README.md) | [পরবর্তী: Playbook ➡](02-playbooks-modules.md)

<!-- {% raw %} -->

---

## ১. কেন Ansible?

ধরুন ২০টা server-এ Nginx বসাতে, একটা user বানাতে আর config বদলাতে হবে।

| হাতে / shell script | Ansible |
|---|---|
| ২০ বার SSH | এক command |
| script দুবার চালালে ভাঙতে পারে | দুবার চালালেও ফল একই (**idempotent**) |
| কোন server-এ কী আছে কেউ জানে না | code-ই documentation |
| প্রতি server-এ আলাদা ভুল | সব server হুবহু একই |

**Idempotent** মানে: আপনি "কী করো" বলেন না, বলেন "শেষে অবস্থা কী থাকবে"। আগেই সেই অবস্থায় থাকলে Ansible কিছু বদলায় না।

**Agentless:** target server-এ Ansible install করতে হয় না। লাগে শুধু SSH আর Python।

```
[ Control node: আপনার laptop / CI ]
      │ SSH
      ├──▶ web1   (managed node)
      ├──▶ web2
      └──▶ db1
```

| শব্দ | মানে |
|---|---|
| Control node | যেখান থেকে Ansible চালান (Linux/macOS/WSL; native Windows নয়) |
| Managed node | যে server configure হয় |
| Inventory | server-এর তালিকা |
| Module | একটা নির্দিষ্ট কাজের যন্ত্র (`apt`, `copy`, `service`) |
| Task | module-কে argument দিয়ে ডাকা |
| Playbook | task-এর সাজানো তালিকা (YAML) |
| Role | পুনর্ব্যবহারযোগ্য folder কাঠামো |
| Facts | server থেকে নিজে সংগ্রহ করা তথ্য |
| Collection | module ও role-এর প্যাকেট |

**Terraform vs Ansible:** Terraform server **বানায়**, Ansible server-এর **ভেতরে** সাজায়।

---

## ২. Install (control node)

```bash
sudo apt update
sudo apt install -y pipx
pipx ensurepath
pipx install --include-deps ansible
ansible --version
```

| অংশ | মানে |
|---|---|
| `pipx` | Python-এর command-line app আলাদা পরিবেশে বসায়, system Python নষ্ট হয় না |
| `ensurepath` | `~/.local/bin` PATH-এ যোগ করে (নতুন terminal খুলুন) |
| `--include-deps` | `ansible-playbook` ইত্যাদি সব command পাওয়ার জন্য |
| `ansible` | পূর্ণ package (ansible-core + অনেক collection) |
| `--version` | version, config file, Python দেখায় |

💡 সবচেয়ে নতুন ansible-core (২.২২)-এর control node-এ Python 3.13+ লাগে। পুরনো Python-এ pip নিজে একটু আগের version বসাবে; সেটাও কাজ করবে।

## ৩. SSH প্রস্তুতি

```bash
ssh-keygen -t ed25519 -f ~/.ssh/ansible -C "ansible"
ssh-copy-id -i ~/.ssh/ansible.pub ubuntu@192.168.56.11
ssh -i ~/.ssh/ansible ubuntu@192.168.56.11 "hostname"
```

| অংশ | মানে |
|---|---|
| `ssh-keygen -t ed25519` | নতুন key জোড়া |
| `-f` | কোন file-এ |
| `ssh-copy-id -i key.pub user@host` | server-এর `authorized_keys`-এ public key বসায় |
| শেষের `"hostname"` | login করে শুধু এই command চালায়; password না চাইলে সফল |

## ৪. Project folder ও config

```
ansible-lab/
├── ansible.cfg
├── inventory/
│   ├── hosts.ini
│   └── group_vars/
└── playbooks
```

```ini
# ansible.cfg
[defaults]
inventory = ./inventory/hosts.ini
remote_user = ubuntu
private_key_file = ~/.ssh/ansible
forks = 10
host_key_checking = True
```

`forks = 10` = একসাথে ১০টা host-এ কাজ। `host_key_checking` চালু রাখুন।

⚠️ কেউ লিখতে পারে এমন (world-writable) folder-এর `ansible.cfg` Ansible নিরাপত্তার জন্য উপেক্ষা করে (WSL-এর `/mnt/c`-তে প্রায়ই ঘটে)।

## ৫. Inventory

```ini
# inventory/hosts.ini
[web]
web1 ansible_host=192.168.56.11
web2 ansible_host=192.168.56.12

[db]
db1 ansible_host=192.168.56.21

[prod:children]
web
db

[web:vars]
http_port=80
```

| অংশ | মানে |
|---|---|
| `[web]` | group-এর নাম |
| `web1` | host-এর ডাকনাম |
| `ansible_host=` | আসল IP/DNS |
| `[prod:children]` | group-দের group |
| `[web:vars]` | পুরো group-এর variable |

YAML রূপ:

```yaml
all:
  children:
    web:
      hosts:
        web1: { ansible_host: 192.168.56.11 }
        web2: { ansible_host: 192.168.56.12 }
```

যাচাই:

```bash
ansible-inventory --graph          # group গাছ আকারে
ansible-inventory --list           # সব variable সহ JSON
ansible web --list-hosts           # web group-এ কারা
```

---

## ৬. Ad-hoc command: এক লাইনের কাজ

গঠন:

```
ansible  <কোন host>  -m <module>  -a "<argument>"  [option]
```

```bash
ansible all -m ansible.builtin.ping
ansible web -m ansible.builtin.command -a "uptime"
ansible web -m ansible.builtin.shell -a "ps aux | grep nginx | wc -l"
ansible web -m ansible.builtin.apt -a "name=htop state=present update_cache=true" --become
ansible web -m ansible.builtin.copy -a "src=./motd dest=/etc/motd mode=0644" --become
ansible web -m ansible.builtin.service -a "name=nginx state=restarted" --become
ansible db1 -m ansible.builtin.setup -a "filter=ansible_distribution*"
```

| অংশ | মানে |
|---|---|
| `all` | সব host (`web`, `web1`, `web:db`, `all:!db` ও চলে) |
| `-m` | কোন module |
| `ping` | SSH + Python ঠিক আছে কিনা; উত্তর `pong` (network ping নয়) |
| `command` | সরাসরি command; pipe, `>` কাজ করে না |
| `shell` | shell দিয়ে; pipe কাজ করে |
| `-a` | module-এর argument |
| `state=present` | থাকতে হবে (`absent` = থাকবে না) |
| `update_cache=true` | আগে `apt update` |
| `--become` / `-b` | sudo হয়ে |
| `-K` | sudo password চাও |
| `setup` | facts সংগ্রহ; `filter` দিয়ে বাছাই |

ফলের রঙ: সবুজ `SUCCESS` (বদল নেই), হলুদ `CHANGED`, লাল `FAILED`/`UNREACHABLE`।

দরকারি option: `-v/-vvv` (বিস্তারিত), `--limit web1`, `--check` (শুধু দেখাও কী হতো), `--diff` (কী লাইন বদলাবে)।

সাহায্য:

```bash
ansible-doc -l | grep postgres      # module খোঁজো
ansible-doc ansible.builtin.copy    # এক module-এর পূর্ণ manual
```

`ansible.builtin.copy` হলো পূর্ণ নাম (**FQCN**): `namespace.collection.module`।

## 🧪 Practice

VM না থাকলে Multipass দিয়ে দুটো বানান: `multipass launch --name web1`।

1. `ansible all -m ansible.builtin.ping` সফল করুন।
2. `htop` দুবার install করুন; দ্বিতীয়বার রঙ বদলায় কেন?
3. `command` দিয়ে pipe চালিয়ে ভুলটা দেখুন, তারপর `shell` দিয়ে করুন।

<!-- {% endraw %} -->

---

[Ansible guide](README.md) | [পরবর্তী: Playbook ➡](02-playbooks-modules.md)
