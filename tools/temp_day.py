"""สรุปเช็คชื่อพนักงานชั่วคราวทั้งวัน (3 กะ) — ส่งให้ tawan คนเดียว
ใช้: python3 tools/temp_day.py <YYYY-MM-DD> <att_f2.json> <att_f3.json>  → JSON {"subject","text"}"""
import json, sys, subprocess, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
d, a2, a3 = sys.argv[1:4]
blocks, miss = [], {"โรง 2": [], "โรง 3": []}
for st in ("07:00", "15:00", "23:00"):
    j = json.loads(subprocess.check_output([sys.executable, str(HERE/"temp_report.py"), d, st, a2, a3]))
    body = j["text"].split("\n", 2)[2]  # ตัดบรรทัด "👷 ..." และวันที่ออก
    blocks.append(f"━━ {j['text'].split(chr(10))[1].split(' ',1)[1]} ━━\n{body}")
    for part in j["subject"].split(" | ")[1:]:
        m = re.match(r"(โรง \d) (.*)", part)
        if m and not m.group(2).startswith(("ครบ", "ไม่มี")): miss[m.group(1)].append(f"{ {'07:00':'กะเช้า','15:00':'กะบ่าย','23:00':'กะดึก'}[st]} {m.group(2)}")
dd = f"{d[8:]}/{d[5:7]}"
subj = " | ".join(f"{k} " + ("ครบทุกกะ" if not v else "; ".join(v)) for k, v in miss.items())
print(json.dumps({"subject": f"สรุปเช็คชื่อพนักงานชั่วคราว {dd} (3 กะ) | {subj}",
                  "text": f"👷 สรุปเช็คชื่อเฉพาะพนักงานชั่วคราว\nวันที่ {dd} · 3 กะ\n\n" + "\n\n".join(blocks)}, ensure_ascii=False))
