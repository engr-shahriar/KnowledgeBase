# Ansible ৩: Variable, template, loop, শর্ত ও error সামলানো

[⬅ পূর্ববর্তী: Playbook](02-playbooks-modules.md) | [Ansible guide](README.md) | [পরবর্তী: Role, Vault ও project ➡](04-roles-vault-project.md)

<!-- {% raw %} -->

---

## ১. Variable: কেন ও কোথায়

একই playbook dev আর prod-এ চলবে, শুধু মান আলাদা।

```yaml
  vars:
    app_port: 3000
    app_name: shop
  tasks:
    - ansible.builtin.debug:
        msg: "{{ app_name }} port {{ app_port }}-এ চলবে"
```

`debug` = পর্দায় মান দেখায়। Value `{{` দিয়ে শুরু হলে পুরোটা quote করুন: `"{{ x }}"`।

```
inventory/
├── hosts.ini
├── group_vars/
│   ├── all.yml        # সবার জন্য
│   └── web.yml        # web group
└── host_vars/
    └── web1.yml       # শুধু web1
```

**Priority (কম থেকে বেশি, সংক্ষেপে):** role `defaults` < `group_vars/all` < group_vars < host_vars < play `vars` < role `vars` < task `vars` < `-e`।

```bash
ansible-playbook site.yml -e app_port=8080            # -e = extra var, সবার উপরে
ansible-playbook site.yml -e @prod.yml                # file থেকে (@)
```

## ২. Facts ও register

```yaml
- ansible.builtin.debug:
    msg: "{{ ansible_facts['distribution'] }}, RAM {{ ansible_facts['memtotal_mb'] }} MB"

- name: disk দেখা
  ansible.builtin.command: df -h /
  register: disk
  changed_when: false

- ansible.builtin.debug:
    var: disk.stdout_lines
```

`register` = ফল variable-এ রাখো: `.stdout`, `.stderr`, `.rc` (exit code), `.changed`।

## ৩. Template (Jinja2)

```jinja
# templates/shop.conf.j2
# {{ ansible_managed }}
upstream app {
{% for h in groups['web'] %}
    server {{ hostvars[h]['ansible_host'] }}:{{ app_port }};
{% endfor %}
}
server {
    listen {{ http_port | default(80) }};
    server_name {{ domain }};
{% if enable_gzip | default(true) %}
    gzip on;
{% endif %}
    location / { proxy_pass http://app; }
}
```

```yaml
- ansible.builtin.template:
    src: templates/shop.conf.j2
    dest: /etc/nginx/conf.d/shop.conf
    mode: "0644"
  notify: Reload nginx
```

| Syntax | মানে |
|---|---|
| `{{ x }}` | মান বসাও |
| `{% for %}` / `{% if %}` | loop / শর্ত |
| `\| default(80)` | filter: না থাকলে 80 |
| `groups['web']` | web group-এর সব host |
| `hostvars[h]` | অন্য host-এর variable |

দরকারি filter: `upper`, `join(',')`, `int`, `length`, `to_nice_yaml`, `password_hash('sha512')`, `b64encode`।

## ৪. Loop

```yaml
- ansible.builtin.user:
    name: "{{ item.name }}"
    groups: "{{ item.groups }}"
    append: true
  loop:
    - { name: rina, groups: sudo }
    - { name: karim, groups: www-data }
  loop_control:
    label: "{{ item.name }}"      # output ছোট রাখো

- name: service সুস্থ হওয়া পর্যন্ত অপেক্ষা
  ansible.builtin.uri:
    url: "http://localhost:{{ app_port }}/health"
  register: r
  until: r.status == 200
  retries: 10
  delay: 3
```

`until/retries/delay` = সফল না হওয়া পর্যন্ত ৩ সেকেন্ড পরপর, ১০ বার পর্যন্ত। package list-এ loop নয়, `name:`-এ list দিন (দ্রুত)।

## ৫. শর্ত: `when`

```yaml
- ansible.builtin.apt:
    name: nginx
  when: ansible_facts['os_family'] == "Debian"

- ansible.builtin.dnf:
    name: nginx
  when: ansible_facts['os_family'] == "RedHat"

- ansible.builtin.debug:
    msg: "disk প্রায় ভরা"
  when:                      # list = সব সত্য হতে হবে (AND)
    - disk.rc == 0
    - "'9' in disk.stdout"
```

`when`-এ `{{ }}` লাগে না। শর্তের ফল সত্যিকারের true/false হতে হবে: `when: mylist | length > 0` লিখুন, শুধু `when: mylist` নয়।

## ৬. Error সামলানো

```yaml
- block:
    - name: নতুন version বসানো
      ansible.builtin.git:
        repo: https://github.com/example/shop.git
        dest: /opt/shop
        version: "{{ new_version }}"
    - name: restart
      ansible.builtin.service: { name: shop, state: restarted }
  rescue:
    - name: আগের version-এ ফেরা
      ansible.builtin.git:
        repo: https://github.com/example/shop.git
        dest: /opt/shop
        version: "{{ old_version }}"
    - ansible.builtin.service: { name: shop, state: restarted }
  always:
    - ansible.builtin.debug: { msg: "deploy চেষ্টা শেষ" }
```

`block` = চেষ্টা করো, `rescue` = fail হলে, `always` = যা-ই হোক।

| Keyword | মানে |
|---|---|
| `failed_when:` | কখন fail ধরব নিজে ঠিক করা |
| `changed_when:` | কখন changed ধরব |
| `ignore_errors: true` | fail হলেও এগোও (কম ব্যবহার করুন) |
| `no_log: true` | secret-ওয়ালা task-এর output লুকাও |
| `any_errors_fatal: true` | এক host fail করলে সব থামাও |

## ৭. Rolling update

```yaml
- hosts: web
  serial: 1                       # একবারে ১টা (বা "30%")
  max_fail_percentage: 0
  pre_tasks:
    - name: load balancer থেকে সরাও
      ansible.builtin.command: /usr/local/bin/lb-remove {{ inventory_hostname }}
      delegate_to: lb1
  tasks:
    - ansible.builtin.import_tasks: deploy.yml
  post_tasks:
    - name: ফিরিয়ে দাও
      ansible.builtin.command: /usr/local/bin/lb-add {{ inventory_hostname }}
      delegate_to: lb1
```

`delegate_to` = কাজটা অন্য machine-এ চালাও; `lb-remove` আপনার নিজের script-এর উদাহরণ।

## 🧪 Practice

1. `group_vars/web.yml`-এ `app_port` রেখে template বানান, `-e` দিয়ে override করুন।
2. একটা task ইচ্ছা করে fail করিয়ে `rescue` দেখুন।

<!-- {% endraw %} -->

---

[⬅ পূর্ববর্তী: Playbook](02-playbooks-modules.md) | [Ansible guide](README.md) | [পরবর্তী: Role, Vault ও project ➡](04-roles-vault-project.md)
