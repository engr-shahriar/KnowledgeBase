# Module 12: Capstone project, Cheat sheet ও Interview

[⬅ পূর্ববর্তী](11-security-troubleshooting.md) | [Course home](README.md)

**Level:** সব স্তর · **সময়:** ৪+ ঘণ্টা

## ১. Project: ছোট private cloud

```
KVM host
 ├─ network: default (NAT) + backend (isolated)
 ├─ lb1   : default + backend  (Nginx load balancer)
 ├─ web1, web2 : backend + default
 └─ db1   : backend
```

- [ ] `backend` isolated network বানান
- [ ] Cloud image + cloud-init script দিয়ে ৪টা VM
- [ ] Ansible দিয়ে Nginx ও PostgreSQL configure
- [ ] db1-এ আলাদা data disk
- [ ] Update-এর আগে snapshot নেওয়ার script
- [ ] `backup-begin` দিয়ে রাতের backup (systemd timer বা cron), restore পরীক্ষা
- [ ] autostart চালু করে host reboot পরীক্ষা
- [ ] README-তে diagram ও runbook

## ২. Cheat sheet

```bash
# VM
virsh list --all; virsh dominfo VM; virsh start|shutdown|reboot|destroy VM
virsh console VM; virsh autostart VM; virsh edit VM; virsh dumpxml VM
virsh undefine VM --remove-all-storage        # আগে domblklist!
# তৈরি
virt-install --name VM --memory 2048 --vcpus 2 --disk size=20 --cdrom X.iso --osinfo ubuntu24.04
virt-clone --original A --name B --auto-clone; virt-sysprep -d B
# Disk
qemu-img create|info|resize|convert|check
virsh domblklist VM; virsh attach-disk VM file vdb --subdriver qcow2 --persistent
virsh blockresize VM vda 30G
virsh pool-list --all; virsh vol-list POOL
# Network
virsh net-list --all; virsh net-start NET; virsh net-dhcp-leases default
virsh domiflist VM; virsh domifaddr VM
# Snapshot/Backup
virsh snapshot-create-as VM NAME; virsh snapshot-list VM; virsh snapshot-revert VM NAME
virsh backup-begin VM backup.xml; virsh domjobinfo VM
# Migration
virsh migrate --live --persistent --undefinesource VM qemu+ssh://root@HOST/system
# Host
virt-host-validate qemu; virsh nodeinfo; virsh uri
```

## ৩. Interview প্রশ্ন

| প্রশ্ন | সংক্ষিপ্ত উত্তর |
|---|---|
| KVM, QEMU, libvirt-এর পার্থক্য? | kernel module / virtual hardware / management API |
| qcow2 বনাম raw? | সুবিধা বনাম সরলতা ও গতি |
| NAT বনাম bridge? | host-এর আড়ালে বনাম LAN-এর সদস্য |
| Snapshot কেন backup নয়? | একই storage, chain-এর উপর নির্ভরশীল |
| `destroy` বনাম `undefine`? | power off বনাম সংজ্ঞা মোছা |
| Live migration-এর শর্ত? | CPU, network, storage, সংযোগ |
| virtio কী? | paravirtual driver, emulation-এর overhead কম |
| KVM Type 1 না 2? | kernel-ই hypervisor হয়, তাই সাধারণত Type 1 ধরা হয় |

## ৪. এরপর

Proxmox VE, OpenStack, Ceph storage, Linux networking (Open vSwitch)। ভিত্তি মজবুত করতে [Linux Administrator course](../linux/README.md)।

---

[⬅ পূর্ববর্তী](11-security-troubleshooting.md) | [Course home](README.md)
