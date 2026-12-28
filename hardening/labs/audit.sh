#!/usr/bin/env bash
# audit.sh: server-এর নিরাপত্তার স্বাস্থ্য পরীক্ষা। শুধু পড়ে, কিছুই বদলায় না।
# ব্যবহার: sudo bash audit.sh            সব পরীক্ষা
#          sudo bash audit.sh | tee before.txt    পরে তুলনার জন্য রাখুন
# Debian/Ubuntu ও RHEL পরিবার, দুটোতেই চলে।
set -uo pipefail
export LC_ALL=C.UTF-8
[ "$(id -u)" -eq 0 ] || { echo "sudo দিয়ে চালান, নইলে অর্ধেক জিনিস দেখা যাবে না"; exit 2; }

P=0; W=0; F=0
pass() { P=$((P + 1)); printf '  [PASS] %s\n' "$1"; }
warn() { W=$((W + 1)); printf '  [WARN] %s\n         -> %s\n' "$1" "$2"; }
fail() { F=$((F + 1)); printf '  [FAIL] %s\n         -> %s\n' "$1" "$2"; }
info() { printf '  [INFO] %s\n' "$1"; }
have() { command -v "$1" >/dev/null 2>&1; }
active() { have systemctl && systemctl is-active --quiet "$1" 2>/dev/null; }
head_() { printf '\n== %s ==\n' "$1"; }

echo "Host: $(hostname)   Time: $(date '+%F %T %Z')   Kernel: $(uname -r)"

head_ "1. Update (Module 04)"
if have apt-get; then
  n=$(apt-get -s -o Debug::NoLocking=true upgrade 2>/dev/null | grep -c '^Inst.*[Ss]ecurity')
  [ "$n" -eq 0 ] && pass "বাকি থাকা security update নেই (শেষ apt update অনুযায়ী)" || fail "$n টা security update বাকি" "sudo apt update && sudo apt upgrade"
  if apt-config dump 2>/dev/null | grep -q 'APT::Periodic::Unattended-Upgrade "1"'; then pass "স্বয়ংক্রিয় security update চালু"
  else fail "স্বয়ংক্রিয় security update বন্ধ" "sudo dpkg-reconfigure -plow unattended-upgrades"; fi
elif have dnf; then
  n=$(dnf -q --cacheonly updateinfo list --security 2>/dev/null | grep -c .)
  [ "$n" -eq 0 ] && pass "বাকি থাকা security update দেখা যাচ্ছে না (cache অনুযায়ী)" || fail "$n টা security update বাকি" "sudo dnf upgrade --security"
  if active dnf-automatic.timer || active dnf-automatic-install.timer || active dnf5-automatic.timer; then pass "স্বয়ংক্রিয় update চালু"; else fail "স্বয়ংক্রিয় update বন্ধ" "dnf-automatic চালু করুন"; fi
fi
[ -e /var/run/reboot-required ] && warn "Reboot বাকি (নতুন kernel/library এখনও চালু হয়নি)" "সুবিধামতো সময়ে sudo reboot"

head_ "2. User ও password (Module 05)"
x=$(awk -F: '$3==0 && $1!="root"{print $1}' /etc/passwd | xargs)
[ -z "$x" ] && pass "root ছাড়া কারও UID 0 নেই" || fail "UID 0 আছে: $x" "এটা backdoor হতে পারে। এখনই তদন্ত করুন"
x=$(awk -F: '$2==""{print $1}' /etc/shadow | xargs)
[ -z "$x" ] && pass "খালি password-এর account নেই" || fail "Password খালি: $x" "sudo passwd -l <user>"
x=$(grep -rhsE '^[^#]*NOPASSWD' /etc/sudoers /etc/sudoers.d | xargs)
[ -z "$x" ] && pass "sudo-তে NOPASSWD নেই" || warn "NOPASSWD নিয়ম: $x" "সত্যিই দরকার কি না দেখুন"
info "Login shell আছে: $(awk -F: '$7 !~ /(nologin|false|sync|halt|shutdown)$/{print $1}' /etc/passwd | xargs)"

head_ "3. SSH (Module 06)"
if have sshd && conf=$(sshd -T 2>/dev/null) && [ -n "$conf" ]; then
  want() {  # want <option> <regex> <উপদেশ>
    local v; v=$(awk -v k="$1" '$1==k{print $2; exit}' <<<"$conf")
    [[ $v =~ ^($2)$ ]] && pass "$1 = $v" || fail "$1 = ${v:-?}" "$3"
  }
  want permitrootlogin 'no' "PermitRootLogin no"
  want passwordauthentication 'no' "আগে key কাজ করছে নিশ্চিত হয়ে PasswordAuthentication no"
  want kbdinteractiveauthentication 'no' "KbdInteractiveAuthentication no (OTP ব্যবহার করলে ব্যতিক্রম)"
  want permitemptypasswords 'no' "PermitEmptyPasswords no"
  want x11forwarding 'no' "X11Forwarding no"
  want maxauthtries '[1-4]' "MaxAuthTries 3"
else info "sshd পাওয়া যায়নি বা config পড়া গেল না (sudo sshd -t দেখুন)"; fi

