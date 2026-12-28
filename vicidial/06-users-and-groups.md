# Module 06: User, User Group ও অনুমতি

[⬅ পূর্ববর্তী: Admin panel চেনা ও প্রথম setup](05-admin-panel.md) | [Course home](README.md) | [পরবর্তী: ফোন ➡](07-phones.md)

**Level:** Beginner · **সময়:** ১ ঘণ্টা · **Hands-on:** হ্যাঁ

---

![User level-এর সিঁড়ি](images/user-levels.svg)

## 6.1 User Level: কে কতটা পারবে

| Level | কে | কোথায় ঢুকতে পারেন |
|---|---|---|
| ১ | সাধারণ agent | Agent পাতা |
| ২ থেকে ৬ | অভিজ্ঞ agent, closer, team lead | Agent পাতা (closer হতে ২-এর বেশি) |
| ৭ | যিনি শুধু report দেখেন | Admin-এর report অংশ |
| ৮ | Manager | Admin, কিন্তু শুধু ৭ বা তার নিচের user বদলাতে পারেন |
| ৯ | প্রধান admin | সব |

⭐ Level ৮ বা ৯ দিলেই সব খোলে না। User-এর পাতায় আলাদা আলাদা permission আছে (**Modify Campaigns**, **Load Leads**, **Delete Lists**, **AST Admin Access**...)। Level হলো দরজা, permission হলো ভেতরের ঘরের চাবি।

## 6.2 আগে User Group, তারপর User

User Group = দল। একই দলের সবাই একই অনুমতি পায়।

**User Groups → Add A New User Group**

| ঘর | উদাহরণ | মানে |
|---|---|---|
| Group | `AGENTS` | ID, ফাঁকা জায়গা নয় |
| Description | কোচিং-এর agent | |

তারপর group-টা খুলে:

| ঘর | কী দেবেন |
|---|---|
| **Allowed Campaigns** | এই দল কোন কোন campaign-এ ঢুকতে পারবে। ⭐ না দিলে login পাতায় campaign-এর নামই আসবে না |
| **Allowed Reports** | Level ৭+ হলে কোন report দেখবেন |
| **Allowed User Groups** | কোন দলের তথ্য দেখতে পাবেন (আলাদা client-এর জন্য জরুরি) |
| **Force Timeclock Login** | হাজিরা না দিলে agent পাতা খুলবে না |
| **Admin IP Whitelist** | কোন IP থেকে admin খোলা যাবে |

## 6.3 প্রথম agent বানানো

**Users → Add A New User**

| ঘর | উদাহরণ |
|---|---|
| User Number | `1001` |
| Password | `Rahim2026Dhaka` (শুধু অক্ষর ও সংখ্যা) |
| Full Name | Abdur Rahim |
| User Level | 1 |
| User Group | AGENTS |
| Phone Login | ফাঁকা রাখুন, অথবা `cc101` |

Submit-এর পর আবার খুলে agent-এর অনুমতিগুলো:

| ঘর | মানে | নতুন agent-এ |
|---|---|---|
| **Agent Call Manual** | নিজে নম্বর লিখে call | 0 (দরকার না হলে) |
| **Agent-Only Callbacks** | নিজের callback নিজে | 1 |
| **Vicidial Recording** | Recording চলতে পারে | 1 |
| **Vicidial Transfers** | Transfer করতে পারবে | দরকার মতো |
| **Closer Default Blended** | Inbound + outbound একসাথে | Blended হলে 1 |
| **Agent Choose Ingroups** | কোন queue থেকে call নেবে নিজে বাছবে | 0, manager ঠিক করবেন |
| **Hide phone** ধরনের ঘর | পর্দায় নম্বর লুকানো | Data চুরির ভয় থাকলে |

## 6.4 ৫০ জন agent এক ঘণ্টায়

একটা একটা বানাবেন না।

- **Copy User**: একজনকে ঠিকমতো বানিয়ে তার copy। শুধু number, password, নাম বদলান।
- **API**: script দিয়ে ([Module 26](26-non-agent-api.md)-এ `add_user`)।

⚠️ সবাইকে একই password দেবেন না। Agent-রা একে অন্যের নামে login করলে report-এর কোনো দাম থাকে না।

## 6.5 চাকরি ছাড়লে delete নয়

User মুছলে তার পুরনো recording আর হিসাব কার, বোঝা যায় না। তাই:

1. **Active: N**।
2. Password বদলে দিন।
3. ওই user number **আর কাউকে দেবেন না**।

## 6.6 Lock হয়ে গেলে

টানা ১০ বার ভুল password দিলে user অন্তত ১৫ মিনিটের জন্য আটকে যায়। Agent-এর পর্দায় আসে *"Too many login attempts, try again in 15 minutes"*।

```sql
SELECT user, active, user_level, failed_login_count, last_login_date
FROM vicidial_users WHERE user='1001';
```

Admin-এ ওই user-এর পাতা খুলে কিছু না বদলে শুধু **Submit** দিন। Submit হলেই ভুলের গণনা 0 হয়ে যায়, agent সাথে সাথে আবার চেষ্টা করতে পারেন।

## 6.7 Two-Factor (2FA)

Level ৮ ও ৯-এর জন্য 2FA চালু রাখা ভালো। System Settings-এ **Two-Factor Admin Auth Hours** (কত ঘণ্টা পর আবার code চাইবে) আর একটা Settings Container-এ code কীভাবে যাবে (email, phone, SMS) লিখতে হয়। বিস্তারিত VICIdial-এর নিজের `docs/2FA_TWO_FACTOR_AUTHENTICATION.txt`-এ।

⚠️ Email পাঠানো আগে পরীক্ষা করুন। Code না এলে admin-রাই বাইরে।

## 6.8 API-র জন্য আলাদা user

CRM বা website যে user দিয়ে VICIdial-এ ঢুকবে, তার জন্য:

| ঘর | মান |
|---|---|
| User Level | 8 (lead যোগ করার মতো কাজে) |
| **API Only User** | 1 (web পাতায় ঢুকতে পারবে না) |
| **Agent API Access** | 1 |
| Allowed function | শুধু যেগুলো লাগবে |

## ✅ Checkpoint

- [ ] Level আর permission-এর পার্থক্য জানি
- [ ] Login-এ campaign না দেখালে কোথায় দেখব জানি
- [ ] চাকরি ছাড়া user-এর সাথে কী করব জানি
- [ ] API user আলাদা কেন জানি

## 🧪 Practice

তিনটা group বানান: `AGENTS`, `TEAMLEAD`, `CLIENTVIEW`। প্রতিটায় একজন user। তারপর তিনজনের নামে login করে দেখুন কে কী দেখতে পায়। `CLIENTVIEW` (level ৭) যেন শুধু দুটো report দেখে, আর কিছু নয়।

---

[⬅ পূর্ববর্তী: Admin panel চেনা ও প্রথম setup](05-admin-panel.md) | [Course home](README.md) | [পরবর্তী: ফোন ➡](07-phones.md)
