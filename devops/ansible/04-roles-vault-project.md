# Ansible ৪: Role, Vault, পূর্ণ project ও troubleshooting

[⬅ পূর্ববর্তী: Variable ও template](03-variables-templates-logic.md) | [Ansible guide](README.md)

<!-- {% raw %} -->

---

## ১. Role: কেন?

৩০০ লাইনের এক playbook পড়া ও পুনর্ব্যবহার করা যায় না। **Role** কাজকে নির্দিষ্ট folder-এ ভাগ করে।

```bash
ansible-galaxy role init roles/nginx
```

`ansible-galaxy` = role/collection-এর tool; `role init` = খালি কাঠামো বানাও।

| Folder | কী থাকে |
|---|---|
| `tasks/main.yml` | কাজ |
| `handlers/main.yml` | handler |
| `templates/` | `.j2` |
| `files/` | হুবহু copy করার file |
| `defaults/main.yml` | সহজে বদলানো যায় এমন default |
| `vars/main.yml` | সহজে বদলাতে না দেওয়ার মান |
| `meta/main.yml` | dependency, তথ্য |

## ২. পূর্ণ project: web + app + db

```
shop-infra/
├── ansible.cfg
├── requirements.yml
├── inventory/prod/{hosts.ini, group_vars/{all/{vars.yml,vault.yml}, web.yml}}
├── site.yml
└── roles/{common, nginx, postgres}/
```

```yaml
# site.yml
- name: সব server-এর ভিত্তি
  hosts: all
  become: true
  roles: [common]

- name: Database
  hosts: db
  become: true
  roles: [postgres]

- name: Web
  hosts: web
  become: true
  roles: [nginx]
```

```yaml
# roles/common/tasks/main.yml
- name: দরকারি package
  ansible.builtin.apt:
    name: [curl, git, ufw, fail2ban]
    update_cache: true

- name: SSH খোলা রাখা (firewall চালুর আগে)
  community.general.ufw: { rule: allow, port: "22", proto: tcp }

- name: firewall চালু
  community.general.ufw: { state: enabled, policy: deny }

- name: time zone
  community.general.timezone: { name: Asia/Dhaka }
```

```yaml
# roles/postgres/tasks/main.yml
- ansible.builtin.apt:
    name: [postgresql, python3-psycopg2]     # psycopg2 = module-এর দরকারি Python library

- community.postgresql.postgresql_db:
    name: shop
  become_user: postgres

- community.postgresql.postgresql_user:
    name: shop
    password: "{{ db_password }}"
  become_user: postgres
  no_log: true
```

`become_user: postgres` = sudo দিয়ে `postgres` user হয়ে চালাও। সাধারণ user দিয়ে ঢুকে অন্য সাধারণ user হতে গেলে server-এ `acl` package লাগতে পারে। অন্য server থেকে database-এ ঢোকাতে `listen_addresses`, `pg_hba.conf` ও firewall port 5432 আলাদা করে সেট করতে হবে।

```yaml
# roles/nginx/tasks/main.yml
- ansible.builtin.apt:
    name: nginx

- ansible.builtin.template:
    src: shop.conf.j2
    dest: /etc/nginx/conf.d/shop.conf
  notify: Reload nginx

- community.general.ufw: { rule: allow, port: "80", proto: tcp }

- ansible.builtin.service: { name: nginx, state: started, enabled: true }
```

```yaml
# roles/nginx/handlers/main.yml
- name: Reload nginx
  ansible.builtin.service: { name: nginx, state: reloaded }
```

### বাইরের collection

```yaml
# requirements.yml
collections:
  - name: community.general
  - name: community.postgresql
  - name: ansible.posix
roles:
  - name: geerlingguy.docker
```

```bash
ansible-galaxy install -r requirements.yml
```

`-r` = file-এর তালিকা থেকে সব নামাও। Production-এ `version:` দিয়ে pin করুন।

## ৩. Vault: secret encrypt

```yaml
# group_vars/all/vars.yml
db_password: "{{ vault_db_password }}"
```