head_ "4. Firewall (Module 07-16)"
rules=$(have nft && nft list ruleset 2>/dev/null)
if grep -q 'hook input.*policy drop' <<<"$rules"; then pass "INPUT-এর default: drop"
elif active firewalld; then pass "firewalld চালু (zone দেখুন: firewall-cmd --list-all)"
elif have iptables && iptables -S INPUT 2>/dev/null | grep -Eq '^-P INPUT DROP|^-A INPUT -j (DROP|REJECT)'; then pass "iptables INPUT default বন্ধ"
else fail "আগত traffic-এর default নীতি 'বন্ধ' নয়" "Module 08 (ufw), 11 (iptables) বা 14 (nftables)"; fi
if [ -d /proc/sys/net/ipv6 ] && have ip6tables && ! grep -Eq 'table (inet|ip6) ' <<<"$rules"; then
  warn "IPv6 চালু, কিন্তু তার কোনো firewall rule নেই" "IPv4 দরজা বন্ধ, IPv6 জানালা খোলা! Module 12"
fi
echo "  বাইরের দিকে খোলা port (127.x ও ::1 বাদে):"
ss -H -tulpn 2>/dev/null | awk '$5 !~ /^(127\.|\[::1\]|\[::ffff:127)/{n=split($5,a,":"); print "     " $1 "/" a[n] "  " $5 "  " $7}' | sort -u
if ss -H -tln 2>/dev/null | awk '{print $4}' | grep -v -E '^(127\.|\[::1\])' | grep -Eq ':(3306|5432|6379|27017|9200|11211|2375)$'; then
  fail "Database/cache/Docker API সব interface-এ শুনছে" "bind 127.0.0.1 বা private IP করুন (Module 22)"
else pass "পরিচিত database port বাইরের interface-এ নেই"; fi

head_ "5. Kernel (Module 19)"
sc() {  # sc <key> <regex>
  local f="/proc/sys/${1//.//}" v
  [ -r "$f" ] || { info "$1 এই kernel-এ নেই"; return; }
  v=$(cat "$f"); [[ $v =~ ^($2)$ ]] && pass "$1 = $v" || fail "$1 = $v" "চাই: $2 (labs/conf/99-hardening-sysctl.conf)"
}
sc net.ipv4.tcp_syncookies 1
sc net.ipv4.conf.all.accept_redirects 0
sc net.ipv4.conf.all.send_redirects 0
sc net.ipv4.conf.all.accept_source_route 0
sc net.ipv4.conf.all.rp_filter '[12]'
sc kernel.randomize_va_space 2
sc kernel.kptr_restrict '[12]'
sc kernel.dmesg_restrict 1
sc kernel.unprivileged_bpf_disabled '[12]'
sc fs.suid_dumpable 0
[ "$(cat /proc/sys/net/ipv4/ip_forward)" = 1 ] && info "ip_forward = 1 (router, VPN বা Docker হলে স্বাভাবিক)"

head_ "6. File (Module 20)"
x=$(find / -xdev -type d -perm -0002 ! -perm -1000 -print 2>/dev/null | head -5 | xargs)
[ -z "$x" ] && pass "sticky bit ছাড়া world-writable folder নেই" || fail "সবাই লিখতে পারে: $x" "chmod o-w বা chmod +t"
x=$(find /etc -xdev -type f -perm -0002 -print 2>/dev/null | head -5 | xargs)
[ -z "$x" ] && pass "/etc-তে world-writable file নেই" || fail "/etc-তে সবাই লিখতে পারে: $x" "chmod o-w"
x=$(find /usr/local /opt /home /tmp /var /srv -xdev -type f -perm /6000 -print 2>/dev/null | head -5 | xargs)
[ -z "$x" ] && pass "অস্বাভাবিক জায়গায় SUID/SGID file নেই" || warn "SUID/SGID: $x" "চেনা না হলে তদন্ত করুন"
if have findmnt; then
  o=$(findmnt -no OPTIONS /tmp 2>/dev/null)
  [[ $o == *nosuid* && $o == *nodev* ]] && pass "/tmp আলাদা, nosuid,nodev" || warn "/tmp nosuid,nodev নয়" "Module 20"
fi

head_ "7. পাহারা ও log (Module 17, 21, 25, 26)"
if active fail2ban || active crowdsec; then pass "fail2ban/crowdsec চালু"; else warn "Brute-force পাহারা নেই" "Module 17"; fi
active auditd && pass "auditd চালু" || warn "auditd চালু নয়" "Module 25"
if have getenforce; then [ "$(getenforce)" = Enforcing ] && pass "SELinux enforcing" || fail "SELinux $(getenforce)" "Module 21"
elif have aa-enabled && [ "$(aa-enabled 2>/dev/null)" = Yes ]; then pass "AppArmor চালু"
else warn "SELinux/AppArmor চালু নয়" "Module 21"; fi
[ -d /var/log/journal ] && pass "journal disk-এ থাকে" || warn "journal শুধু RAM-এ, reboot-এ হারাবে" "sudo mkdir -p /var/log/journal && sudo systemctl restart systemd-journald"
if have aide; then pass "AIDE install আছে"; else warn "File integrity checker নেই" "Module 26"; fi
if have timedatectl && [ "$(timedatectl show -p NTPSynchronized --value 2>/dev/null)" = yes ]; then pass "ঘড়ি sync করা"; else warn "ঘড়ির sync নিশ্চিত নয়" "chrony চালু করুন, ভুল সময়ে log অর্থহীন"; fi

T=$((P + W + F))
printf '\n== ফল ==\n  PASS %d   WARN %d   FAIL %d   Score %d%%\n' "$P" "$W" "$F" "$((P * 100 / T))"
echo "  আগে সব FAIL ঠিক করুন, তারপর WARN। 100% মানেও 'hack অসম্ভব' নয়।"
[ "$F" -eq 0 ]
