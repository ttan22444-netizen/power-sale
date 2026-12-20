"""สรุปเช็คชื่อพนักงานชั่วคราวทั้งวัน (กะหลัก 3 กะ + กะ 19:00/08:00 ถ้ามีชั่วคราวเข้า) — ส่งให้ tawan คนเดียว
ใช้: python3 tools/temp_day.py <YYYY-MM-DD> <att_f2.json> <att_f3.json>  → JSON {"subject","text"}"""
import json, sys, subprocess, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
d, a2, a3 = sys.argv[1:4]
blocks, miss, cols = [], {"โรง 2": [], "โรง 3": []}, []
SN = {'07:00':'กะเช้า','08:00':'เวลาปกติ','15:00':'กะบ่าย','19:00':'กะดึก 19:00','23:00':'กะดึก'}
run = lambda st: json.loads(subprocess.check_output([sys.executable, str(HERE/"temp_report.py"), d, st, a2, a3]))
res = {st: run(st) for st in ("07:00", "08:00", "15:00", "19:00", "23:00")}
# กะหลัก 07/15/23 แสดงเสมอ; กะพิเศษ (08:00 ปกติ, 19:00 กะยาว 19–07) แสดงเฉพาะวันที่มีชั่วคราวเข้า
has = lambda st: any(not p.endswith("ไม่มีชั่วคราว") for p in res[st]["subject"].split(" | ")[1:])
for st in [s for s in res if s in ("07:00", "15:00", "23:00") or has(s)]:
    j = res[st]
    body = j["text"].split("\n", 2)[2]  # ตัดบรรทัด "👷 ..." และวันที่ออก
    cols.append((j['text'].split(chr(10))[1].split(' ',1)[1], {re.search(r'โรง (\d)', pp).group(1): pp.strip().split(chr(10)) for pp in body.split(chr(10)*2) if re.search(r'โรง (\d)', pp)}))
    blocks.append(f"━━ {j['text'].split(chr(10))[1].split(' ',1)[1]} ━━\n{body}")
    for part in j["subject"].split(" | ")[1:]:
        m = re.match(r"(โรง \d) (.*)", part)
        if m and not m.group(2).startswith(("ครบ", "ไม่มี")): miss[m.group(1)].append(f"{SN[st]} {m.group(2)}")
dd = f"{d[8:]}/{d[5:7]}"
subj = " | ".join(f"{k} " + ("ครบทุกกะ" if not v else "; ".join(v)) for k, v in miss.items())
import html as H
def cell(lines):
    if not lines: return "<td></td>"
    hd, rest = lines[0], lines[1:]
    col = "#14864a" if hd.startswith("🟢") else "#c0392b" if hd.startswith("🔴") else "#6b7684"
    out = f'<div style="font-weight:700;color:{col}">{H.escape(hd.split(" ",3)[-1] if hd.startswith(("🟢","🔴","⏳")) else hd)}</div>'
    for l in rest:
        if l.startswith("ผู้เช็ค:"): out += f'<div style="color:#6b7684;font-size:13px;margin-top:4px">{H.escape(l)}</div>'
        else: out += f'<div style="color:{"#c0392b" if l.startswith(("❌","⏳")) else "#1d2430"}">{H.escape(l)}</div>'
    return f'<td style="vertical-align:top;padding:6px;border:1px solid #e2e6ea">{out}</td>'
th = "".join(f'<th style="padding:6px;border:1px solid #e2e6ea;background:#f4f6f8">{H.escape(n)}</th>' for n, _ in cols)
rows = "".join(f'<tr><th style="padding:6px;border:1px solid #e2e6ea;background:#f4f6f8;white-space:nowrap">{pl}</th>' + "".join(cell(c.get(pl.split()[1])) for _, c in cols) + "</tr>" for pl in ("โรง 2", "โรง 3"))
html = (f'<div style="font-family:Tahoma,sans-serif;font-size:16px;color:#1d2430">👷 <b>สรุปเช็คชื่อเฉพาะพนักงานชั่วคราว</b><br>วันที่ {dd} · {len(cols)} กะ<br><br>'
        f'<table style="border-collapse:collapse;font-size:16px"><tr><th style="border:1px solid #e2e6ea"></th>{th}</tr>{rows}</table></div>')
print(json.dumps({"subject": f"สรุปเช็คชื่อพนักงานชั่วคราว {dd} ({len(cols)} กะ) | {subj}",
                  "html": html, "text": f"👷 สรุปเช็คชื่อเฉพาะพนักงานชั่วคราว\nวันที่ {dd} · {len(cols)} กะ\n\n" + "\n\n".join(blocks)}, ensure_ascii=False))
