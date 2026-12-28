# Module 01: Virtualization, KVM, QEMU ও libvirt: আগে ধারণা

[Course home](README.md) | [পরবর্তী ➡](02-install-and-host-check.md)

**Level:** Beginner · **সময়:** ১ ঘণ্টা

## ১. Virtualization কী, কেন?

একটা বড় server-এ একটাই OS চালালে বেশিরভাগ সময় CPU/RAM অলস থাকে। **Virtualization** দিয়ে একটা physical machine-কে অনেকগুলো **virtual machine (VM)**-এ ভাগ করা যায়, প্রতিটির নিজস্ব OS।

**উপমা:** একটা বড় বাড়ি (host) ভাগ করে অনেকগুলো flat (VM)। প্রতিটি flat-এর নিজের দরজা ও রান্নাঘর, কিন্তু জমি ও ভিত একটাই।

| লাভ | উদাহরণ |
|---|---|
| Hardware-এর পূর্ণ ব্যবহার | ১টা server-এ ২০টা VM |
| Isolation | web VM hack হলেও database VM আলাদা |
| দ্রুত তৈরি ও মোছা | test server ১ মিনিটে |
| Snapshot ও backup | update-এর আগে ছবি তুলে রাখা |
| অন্য OS | Linux host-এ Windows VM |

| শব্দ | মানে |
|---|---|
| **Host** | আসল machine |
| **Guest / VM / Domain** | ভেতরের virtual machine (libvirt বলে *domain*) |
| **Hypervisor** | যে software VM চালায় |

## ২. Hypervisor-এর ধরন

| ধরন | বসে কোথায় | উদাহরণ |
|---|---|---|
| Type 1 (bare-metal) | সরাসরি hardware-এ | VMware ESXi, Hyper-V, Xen |
| Type 2 (hosted) | OS-এর উপর app হিসেবে | VirtualBox, VMware Workstation |

**KVM** Linux kernel-এর একটা module। এটা load হলে Linux নিজেই hypervisor হয়ে যায়, তাই production-এ একে Type 1 গোত্রের ধরা হয়। OpenStack, Proxmox VE এবং অনেক public cloud KVM ব্যবহার করে।

## ৩. চারটি অংশ: কে কী করে (সবচেয়ে জরুরি)

```
 virsh / virt-manager / virt-install / Cockpit / Ansible     ← আপনি যা চালান
                     │ libvirt API
                 libvirt (daemon)                            ← ম্যানেজার
                     │
                   QEMU                                      ← VM-এর virtual hardware
                     │ /dev/kvm
             KVM (kernel module)                             ← CPU দিয়ে দ্রুত চালানো
                     │
        CPU (Intel VT-x / AMD-V) ও hardware
```

| অংশ | কাজ | উপমা |
|---|---|---|
| **KVM** | CPU-র virtualization feature ব্যবহার করতে দেয় | ইঞ্জিন |
| **QEMU** | virtual disk, NIC, screen, BIOS বানায়; প্রতিটি VM একটা `qemu` process | গাড়ির বডি |
| **libvirt** | VM, network, storage পরিচালনার এক রকম API | driver/ম্যানেজার |
| **virsh** ইত্যাদি | আপনার হাতের remote | steering |

KVM ছাড়াও QEMU চলে (পুরো software emulation, `type='qemu'`), কিন্তু অনেক গুণ ধীর।

## ৪. VM বনাম Container

| | VM | Container |
|---|---|---|
| নিজস্ব kernel | আছে | নেই, host-এর kernel |
| আকার / চালু হতে | GB / দশ সেকেন্ড বা বেশি | MB / সেকেন্ডের কম |
| Isolation | শক্ত | তুলনায় হালকা |
| অন্য OS (Windows) | পারে | পারে না |

বাস্তবে দুটোই একসাথে: VM-এর ভেতরে Kubernetes node।

## 🧪 Practice

1. নিজের ভাষায় KVM, QEMU, libvirt-এর পার্থক্য লিখুন।
2. `uname -r` (kernel version) আর `lsmod | grep kvm` চালিয়ে দেখুন KVM module আছে কিনা।

---

[Course home](README.md) | [পরবর্তী ➡](02-install-and-host-check.md)
