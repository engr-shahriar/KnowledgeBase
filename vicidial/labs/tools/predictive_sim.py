#!/usr/bin/env python3
"""Predictive dialer-এর খেলনা model।

একটা দিনের call center বানায়: agent, answer rate, কথার সময়। তারপর আলাদা
dial level-এ agent কত ব্যস্ত আর drop কত, দেখায়। কোনো আসল call যায় না।

    python3 predictive_sim.py --agents 20 --answer 0.25 --talk 120
"""
import argparse
import random


def run(level, a, adaptive=False):
    rnd = random.Random(a.seed)
    free = [0.0] * a.agents          # প্রতি agent কখন খালি হবে
    ringing, waiting = [], []        # [(কখন ফল, ধরবে কি)], [কখন ধরেছে]
    talk = answered = dropped = 0
    recent = []                      # শেষ ১৫ মিনিটের (সময়, drop কি)
    for t in range(a.hours * 3600):
        if t % 3 == 0:               # VICIdial প্রায় ২.৫ সেকেন্ড পর পর হিসাব করে
            ready = sum(f <= t for f in free)
            want = round(ready * level) - len(ringing) - len(waiting)
            for _ in range(max(0, min(want, a.cps * 3))):
                ok = rnd.random() < a.answer
                ringing.append((t + (rnd.randint(5, 20) if ok else a.ring), ok))
        done = [r for r in ringing if r[0] <= t]
        ringing = [r for r in ringing if r[0] > t]
        for _, ok in done:
            if ok:
                answered += 1
                waiting.append(t)
        for i, f in enumerate(free):
            if waiting and f <= t:
                waiting.pop(0)
                d = max(5, rnd.expovariate(1 / a.talk))
                free[i] = t + d + a.wrap
                talk += d
                recent.append((t, 0))
        late = [w for w in waiting if t - w >= a.drop_seconds]
        if late:
            dropped += len(late)
            recent += [(t, 1)] * len(late)
            waiting = [w for w in waiting if t - w < a.drop_seconds]
        if adaptive and t % 15 == 0:
            recent = [r for r in recent if t - r[0] < 900]
            rate = 100 * sum(r[1] for r in recent) / max(1, len(recent))
            level = max(1.0, level - 0.1) if rate > a.limit else min(a.max_level, level + 0.02)
    busy = 100 * talk / (a.agents * a.hours * 3600)
    return busy, 100 * dropped / max(1, answered), answered, level


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--agents", type=int, default=20)
    p.add_argument("--answer", type=float, default=0.25, help="কত ভাগ মানুষ ধরে (0-1)")
    p.add_argument("--talk", type=int, default=120, help="গড় কথা, সেকেন্ড")
    p.add_argument("--wrap", type=int, default=10, help="ফল লেখার সময়")
    p.add_argument("--ring", type=int, default=26, help="Dial Timeout")
    p.add_argument("--drop-seconds", type=int, default=5)
    p.add_argument("--limit", type=float, default=3.0, help="Drop Percentage Limit")
    p.add_argument("--max-level", type=float, default=6.0)
    p.add_argument("--cps", type=int, default=5)
    p.add_argument("--hours", type=int, default=4)
    p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    print(f"{a.agents} agent, answer {a.answer:.0%}, গড় কথা {a.talk}s, {a.hours} ঘণ্টা\n")
    print("Method        শেষ level  কথায় ব্যস্ত  Drop     কথা হলো")
    for lv in (1, 1.5, 2, 3, 4):
        b, d, n, _ = run(lv, a)
        print(f"RATIO {lv:<8}{lv:>7}{b:>12.0f}%{d:>9.1f}%{n:>9}")
    b, d, n, lv = run(1, a, True)
    print(f"ADAPT ({a.limit:g}%)   {lv:>7.1f}{b:>12.0f}%{d:>9.1f}%{n:>9}")
