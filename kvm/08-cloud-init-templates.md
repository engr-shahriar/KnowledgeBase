# Module 08: Cloud image, cloud-init ও Template

[⬅ পূর্ববর্তী](07-networking.md) | [Course home](README.md) | [পরবর্তী ➡](09-performance-monitoring.md)

**Level:** Intermediate · **সময়:** ২ ঘণ্টা

## ১. কেন?

ISO থেকে install-এ ১৫ মিনিট আর অনেক প্রশ্ন। **Cloud image** হলো আগে থেকে install করা ছোট disk; **cloud-init** প্রথম boot-এ user, SSH key, package বসায়। ফল: কয়েক মুহূর্তে তৈরি server।

## ২. ধাপে ধাপে

```bash
cd /var/lib/libvirt/images
sudo wget https://cloud-images.ubuntu.com/noble/current/noble-server-cloudimg-amd64.img \
  -O noble-base.img
qemu-img info noble-base.img
sudo qemu-img create -f qcow2 -b $PWD/noble-base.img -F qcow2 web1.qcow2 10G
ssh-keygen -t ed25519 -f ~/.ssh/vmkey        # key না থাকলে
```

`user-data` (নিজের folder-এ; প্রথম লাইন `#cloud-config` বাধ্যতামূলক):

```yaml
#cloud-config
hostname: web1
users:
  - name: devops
    groups: [sudo]
    shell: /bin/bash
    sudo: ALL=(ALL) NOPASSWD:ALL
    ssh_authorized_keys:
      - ssh-ed25519 AAAA...আপনার public key... me@laptop
package_update: true
packages:
  - qemu-guest-agent
  - nginx
runcmd:
  - systemctl enable --now qemu-guest-agent
```

`meta-data`:

```yaml
instance-id: web1
local-hostname: web1
```

```bash
cloud-localds web1-seed.iso user-data meta-data
sudo mv web1-seed.iso /var/lib/libvirt/images/

sudo virt-install --name web1 --memory 2048 --vcpus 2 \
  --disk path=/var/lib/libvirt/images/web1.qcow2,bus=virtio \
  --disk path=/var/lib/libvirt/images/web1-seed.iso,device=cdrom \
  --import --osinfo ubuntu24.04 \
  --network network=default,model=virtio \
  --graphics none --noautoconsole

virsh domifaddr web1
ssh -i ~/.ssh/vmkey devops@<IP>
cloud-init status --wait          # guest-এর ভেতরে: শেষ হওয়া পর্যন্ত অপেক্ষা
```

| অংশ | মানে |
|---|---|
| `cloud-localds` | user-data ও meta-data দিয়ে ছোট "seed" ISO বানায় |
| `device=cdrom` | CD হিসেবে যোগ |
| `instance-id` | বদলালে cloud-init আবার "প্রথম boot" ধরে |

সমস্যা হলে guest-এ: `/var/log/cloud-init-output.log`।

## ৩. অনেক VM এক script-এ

```bash
#!/usr/bin/env bash
set -euo pipefail
IMG=/var/lib/libvirt/images
for NAME in web1 web2 db1; do
  sudo qemu-img create -f qcow2 -b $IMG/noble-base.img -F qcow2 $IMG/$NAME.qcow2 10G
  sed "s/web1/$NAME/g" user-data > ud-$NAME
  printf 'instance-id: %s\nlocal-hostname: %s\n' "$NAME" "$NAME" > md-$NAME
  cloud-localds seed-$NAME.iso ud-$NAME md-$NAME
  sudo mv seed-$NAME.iso $IMG/
  sudo virt-install --name $NAME --memory 1024 --vcpus 1 \
    --disk path=$IMG/$NAME.qcow2,bus=virtio \
    --disk path=$IMG/seed-$NAME.iso,device=cdrom \
    --import --osinfo ubuntu24.04 --network network=default,model=virtio \
    --graphics none --noautoconsole
done
```

`set -euo pipefail` = ভুল হলে থামো; `sed "s/web1/$NAME/g"` = সব `web1` বদলে নতুন নাম; `printf` = দুই লাইনের file।

## ৪. নিজের Template (golden image)

1. একটা VM install করে দরকারি জিনিস বসান, বন্ধ করুন
2. `sudo virt-sysprep -d template1` দিয়ে পরিচয় মুছুন
3. আর চালাবেন না; তার disk-কে base ধরে thin clone বানান, বা `virt-clone` করুন

`virt-customize` দিয়ে boot ছাড়াই image-এ কাজ:

```bash
sudo virt-customize -a template.qcow2 \
  --install nginx --hostname web --root-password password:ChangeMe \
  --ssh-inject root:file:/home/me/.ssh/vmkey.pub --selinux-relabel
```

`-a` = কোন disk image; `--selinux-relabel` RHEL পরিবারে দরকার। শুধু বন্ধ disk-এ চালান।

## 🧪 Practice

Script দিয়ে ৩টা VM বানিয়ে সবগুলোতে SSH করুন, তারপর [Ansible guide](../devops/ansible/README.md) দিয়ে Nginx বসান।

---

[⬅ পূর্ববর্তী](07-networking.md) | [Course home](README.md) | [পরবর্তী ➡](09-performance-monitoring.md)
