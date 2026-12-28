# Ansible ২: Playbook, module ও handler

[⬅ পূর্ববর্তী: Inventory ও ad-hoc](01-why-install-inventory-adhoc.md) | [Ansible guide](README.md) | [পরবর্তী: Variable ও template ➡](03-variables-templates-logic.md)

<!-- {% raw %} -->

---

## ১. কেন playbook?

Ad-hoc command মনে রাখা যায় না, review করা যায় না। **Playbook** হলো কাজগুলো file-এ লেখা, Git-এ রাখা, বারবার চালানো।

## ২. YAML-এর ৪টি নিয়ম

```yaml
name: shop          # key: value  (colon-এর পরে space)
ports:              # list
  - 80
  - 443
user:               # ভেতরের object: space দিয়ে indent, tab নয়
  name: deploy
note: "a: b"        # value-তে colon থাকলে quote
```

## ৩. প্রথম playbook

```yaml
# web.yml
---
- name: Web server প্রস্তুত করা
  hosts: web
  become: true

  tasks:
    - name: Nginx install করা
      ansible.builtin.apt:
        name: nginx
        state: present
        update_cache: true
        cache_valid_time: 3600

    - name: Home page বসানো
      ansible.builtin.copy:
        content: "<h1>Hello from {{ inventory_hostname }}</h1>\n"
        dest: /var/www/html/index.html
        owner: root
        group: root
        mode: "0644"

    - name: Nginx চালু ও boot-এ enable
      ansible.builtin.service:
        name: nginx
        state: started
        enabled: true
```

| অংশ | মানে |
|---|---|
| `---` | YAML document শুরু |
| `- name:` (প্রথমটা) | একটি **play**-এর বর্ণনা |
| `hosts: web` | কোন host-এ |
| `become: true` | sudo |
| `tasks:` | ক্রমানুসারে কাজ |
| `cache_valid_time: 3600` | ১ ঘণ্টার মধ্যে update হয়ে থাকলে আবার `apt update` নয় |
| `{{ inventory_hostname }}` | host-এর ডাকনাম বসবে |
| `mode: "0644"` | মালিক পড়া+লেখা, বাকিরা পড়া; **quote দিন** |
| `state: started` | বন্ধ থাকলে চালু করো |

## ৪. চালানো

```bash
ansible-playbook web.yml --syntax-check
ansible-playbook web.yml --list-tasks
ansible-playbook web.yml --check --diff
ansible-playbook web.yml
ansible-playbook web.yml --limit web1 -v
ansible-playbook web.yml --start-at-task "Home page বসানো"
ansible-playbook web.yml --step
```

| Option | মানে |
|---|---|
| `--syntax-check` | শুধু YAML/গঠন যাচাই |
| `--list-tasks` | কী কী task আছে |
| `--check` | dry run: কিছু বদলাবে না |
| `--diff` | file-এর আগে/পরে দেখাও |
| `--limit` | host সীমিত |
| `--start-at-task` | মাঝখান থেকে শুরু |
| `--step` | প্রতি task-এ জিজ্ঞেস |

শেষের **PLAY RECAP**:

```
web1 : ok=4  changed=2  unreachable=0  failed=0  skipped=0
```

আবার চালালে `changed=0` হওয়া উচিত।

## ৫. সবচেয়ে দরকারি module

```yaml
- name: কয়েকটা package
  ansible.builtin.apt:
    name: [git, curl, ufw]
    state: present

- name: group ও user
  ansible.builtin.group:
    name: deploy

- ansible.builtin.user:
    name: deploy
    group: deploy
    groups: [sudo]
    append: true              # আগের group মুছো না
    shell: /bin/bash

- ansible.posix.authorized_key:
    user: deploy
    key: "{{ lookup('file', 'files/deploy.pub') }}"

- name: folder
  ansible.builtin.file:
    path: /opt/shop
    state: directory          # file মুছতে state: absent, symlink-এ state: link
    owner: deploy
    mode: "0755"

- name: একটা লাইন নিশ্চিত করা
  ansible.builtin.lineinfile:
    path: /etc/ssh/sshd_config
    regexp: '^#?PasswordAuthentication'
    line: 'PasswordAuthentication no'
    validate: '/usr/sbin/sshd -t -f %s'

- name: repo নামানো
  ansible.builtin.git:
    repo: https://github.com/example/shop.git
    dest: /opt/shop/app
    version: v1.2.0

- name: download
  ansible.builtin.get_url:
    url: https://example.com/tool.tar.gz
    dest: /tmp/tool.tar.gz
    checksum: "sha256:<hash>"

- name: firewall-এ SSH খোলা
  community.general.ufw:
    rule: allow
    port: "22"
    proto: tcp
```

| অংশ | মানে |
|---|---|
| `lookup('file', ...)` | **control node**-এর file পড়ো |
| `regexp` | কোন লাইনটা বদলাবে |
| `validate` | বসানোর আগে পরীক্ষা; `%s` = সাময়িক file। ভুল config-এ lock out হওয়া থেকে বাঁচায় |
| `checksum` | download আসল কিনা |

### `command`/`shell` idempotent করা

```yaml
- ansible.builtin.command: /opt/shop/init-db.sh
  args:
    creates: /opt/shop/.db-initialized    # এই file থাকলে আর চালাবে না

- ansible.builtin.command: nginx -v
  register: ver
  changed_when: false                     # শুধু পড়া, কিছু বদলায় না
```

## ৬. Handler: বদলালে তবেই restart

```yaml
  tasks:
    - name: Nginx config
      ansible.builtin.copy:
        src: files/nginx.conf
        dest: /etc/nginx/nginx.conf
        validate: nginx -t -c %s
      notify: Reload nginx

  handlers:
    - name: Reload nginx
      ansible.builtin.service:
        name: nginx
        state: reloaded
```

| নিয়ম | ব্যাখ্যা |
|---|---|
| `notify` | task `changed` হলে তবেই handler-কে ডাকে |
| কখন চলে | play-এর সব task শেষে, **একবার** |
| এখনই চালাতে | `- ansible.builtin.meta: flush_handlers` |
| `restarted` vs `reloaded` | reload সংযোগ না কেটে config পড়ে |

## ৭. Tag: বেছে চালানো

```yaml
    - name: config বসানো
      ansible.builtin.copy: { src: app.conf, dest: /etc/app.conf }
      tags: [config]
```

```bash
ansible-playbook web.yml --tags config
ansible-playbook web.yml --skip-tags config
```

## 🧪 Practice

1. উপরের `web.yml` দুবার চালান, `changed=0` দেখুন।
2. Server-এ হাতে `index.html` বদলে `--check --diff` চালান।
3. Handler যোগ করে দেখুন config না বদলালে reload হয় না।

<!-- {% endraw %} -->

---

[⬅ পূর্ববর্তী: Inventory ও ad-hoc](01-why-install-inventory-adhoc.md) | [Ansible guide](README.md) | [পরবর্তী: Variable ও template ➡](03-variables-templates-logic.md)
