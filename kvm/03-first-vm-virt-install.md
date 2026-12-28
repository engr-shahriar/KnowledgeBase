# Module 03: প্রথম VM: virt-install-এর প্রতিটি অংশ

[⬅ পূর্ববর্তী](02-install-and-host-check.md) | [Course home](README.md) | [পরবর্তী ➡](04-virsh-and-domain-xml.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা

## ১. কী কী লাগে

একটা VM = **নাম + CPU + RAM + disk + network + install-এর উৎস** (ISO বা তৈরি image)।

```bash
# ISO file এখানে রাখুন (libvirt-এর default folder)
sudo ls /var/lib/libvirt/images/
```

Home folder-এর ISO দিলে প্রায়ই `Permission denied` হয়, কারণ QEMU আলাদা user (`libvirt-qemu` / `qemu`) হিসেবে চলে।

## ২. ISO থেকে install

```bash
sudo virt-install \
  --name ubuntu1 \
  --memory 2048 \
  --vcpus 2 \
  --disk size=20,format=qcow2,bus=virtio \
  --cdrom /var/lib/libvirt/images/ubuntu-24.04-live-server-amd64.iso \
  --osinfo ubuntu24.04 \
  --network network=default,model=virtio \
  --graphics vnc \
  --noautoconsole
```

| অংশ | মানে |
|---|---|
| `\` | command পরের লাইনে চলছে |
| `--name` | VM-এর নাম (অনন্য হতে হবে) |
| `--memory 2048` | RAM, MiB-তে |
| `--vcpus 2` | virtual CPU সংখ্যা |
| `--disk size=20` | ২০ GiB নতুন disk |
| `format=qcow2` | যতটুকু ব্যবহার ততটুকু জায়গা নেয় |
| `bus=virtio` | দ্রুত virtual disk driver |
| `--cdrom` | এই ISO থেকে boot |
| `--osinfo` | OS জানালে ভালো default পায় |
| `network=default` | libvirt-এর NAT network |
| `model=virtio` | দ্রুত virtual NIC |
| `--graphics vnc` | পর্দা VNC-তে |
| `--noautoconsole` | terminal আটকে রেখো না |

OS-এর সঠিক নাম খুঁজতে: `osinfo-query os | grep -i ubuntu`

পর্দা দেখতে: `virt-viewer ubuntu1`, অথবা `virsh domdisplay ubuntu1` যে VNC ঠিকানা দেয় সেখানে VNC client। দূর থেকে হলে SSH tunnel:

```bash
ssh -L 5900:127.0.0.1:5900 user@kvm-host
```

`-L local:ঠিকানা:port` = আপনার laptop-এর 5900 port host-এর VNC-তে পৌঁছে দেয়।

## ৩. GUI ছাড়া (শুধু text console)

```bash
sudo virt-install --name alma1 --memory 2048 --vcpus 2 --disk size=20 \
  --location /var/lib/libvirt/images/AlmaLinux-9-latest-x86_64-dvd.iso \
  --osinfo almalinux9 \
  --graphics none \
  --extra-args 'console=ttyS0,115200n8'
```

`--location` = installer-এর kernel সরাসরি চালায় (তাই `--extra-args` দেওয়া যায়); `console=ttyS0` = output serial console-এ। Ubuntu-র live ISO-তে `--location`-এর বদলে cloud image ([Module 08](08-cloud-init-templates.md)) অনেক সহজ।

## ৪. তৈরি disk image import (installer ছাড়া)

```bash
sudo virt-install --name web1 --memory 2048 --vcpus 2 \
  --disk /var/lib/libvirt/images/web1.qcow2,bus=virtio \
  --import --osinfo ubuntu24.04 --network network=default,model=virtio \
  --graphics none --noautoconsole
```

`--import` = install নয়, disk-এ থাকা OS সরাসরি boot।

## ৫. দরকারি বাড়তি option

| Option | কাজ |
|---|---|
| `--cpu host-passthrough` | host CPU-র সব feature guest-এ (দ্রুত; migration সীমিত) |
| `--boot uefi` | BIOS-এর বদলে UEFI |
| `--autostart` | host reboot হলে VM নিজে চালু |
| `--network bridge=br0` | LAN-এ সরাসরি ([Module 07](07-networking.md)) |
| `--initrd-inject ks.cfg` | kickstart দিয়ে স্বয়ংক্রিয় install (RHEL পরিবার) |
| `--print-xml` | তৈরি না করে শুধু XML দেখাও (শেখার জন্য দারুণ) |
| `--virt-type qemu` | KVM না থাকলে emulation (ধীর) |

## ৬. Windows guest

Windows-এ virtio driver থাকে না। [virtio-win ISO](https://fedorapeople.org/groups/virt/virtio-win/direct-downloads/) দ্বিতীয় CD হিসেবে দিন (`--disk /path/virtio-win.iso,device=cdrom`), install-এর সময় *Load driver* থেকে বেছে নিন।

## 🧪 Practice

1. একটা VM ISO থেকে install করুন।
2. একই command-এ `--print-xml` যোগ করে XML পড়ুন।

---

[⬅ পূর্ববর্তী](02-install-and-host-check.md) | [Course home](README.md) | [পরবর্তী ➡](04-virsh-and-domain-xml.md)
