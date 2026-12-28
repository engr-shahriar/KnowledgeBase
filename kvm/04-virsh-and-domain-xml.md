# Module 04: virsh দিয়ে দৈনিক পরিচালনা ও Domain XML

[⬅ পূর্ববর্তী](03-first-vm-virt-install.md) | [Course home](README.md) | [পরবর্তী ➡](05-storage.md)

**Level:** Beginner · **সময়:** ২ ঘণ্টা

`virsh` হলো libvirt-এর command line। গঠন: `virsh <command> <VM> [option]`

## ১. তালিকা ও তথ্য

```bash
virsh list                  # চলমান VM
virsh list --all            # বন্ধগুলোসহ
virsh dominfo web1          # CPU, RAM, state, autostart
virsh domstate web1
virsh domblklist web1       # disk ও তার file
virsh domiflist web1        # NIC, network, MAC
virsh domifaddr web1        # IP address
virsh domstats web1         # CPU, memory, disk, net পরিসংখ্যান
```

`domifaddr` default-এ libvirt-এর DHCP থেকে IP দেখে। Bridge network হলে `--source agent` (guest agent লাগে) বা `--source arp`।

## ২. চালু, বন্ধ, থামানো

```bash
virsh start web1
virsh shutdown web1         # ভদ্রভাবে: guest-কে বন্ধ হতে বলে
virsh reboot web1
virsh destroy web1          # জোর করে power off (plug টানা)
virsh suspend web1          # CPU থামাও, RAM-এ থাকে
virsh resume web1
virsh managedsave web1      # RAM disk-এ রেখে বন্ধ; start করলে ঠিক সেখান থেকে
virsh autostart web1
virsh autostart --disable web1
```

⚠️ `destroy` VM **মোছে না**, শুধু বিদ্যুৎ কাটে। তবে data নষ্ট হতে পারে; আগে `shutdown`।

## ৩. Console

```bash
virsh console web1          # বের হতে: Ctrl + ]
```

কিছু না দেখালে guest-এ `sudo systemctl enable --now serial-getty@ttyS0`।

## ৪. মোছা

```bash
virsh domblklist web1                       # আগে দেখুন কোন file মুছবে!
virsh destroy web1
virsh undefine web1 --remove-all-storage
```

| অংশ | মানে |
|---|---|
| `undefine` | VM-এর সংজ্ঞা মোছে |
| `--remove-all-storage` | তার disk file-ও মোছে (**ফেরত নেই**) |
| `--nvram` | UEFI VM-এর nvram file-ও |
| `--snapshots-metadata` | snapshot-এর তথ্য থাকলে লাগে |

## ৫. Domain XML: VM-এর আসল পরিচয়

```bash
virsh dumpxml web1 > web1.xml
virsh edit web1                 # editor-এ খোলে, save করলে যাচাই হয়
virsh define web1.xml           # XML থেকে VM নিবন্ধন (চালু করে না)
virsh create web1.xml           # অস্থায়ী VM চালু; বন্ধ হলে তালিকা থেকে উধাও
virt-xml-validate web1.xml
```

```xml
<domain type='kvm'>
  <name>web1</name>
  <memory unit='KiB'>2097152</memory>
  <vcpu>2</vcpu>
  <os>
    <type arch='x86_64' machine='q35'>hvm</type>
    <boot dev='hd'/>
  </os>
  <devices>
    <disk type='file' device='disk'>
      <driver name='qemu' type='qcow2'/>
      <source file='/var/lib/libvirt/images/web1.qcow2'/>
      <target dev='vda' bus='virtio'/>
    </disk>
    <interface type='network'>
      <source network='default'/>
      <model type='virtio'/>
    </interface>
  </devices>
</domain>
```

| Tag | মানে |
|---|---|
| `type='kvm'` | KVM দিয়ে (`qemu` = emulation) |
| `memory` | RAM |
| `machine='q35'` | আধুনিক virtual motherboard |
| `<boot dev='hd'>` | disk থেকে boot |
| `target dev='vda'` | guest-এ disk-এর নাম |

⚠️ XML file হাতে `/etc/libvirt/qemu/`-তে বদলাবেন না; `virsh edit` ব্যবহার করুন।

## ৬. চালু VM-এ পরিবর্তন: `--live` বনাম `--config`

| Flag | কখন কার্যকর |
|---|---|
| `--live` | এখন, reboot-এ হারায় |
| `--config` | পরের boot থেকে |
| `--persistent` | disk/NIC attach-এ: দুটোই |

```bash
virsh setmem web1 1G --live               # চলমান RAM কমানো/বাড়ানো (max-এর মধ্যে)
virsh setmaxmem web1 4G --config          # সর্বোচ্চ সীমা (পরের boot)
virsh setvcpus web1 4 --config --maximum  # সর্বোচ্চ vCPU
virsh setvcpus web1 4 --config            # পরের boot-এ চালু vCPU
virt-xml web1 --edit --boot menu=on       # XML না খুলে একটা অংশ বদলানো
virsh domrename web1 web-prod             # বন্ধ অবস্থায় নাম বদল
```

## 🧪 Practice

একটা VM-এর RAM ২ GB থেকে ৪ GB করুন (কোন কোন command লাগল লিখুন)।

---

[⬅ পূর্ববর্তী](03-first-vm-virt-install.md) | [Course home](README.md) | [পরবর্তী ➡](05-storage.md)
