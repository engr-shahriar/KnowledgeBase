# Ansible: বিস্তারিত guide

কেন Ansible, কীভাবে ব্যবহার, আর প্রতিটি command-এর প্রতিটি অংশ কী করে। এটি [DevOps course-এর Module 15](../15-ansible.md)-এর বিস্তারিত সংস্করণ।

| # | পর্ব | যা শিখবেন |
|---|---|---|
| ১ | [কেন, install, inventory, ad-hoc](01-why-install-inventory-adhoc.md) | idempotency, SSH, `ansible.cfg`, inventory, এক লাইনের command |
| ২ | [Playbook ও module](02-playbooks-modules.md) | playbook গঠন, `--check --diff`, দরকারি module, handler, tag |
| ৩ | [Variable, template, logic](03-variables-templates-logic.md) | variable priority, Jinja2, loop, `when`, `block/rescue`, rolling update |
| ৪ | [Role, Vault, project](04-roles-vault-project.md) | role, collection, Vault, পূর্ণ web+db project, CI, troubleshooting |

[⬅ DevOps course](../README.md)
