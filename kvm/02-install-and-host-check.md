# Module 02: Host যাচাই ও Install (Ubuntu/Debian ও RHEL)

[⬅ পূর্ববর্তী](01-virtualization-and-kvm-concepts.md) | [Course home](README.md) | [পরবর্তী ➡](03-first-vm-virt-install.md)

**Level:** Beginner · **সময়:** ১ ঘণ্টা

## ১. CPU virtualization পারে কিনা

```bash
egrep -c '(vmx|svm)' /proc/cpuinfo
lscpu | grep -i virtualization
```

| অংশ | মানে |
|---|---|
| `egrep -c` | মিল থাকা লাইন **গোনো** |
| `vmx` / `svm` | Intel VT-x / AMD-V-র চিহ্ন |
| `/proc/cpuinfo` | kernel-এর দেওয়া CPU তথ্য |
| `lscpu` | CPU-র সারাংশ |
| `grep -i` | ছোট-বড় হাতের পার্থক্য ছাড়া খোঁজো |

ফল `0` হলে BIOS/UEFI-তে *Intel VT-x* বা *SVM* চালু করুন। **VM-এর ভেতরে** KVM শিখতে চাইলে বাইরের hypervisor-এ **nested virtualization** চালু থাকতে হবে।

## ২. Install

🟠 **Ubuntu/Debian**

```bash
sudo apt update
sudo apt install -y qemu-kvm libvirt-daemon-system libvirt-clients virtinst \
  libosinfo-bin cpu-checker cloud-image-utils libguestfs-tools
sudo kvm-ok
```

🔴 **RHEL/Rocky/Alma**

```bash
sudo dnf install -y qemu-kvm libvirt virt-install virt-viewer libosinfo \
  guestfs-tools cloud-utils
```

| Package | কী দেয় |
|---|---|
| `qemu-kvm` | QEMU |
| `libvirt-daemon-system` / `libvirt` | libvirt service ও default config |
| `libvirt-clients` | `virsh` |
| `virtinst` / `virt-install` | `virt-install`, `virt-clone`, `virt-xml` |
| `libosinfo*` | OS-এর তালিকা ও ভালো default |
| `cpu-checker` | `kvm-ok` |
| `cloud-image-utils` / `cloud-utils` | `cloud-localds` |
| `libguestfs-tools` / `guestfs-tools` | বন্ধ VM-এর disk-এর ভেতরে কাজ |

GUI চাইলে: `virt-manager` (desktop), অথবা server-এ web UI `cockpit cockpit-machines` (`https://server:9090`)। RHEL-এ Cockpit-ই সুপারিশকৃত।

## ৩. Service চালু

🟠 Ubuntu/Debian:

```bash
sudo systemctl enable --now libvirtd
systemctl status libvirtd
```

🔴 RHEL 9+ এ একটা বড় daemon-এর বদলে কাজভেদে ছোট daemon (**modular daemons**): `virtqemud`, `virtnetworkd`, `virtstoraged` ইত্যাদি:

```bash
for d in qemu network nodedev nwfilter secret storage interface; do
  sudo systemctl enable --now virt${d}d{,-ro,-admin}.socket
done
```

| অংশ | মানে |
|---|---|
| `for d in ...; do ... done` | তালিকার প্রতিটির জন্য একবার করে |
| `virt${d}d` | যেমন `virtqemud` |
| `{,-ro,-admin}` | তিনটি নাম তৈরি: সাধারণ, read-only, admin |
| `.socket` | কেউ যুক্ত হলে তবেই daemon জাগবে |

## ৪. sudo ছাড়া চালানো

```bash
sudo usermod -aG libvirt,kvm $USER
newgrp libvirt
echo 'export LIBVIRT_DEFAULT_URI=qemu:///system' >> ~/.bashrc
source ~/.bashrc
```

| অংশ | মানে |
|---|---|
| `usermod -aG` | user-কে আগের group রেখে (`-a`) নতুন group (`-G`)-এ যোগ |
| `newgrp` | logout ছাড়াই group কার্যকর |
| `LIBVIRT_DEFAULT_URI` | `virsh` কোন libvirt-এ যুক্ত হবে |

⚠️ **সবচেয়ে সাধারণ বিভ্রান্তি:**

| URI | কী |
|---|---|
| `qemu:///system` | পুরো system-এর VM, পূর্ণ network সুবিধা (server-এ এটাই) |
| `qemu:///session` | শুধু আপনার user-এর আলাদা VM তালিকা, সীমিত network |

`virsh list` খালি দেখালে আগে `virsh uri` দেখুন।

`libvirt` group-এর সদস্য কার্যত root-সমান ক্ষমতা পায়; বিশ্বস্ত user-দেরই দিন।

## ৫. যাচাই

```bash
virsh uri                      # কোথায় যুক্ত
virsh version                  # libvirt ও QEMU version
virt-host-validate qemu        # host প্রস্তুত কিনা, PASS/FAIL তালিকা
virsh nodeinfo                 # CPU, core, memory
ls -l /dev/kvm                 # KVM device আছে কিনা
```

`/dev/kvm` না থাকলে: BIOS-এ virtualization, তারপর `sudo modprobe kvm_intel` (AMD হলে `kvm_amd`)। `modprobe` = kernel module load।

## 🧪 Practice

Install করে `virt-host-validate qemu` চালান; প্রতিটি WARN/FAIL-এর কারণ খুঁজে লিখুন।

---

[⬅ পূর্ববর্তী](01-virtualization-and-kvm-concepts.md) | [Course home](README.md) | [পরবর্তী ➡](03-first-vm-virt-install.md)
