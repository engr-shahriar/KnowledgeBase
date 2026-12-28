# Module 11: Security ও Troubleshooting

[⬅ পূর্ববর্তী](10-migration-passthrough-automation.md) | [Course home](README.md) | [পরবর্তী ➡](12-project-and-cheatsheet.md)

**Level:** Advanced · **সময়:** ২ ঘণ্টা

## ১. Security checklist

- [ ] Host ন্যূনতম রাখুন, নিয়মিত update
- [ ] `libvirt` group শুধু বিশ্বস্ত admin
- [ ] **sVirt** (SELinux/AppArmor) বন্ধ করবেন না: এক VM-এর process অন্য VM-এর disk পড়তে পারে না
- [ ] libvirt TCP port খোলা রাখবেন না; `qemu+ssh://` ব্যবহার করুন
- [ ] VNC শুধু `127.0.0.1`-এ, SSH tunnel দিয়ে
- [ ] Management network ও VM network আলাদা
- [ ] Guest-এর বাড়তি virtual device সরান
- [ ] Backup encrypt করুন, restore পরীক্ষা করুন

```bash
ps -eZ | grep qemu                 # RHEL: SELinux label (svirt_t)
sudo aa-status | grep libvirt      # Ubuntu: AppArmor profile
```

SELinux-এ অন্য folder ব্যবহার করতে:

```bash
sudo semanage fcontext -a -t virt_image_t "/data/vms(/.*)?"
sudo restorecon -Rv /data/vms
```

`fcontext -a` = নিয়ম যোগ; `-t` = label; `restorecon -Rv` = ভেতরের সব file-এ প্রয়োগ।

## ২. Log কোথায়

```bash
sudo journalctl -u libvirtd -f          # RHEL: -u virtqemud
sudo tail -50 /var/log/libvirt/qemu/web1.log
virsh domstate web1 --reason
sudo dmesg | tail
```

`--reason` = কেন এই অবস্থায় (crashed, paused কেন)।

## ৩. সাধারণ সমস্যা

| লক্ষণ | কারণ | সমাধান |
|---|---|---|
| `Permission denied` disk/ISO-তে | QEMU user পড়তে পারে না | `/var/lib/libvirt/images`-এ রাখুন, label/permission ঠিক করুন |
| `Could not access KVM kernel module` | BIOS বন্ধ বা module নেই | [Module 02](02-install-and-host-check.md) |
| `network 'default' is not active` | network বন্ধ | `virsh net-start default` |
| `Unable to find 'dnsmasq'` | package নেই | `dnsmasq-base` / `dnsmasq` install |
| `virsh list` খালি | ভুল URI | `virsh uri`, `-c qemu:///system` |
| VM `paused` হয়ে থাকে | host disk ভরা | `df -h`, জায়গা করে `virsh resume` |
| `Failed to get "write" lock` | disk অন্য VM/process ব্যবহার করছে | দুই VM-কে একই disk দেবেন না |
| `shutdown` কাজ করে না | guest ACPI শুনছে না | guest-এ agent; `virsh shutdown web1 --mode agent` |
| IP পায় না | DHCP/firewall/bridge | `tcpdump`, `net-dhcp-leases` |
| `domain already exists` | আগের সংজ্ঞা আছে | `virsh undefine` |
| boot-এ `No bootable device` | ভুল disk/bus বা boot order | `domblklist`, `dumpxml` |

## ৪. Guest উদ্ধার

```bash
virsh destroy web1
sudo virt-rescue -d web1            # বন্ধ VM-এর disk নিয়ে rescue shell
sudo virt-customize -d web1 --root-password password:NewPass --selinux-relabel
```

## ৫. ধাপে ধাপে ভাবুন

1. VM কি চলছে? `virsh domstate --reason`
2. Console-এ কী দেখায়? `virsh console`
3. Network আছে? `domiflist`, `net-list`
4. Disk ঠিক? `domblklist`, `qemu-img info`, `df -h`
5. Log কী বলে?

## 🧪 Practice

ইচ্ছা করে `default` network থামান, disk file-এর নাম বদলান; error পড়ে সমাধান করুন।

---

[⬅ পূর্ববর্তী](10-migration-passthrough-automation.md) | [Course home](README.md) | [পরবর্তী ➡](12-project-and-cheatsheet.md)
