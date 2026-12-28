#!/usr/bin/env python3
"""VICIdial recording থেকে মান যাচাই (QA): নামানো → লেখা → নিয়মে নম্বর।

  export VICI_URL=... VICI_USER=... VICI_PASS=...
  python3 call_qa.py fetch 1001 2026-12-28          # agent, তারিখ: নতুন recording নামায়
  python3 call_qa.py transcribe                     # pip install faster-whisper লাগে
  python3 call_qa.py score                          # লেখা (.txt) পড়ে নম্বর দেয়
"""
import csv, os, re, sys, urllib.request
from pathlib import Path

from vici_api import call

OUT = Path(os.environ.get("QA_DIR", "qa"))

# (নাম, regex, নম্বর)। নিজের script অনুযায়ী বদলান।
RULES = [
    ("greeting", r"\b(hello|good (morning|afternoon|evening)|hi)\b", 20),
    ("company", r"\b(my name is|calling from|this is)\b", 20),
    ("recording_notice", r"\brecorded\b", 30),
    ("closing", r"\b(thank you|have a (good|great|nice))\b", 30),
]
# এগুলো পেলে মানুষ দেখবেন, নম্বর যা-ই হোক
FLAGS = [
    ("dnc_request", r"\b(do not call|don't call|stop calling|remove me|take me off)\b"),
    ("complaint", r"\b(lawyer|sue|complaint|scam)\b"),
]


def fetch(agent, date):
    OUT.mkdir(exist_ok=True)
    out = call("recording_lookup", agent_user=agent, date=date, stage="pipe", header="NO")
    if out.startswith("ERROR"):
        raise SystemExit(out)
    new = 0
    for line in out.splitlines():
        start, user, rec_id, lead_id, url = line.split("|", 4)
        if not url.startswith("http") or not rec_id.isdigit():
            continue                                  # file এখনো তৈরি হয়নি
        path = OUT / f"{rec_id}_{user}_{lead_id}{Path(url).suffix}"
        if path.exists():
            continue                                  # আগেই নামানো
        tmp = path.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=60) as r, open(tmp, "wb") as f:
            while chunk := r.read(65536):
                f.write(chunk)
        tmp.rename(path)                              # পুরোটা নামলে তবেই আসল নাম
        new += 1
    print(f"নতুন {new}টা recording")


def transcribe():
    from faster_whisper import WhisperModel
    model = WhisperModel("small", device="cpu", compute_type="int8")
    for path in sorted([*OUT.glob("*.mp3"), *OUT.glob("*.wav")]):
        txt = path.with_suffix(".txt")
        if not txt.exists():
            segments, _ = model.transcribe(str(path), vad_filter=True)
            txt.write_text(" ".join(s.text.strip() for s in segments), encoding="utf-8")
            print(txt)


def judge(text):
    low = text.lower().replace("\u2019", "'")
    points = {name: pts if re.search(rx, low) else 0 for name, rx, pts in RULES}
    return points, [name for name, rx in FLAGS if re.search(rx, low)]


def score():
    with open(OUT / "score.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["file", "total", *(r[0] for r in RULES), "flags"])
        for txt in sorted(OUT.glob("*.txt")):
            points, flags = judge(txt.read_text(encoding="utf-8"))
            w.writerow([txt.stem, sum(points.values()), *points.values(), " ".join(flags)])
            print(txt.stem, sum(points.values()), flags)


if __name__ == "__main__":
    cmds = {"fetch": (fetch, 2), "transcribe": (transcribe, 0), "score": (score, 0)}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds or len(sys.argv) - 2 != cmds[sys.argv[1]][1]:
        raise SystemExit(__doc__)
    cmds[sys.argv[1]][0](*sys.argv[2:])
