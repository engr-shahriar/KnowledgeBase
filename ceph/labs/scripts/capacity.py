#!/usr/bin/env python3
"""Ceph-এর নিরাপদ ব্যবহারযোগ্য জায়গার হিসাব (একই মাপের host ধরে)।"""
import argparse

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--hosts", type=int, required=True)
p.add_argument("--disks", type=int, required=True, help="প্রতি host-এ OSD")
p.add_argument("--size-tb", type=float, required=True, help="প্রতি disk TB")
p.add_argument("--replica", type=int, default=3)
p.add_argument("--ec", help="যেমন 4+2; দিলে replica বাদ")
p.add_argument("--full", type=float, default=0.85, help="কত পর্যন্ত ভরবেন")
p.add_argument("--spare-hosts", type=int, default=1, help="কয়টা host হারালেও সেরে উঠবে")
a = p.parse_args()

if a.ec:
    k, m = map(int, a.ec.split("+"))
    need, factor = k + m, (k + m) / k
else:
    need = factor = a.replica

raw = a.hosts * a.disks * a.size_tb
left = (a.hosts - a.spare_hosts) * a.disks * a.size_tb
if a.hosts < need:
    raise SystemExit(f"❌ {need}টা host লাগবে (failure domain = host), আছে {a.hosts}টা")
usable = left * a.full / factor
print(f"Raw                      : {raw:.1f} TB")
print(f"{a.spare_hosts} host হারানোর জায়গা রেখে : {left:.1f} TB")
print(f"{a.full:.0%} সীমা                 : {left * a.full:.1f} TB")
print(f"নিরাপদ ব্যবহারযোগ্য       : {usable:.1f} TB  (raw-এর {usable / raw:.0%})")
if a.hosts - a.spare_hosts < need:
    print(f"⚠️ {a.spare_hosts} host মরলে {need}টা আলাদা host থাকবে না: cluster চলতে পারে, কিন্তু সেরে উঠবে না")