```bash
ansible-vault create inventory/prod/group_vars/all/vault.yml   # নতুন encrypted file
ansible-vault edit   inventory/prod/group_vars/all/vault.yml
ansible-vault view   inventory/prod/group_vars/all/vault.yml
ansible-vault encrypt secrets.yml                               # আগের file encrypt
ansible-vault encrypt_string 'S3cret!' --name vault_api_key     # শুধু একটা মান
ansible-vault rekey  inventory/prod/group_vars/all/vault.yml    # password বদল
```

চালানো:

```bash
ansible-playbook -i inventory/prod/hosts.ini site.yml --ask-vault-pass
ansible-playbook -i inventory/prod/hosts.ini site.yml --vault-password-file ~/.vault_pass
```

`-i` = কোন inventory; `--ask-vault-pass` = password জিজ্ঞেস; `--vault-password-file` = file থেকে (CI-তে; file Git-এ নয়, `chmod 600`)।

## ৪. মান যাচাই ও CI

```bash
pipx install ansible-lint
ansible-lint site.yml                  # খারাপ অভ্যাস ধরে
```

**Molecule** দিয়ে role test করা যায় (container-এ চালিয়ে idempotence যাচাই)।

Jenkins থেকে চালানো ([Jenkins guide](../jenkins/README.md)):

```groovy
stage('Configure') {
    steps {
        withCredentials([file(credentialsId: 'vault-pass', variable: 'VAULT_FILE')]) {
            sshagent(['ansible-key']) {
                sh '''
                    ansible-galaxy install -r requirements.yml
                    ansible-playbook -i inventory/prod/hosts.ini site.yml \
                        --vault-password-file "$VAULT_FILE" --diff
                '''
            }
        }
    }
}
```

Agent-এ Ansible install থাকতে হবে আর server-দের host key `known_hosts`-এ থাকতে হবে।

## ৫. গতি বাড়ানো

```ini
[defaults]
forks = 20
gathering = smart
fact_caching = jsonfile
fact_caching_connection = .facts

[ssh_connection]
pipelining = True
```

`pipelining` = SSH-এর আসা-যাওয়া কমায়। Facts না লাগলে `gather_facts: false`।

## ৬. Troubleshooting

| Error | কারণ | সমাধান |
|---|---|---|
| `UNREACHABLE` | SSH সমস্যা | `ssh -i key user@host`, `-vvvv` |
| `Missing sudo password` | sudo password চায় | `-K` বা সীমিত NOPASSWD |
| `/usr/bin/python3: not found` | target-এ Python নেই | `raw` module দিয়ে python3 বসান |
| `couldn't resolve module/action` | collection নেই বা নাম ভুল | `ansible-galaxy collection install ...` |
| YAML parse error | tab বা indent | `--syntax-check` |
| `VARIABLE IS NOT DEFINED` | বানান বা ভুল group | `ansible-inventory --host web1` |
| প্রতিবার `changed` | `shell`/`command` | `creates`, `changed_when`, বা ঠিক module |

```bash
ansible web1 -m ansible.builtin.raw -a "apt-get install -y python3" --become
ansible-inventory --host web1          # এই host কোন কোন variable পাচ্ছে
ansible-config dump --only-changed     # কোন setting default থেকে আলাদা
```

`raw` = Python ছাড়া সরাসরি SSH command।

## ৭. Best practice ও interview

- সব task-এ `name`, পূর্ণ module নাম, secret Vault-এ, আগে `--check --diff`, prod-এ `serial`
- প্রশ্ন: idempotency কী? `command` vs `shell`? handler কখন চলে? `defaults` vs `vars`? agentless-এর সুবিধা-অসুবিধা?

## 🧪 Practice

১টা web ও ১টা db VM-এ উপরের project চালান, DB password Vault-এ রাখুন, দ্বিতীয় run-এ `changed=0` করুন।

<!-- {% endraw %} -->

---

[⬅ পূর্ববর্তী: Variable ও template](03-variables-templates-logic.md) | [Ansible guide](README.md)
