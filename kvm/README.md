# KVM ও libvirt: শূন্য থেকে Expert

> Linux-এ virtualization শেখার ধাপে ধাপে course। প্রতিটি command-এর অংশগুলো ভেঙে ব্যাখ্যা করা।
> আগে জানা থাকলে ভালো: Linux-এর মূল command ([Linux Administrator course](../linux/README.md))।

## Module তালিকা

| # | Module |
|---|---|
| 01 | [Virtualization, KVM, QEMU ও libvirt: আগে ধারণা](01-virtualization-and-kvm-concepts.md) |
| 02 | [Host যাচাই ও Install (Ubuntu/Debian ও RHEL)](02-install-and-host-check.md) |
| 03 | [প্রথম VM: virt-install-এর প্রতিটি অংশ](03-first-vm-virt-install.md) |
| 04 | [virsh দিয়ে দৈনিক পরিচালনা ও Domain XML](04-virsh-and-domain-xml.md) |
| 05 | [Storage: qcow2, qemu-img, pool ও volume](05-storage.md) |
| 06 | [Snapshot, Clone ও Backup](06-snapshots-clone-backup.md) |
| 07 | [Networking: NAT, Bridge, Isolated](07-networking.md) |
| 08 | [Cloud image, cloud-init ও Template](08-cloud-init-templates.md) |
| 09 | [Performance tuning ও Monitoring](09-performance-monitoring.md) |
| 10 | [Live migration, PCI passthrough ও Automation](10-migration-passthrough-automation.md) |
| 11 | [Security ও Troubleshooting](11-security-troubleshooting.md) |
| 12 | [Capstone project, Cheat sheet ও Interview](12-project-and-cheatsheet.md) |

## Lab-এর জন্য যা লাগবে

Ubuntu 24.04+ বা Rocky/Alma 9+ চলছে এমন machine, CPU virtualization চালু (বা nested virtualization সহ VM), ৮ GB+ RAM, ৫০ GB+ ফাঁকা disk।

## কতটা পরীক্ষিত

মূল `virsh`, `qemu-img`, `virt-install`, snapshot, `blockcommit`, `backup-begin`, network, storage pool আর cloud-init command গুলো Ubuntu 24.04-এ (libvirt 10.0) KVM ছাড়া emulation-এ চালিয়ে দেখা হয়েছে। **পরীক্ষা করা হয়নি:** RHEL পরিবার, bridge (netplan/nmcli), live migration, PCI passthrough, nested, performance tuning, Ansible/Terraform, `virt-customize`/`virt-sysprep` চালানো। এগুলো আগে test machine-এ করুন।
