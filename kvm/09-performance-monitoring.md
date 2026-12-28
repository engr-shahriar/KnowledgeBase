# Module 09: Performance tuning ও Monitoring

[⬅ পূর্ববর্তী](08-cloud-init-templates.md) | [Course home](README.md) | [পরবর্তী ➡](10-migration-passthrough-automation.md)

**Level:** Advanced · **সময়:** ২ ঘণ্টা

নিয়ম: **আগে মাপুন, তারপর বদলান**, একবারে একটা জিনিস।

## ১. virtio ব্যবহার করুন

| Device | ধীর (emulated) | দ্রুত (paravirtual) |
|---|---|---|
| Disk | IDE, SATA | `virtio` / `virtio-scsi` |
| NIC | e1000 | `virtio` |

```bash
virsh dumpxml web1 | grep -E "bus=|model type"
```

## ২. CPU

```bash
virt-xml web1 --edit --cpu host-passthrough
virsh vcpuinfo web1                 # কোন vCPU কোন core-এ
virsh vcpupin web1 0 2 --live --config    # vCPU 0 → host CPU 2
virsh emulatorpin web1 0-1 --config       # QEMU-র নিজের কাজ core 0-1-এ
lscpu -e                            # core ও NUMA node-এর বিন্যাস
numactl --hardware
```

- সব VM-এর vCPU যোগফল host core-এর অনেক গুণ হলে (overcommit) অপেক্ষা বাড়ে
- Pinning দরকার শুধু latency-সংবেদনশীল কাজে; CPU ও RAM একই NUMA node-এ রাখুন

## ৩. Memory

- **Balloon:** `virsh setmem` দিয়ে চলমান VM থেকে RAM ফেরত নেওয়া
- **KSM:** একই রকম page ভাগ করা (`cat /sys/kernel/mm/ksm/run`)
- **Hugepages:** বড় database VM-এ লাভ

```bash
echo 2048 | sudo tee /proc/sys/vm/nr_hugepages    # 2048 × 2 MiB = 4 GiB সংরক্ষণ
grep Huge /proc/meminfo
virt-xml web1 --edit --memorybacking hugepages=on
```

সংরক্ষিত hugepage host-এর অন্য কেউ ব্যবহার করতে পারে না। স্থায়ী করতে `/etc/sysctl.d/`-এ `vm.nr_hugepages=2048`।

## ৪. Disk ও network

```bash
virt-xml web1 --edit target=vda --disk cache=none,io=native,discard=unmap
```

| অংশ | মানে |
|---|---|
| `cache=none` | host-এর page cache এড়াও (migration-বান্ধব) |
| `io=native` | Linux native async I/O |
| `discard=unmap` | guest-এ মুছলে host-এ জায়গা ফেরত (`fstrim` সহ) |

Network-এ অনেক vCPU থাকলে multiqueue: `<driver name='vhost' queues='4'/>`।

## ৫. Monitoring

```bash
virsh domstats web1 --cpu-total --balloon --block --interface
virsh domblkstat web1 vda
virsh domifstat web1 vnet0
virsh dommemstat web1
sudo apt install virt-top && sudo virt-top      # VM-দের top
ps aux | grep -c '[q]emu-system'                # কয়টা VM process
iostat -xz 2                                    # host disk ব্যস্ততা (sysstat)
vmstat 2                                        # si/so (swap), st
```

Guest-এ `top`-এর `st` (steal) বেশি মানে host CPU ভিড়ে আছে। Grafana-র জন্য `libvirt_exporter` ধরনের Prometheus exporter ব্যবহার করা যায়।

## 🧪 Practice

`e1000` বনাম `virtio` NIC দিয়ে দুই VM-এর মধ্যে `iperf3` চালিয়ে তুলনা করুন।

---

[⬅ পূর্ববর্তী](08-cloud-init-templates.md) | [Course home](README.md) | [পরবর্তী ➡](10-migration-passthrough-automation.md)
