# Module 07: Networking: NAT, Bridge, Isolated

[⬅ পূর্ববর্তী](06-snapshots-clone-backup.md) | [Course home](README.md) | [পরবর্তী ➡](08-cloud-init-templates.md)

**Level:** Intermediate · **সময়:** ২.৫ ঘণ্টা

## ১. কোনটা কখন

| Mode | VM ↔ internet | LAN থেকে VM-এ | কখন |
|---|---|---|---|
| **NAT** (default) | যায় | সরাসরি না | laptop, test |
| **Bridge** | যায় | সরাসরি যায় | server |
| **Isolated** | না | না | VM-দের গোপন network |
| **Routed** | route থাকলে | route থাকলে | data center |
| **macvtap** | যায় | যায়, কিন্তু host ↔ VM সাধারণত না | দ্রুত সমাধান |

```
NAT:     VM ─ virbr0 ─(NAT)─ host NIC ─ LAN
Bridge:  VM ─ br0 ─ host NIC ─ LAN        (VM নিজেই LAN-এর সদস্য)
```

## ২. Default NAT network

```bash
virsh net-list --all
virsh net-start default
virsh net-autostart default
virsh net-dumpxml default
virsh net-dhcp-leases default      # কোন VM কোন IP পেল
ip addr show virbr0                # host-এ 192.168.122.1
```

`net-start` = এখন চালু; `net-autostart` = boot-এ নিজে চালু।

### VM-কে স্থির IP

```bash
virsh domiflist web1        # MAC দেখুন
virsh net-update default add ip-dhcp-host \
  "<host mac='52:54:00:12:34:56' name='web1' ip='192.168.122.50'/>" \
  --live --config
```

`add ip-dhcp-host` = DHCP-তে সংরক্ষণ যোগ; `--live --config` = এখনই ও স্থায়ীভাবে। VM-এর lease নবায়ন বা reboot লাগবে।

## ৩. Isolated network

```xml
<!-- isolated.xml : <forward> নেই, তাই বাইরে যাওয়া যায় না -->
<network>
  <name>isolated</name>
  <bridge name='virbr10'/>
  <ip address='10.10.10.1' netmask='255.255.255.0'>
    <dhcp><range start='10.10.10.100' end='10.10.10.200'/></dhcp>
  </ip>
</network>
```

```bash
virsh net-define isolated.xml
virsh net-start isolated
virsh net-autostart isolated
virsh attach-interface web1 network isolated --model virtio --persistent
```

`attach-interface <VM> <ধরন> <উৎস>` = চালু VM-এ নতুন NIC।

## ৪. Bridge (server-এর আসল উপায়)

🟠 Ubuntu (netplan), `/etc/netplan/60-br0.yaml`:

```yaml
network:
  version: 2
  ethernets:
    eno1:
      dhcp4: false
  bridges:
    br0:
      interfaces: [eno1]
      dhcp4: true
```

```bash
sudo chmod 600 /etc/netplan/60-br0.yaml
sudo netplan try          # ১২০ সেকেন্ডে Enter না দিলে আগের অবস্থায় ফেরে
```

একই NIC-এর পুরনো config অন্য netplan file-এ থাকলে সেটা সরাতে হবে। নিজের NIC-এর নাম `ip link`-এ দেখুন।

🔴 RHEL (nmcli):

```bash
sudo nmcli con add type bridge ifname br0 con-name br0
sudo nmcli con add type ethernet ifname eno1 master br0 con-name br0-port
sudo nmcli con up br0
```

`con add type bridge` = নতুন bridge; `master br0` = `eno1`-কে br0-র port বানাও।

⚠️ SSH-এ বসে physical NIC bridge-এ দিলে সংযোগ কাটতে পারে। Console access রাখুন। Wi-Fi NIC সাধারণত bridge হয় না।

VM-এ ব্যবহার:

```bash
sudo virt-install ... --network bridge=br0,model=virtio
```

## ৫. NAT VM-এ বাইরে থেকে ঢোকা

সহজ ও নিরাপদ: host হয়ে SSH jump:

```bash
ssh -J user@kvm-host devops@192.168.122.50
```

`-J` = আগে ঐ host-এ ঢুকে সেখান থেকে পরের host-এ যাও। Service প্রকাশ করতে হলে bridge ব্যবহার করুন; NAT-এ port forward করতে libvirt hook script ও firewall rule লাগে, যা সহজেই ভাঙে।

## ৬. nwfilter: VM-এর traffic ছাঁকা

```bash
virsh nwfilter-list
virsh nwfilter-dumpxml clean-traffic
virt-xml web1 --edit --network filterref.filter=clean-traffic
```

`clean-traffic` = VM যেন অন্যের MAC/IP নকল করতে না পারে। বদলটি পরের boot থেকে।

## ৭. Troubleshoot

```bash
ip link show master virbr0         # bridge-এ কোন interface যুক্ত (vnetX)
sudo tcpdump -ni virbr0 port 67    # DHCP request আসছে কিনা
sudo nft list ruleset | grep -i libvirt
sudo systemctl restart libvirtd    # RHEL: virtnetworkd
```

`tcpdump -n` = নাম resolve করো না, `-i` = কোন interface। Host-এ firewall reload-এর পর NAT বন্ধ হলে `virsh net-destroy default && virsh net-start default` (`net-destroy` = network থামানো, মোছা নয়)।

## 🧪 Practice

দুটো VM-কে isolated network-এ যোগ করে একে অপরকে ping করুন, বাইরে যায় না তা যাচাই করুন।

---

[⬅ পূর্ববর্তী](06-snapshots-clone-backup.md) | [Course home](README.md) | [পরবর্তী ➡](08-cloud-init-templates.md)
