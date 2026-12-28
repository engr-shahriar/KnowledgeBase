# Module 10: Live migration, PCI passthrough ও Automation

[⬅ পূর্ববর্তী](09-performance-monitoring.md) | [Course home](README.md) | [পরবর্তী ➡](11-security-troubleshooting.md)

**Level:** Expert · **সময়:** ২.৫ ঘণ্টা

## ১. Live migration

চলমান VM-কে এক host থেকে অন্য host-এ সরানো, প্রায় downtime ছাড়া। কাজে লাগে host maintenance-এ।

**শর্ত:** দুই host-এ মিলিয়ে নেওয়া CPU model ও QEMU version, একই নামের network/bridge, SSH যোগাযোগ, এবং shared storage (NFS/Ceph) **অথবা** `--copy-storage-all`।

```bash
# shared storage থাকলে
virsh migrate --live --persistent --undefinesource --verbose \
  web1 qemu+ssh://root@host2/system

# shared storage না থাকলে (disk-ও কপি হবে)
virsh migrate --live --persistent --undefinesource --copy-storage-all --verbose \
  web1 qemu+ssh://root@host2/system
```

| অংশ | মানে |
|---|---|
| `--live` | VM চালু রেখে |
| `--persistent` | গন্তব্যে স্থায়ীভাবে define |
| `--undefinesource` | উৎস থেকে সংজ্ঞা সরাও |
| `--copy-storage-all` | disk-ও পাঠাও (গন্তব্যে একই path ও আকারের disk লাগতে পারে) |
| `qemu+ssh://user@host/system` | SSH দিয়ে অন্য host-এর libvirt |

খুব ব্যস্ত VM শেষ না হলে `--auto-converge` (CPU ধীর করে) বা `--postcopy`। অগ্রগতি `virsh domjobinfo web1`, বাতিল `virsh domjobabort web1`।

`host-passthrough` CPU থাকলে দুই host-এর CPU হুবহু না হলে migration ঝুঁকিপূর্ণ; cluster-এ `host-model` বা নির্দিষ্ট model ব্যবহার করুন।

## ২. PCI passthrough (GPU/NIC সরাসরি VM-এ)

1. BIOS-এ **VT-d / AMD-Vi (IOMMU)** চালু
2. Intel হলে kernel parameter `intel_iommu=on iommu=pt` (GRUB), তারপর reboot
3. যাচাই ও device খোঁজা:

```bash
sudo dmesg | grep -i -e DMAR -e IOMMU
lspci -nn | grep -i -e vga -e ethernet
virsh nodedev-list --cap pci
virsh nodedev-dumpxml pci_0000_01_00_0 | grep -i iommuGroup -A5
```

```bash
virt-xml web1 --add-device --hostdev 01:00.0
```

`01:00.0` = `lspci`-র bus:slot.function। একই IOMMU group-এর সব device একসাথে দিতে হয়। Device host থেকে কেড়ে নেওয়া হয়, তাই host-এর একমাত্র NIC বা disk controller দেবেন না। Passthrough থাকা VM সাধারণত live migrate হয় না।

**SR-IOV:** একটা NIC অনেক virtual function-এ ভাগ হয়ে অনেক VM পায়।

## ৩. Nested virtualization

```bash
cat /sys/module/kvm_intel/parameters/nested      # AMD: kvm_amd
echo 'options kvm_intel nested=1' | sudo tee /etc/modprobe.d/kvm-nested.conf
```

Module আবার load (সব VM বন্ধ করে) বা reboot, আর guest-এ `--cpu host-passthrough`।

## ৪. Ansible দিয়ে

```yaml
- hosts: kvm_hosts
  become: true
  tasks:
    - name: package
      ansible.builtin.apt:
        name: [qemu-kvm, libvirt-daemon-system, virtinst, python3-libvirt, python3-lxml]

    - name: VM চালু আছে নিশ্চিত করা
      community.libvirt.virt:
        name: web1
        state: running

    - name: autostart
      community.libvirt.virt:
        name: web1
        autostart: true
```

`ansible-galaxy collection install community.libvirt` লাগে; `virt_net`, `virt_pool` module-ও আছে।

## ৫. Terraform দিয়ে

`dmacvicar/libvirt` provider দিয়ে VM-কে code হিসেবে লেখা যায়। Provider-এর বড় version বদলে syntax বদলেছে, তাই version pin করুন আর সেই version-এর documentation দেখুন।

## ৬. বড় পরিসর

| দরকার | Tool |
|---|---|
| কয়েকটা host, web UI, cluster, backup | **Proxmox VE** |
| নিজের private cloud | **OpenStack** |
| Kubernetes-এ VM | **KubeVirt** |
| RHEL পরিবেশ | OpenShift Virtualization |

সবগুলোর নিচে KVM/QEMU, তাই এই course-এর ধারণা কাজে লাগবে।

## 🧪 Practice

দুটো host (nested VM হলেও চলবে) বানিয়ে `--copy-storage-all` দিয়ে একটা VM সরান।

---

[⬅ পূর্ববর্তী](09-performance-monitoring.md) | [Course home](README.md) | [পরবর্তী ➡](11-security-troubleshooting.md)
