"""อีเมลรายงานพนักงานชั่วคราว รายกะ (ใช้กับงานตั้งเวลาส่งอัตโนมัติ)
ใช้: python3 tools/temp_report.py <วันที่ YYYY-MM-DD> <กะเริ่ม HH:MM> <att_f2.json> <att_f3.json>
  att_*.json = รายการ [{"emp_id":"..","status":"มา|สาย|ลา|ขาด","checked_by":".."}] ของวันที่นั้น (จาก Supabase)
พิมพ์ JSON {"subject":..,"html":..,"text":..}"""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://ttan22444-netizen.github.io/power-sale/temp.html"
CREWS = [("07:00",7,16,["กะA"],"กะเช้า"),("07:00",6,16,["กะAH"],"กะเช้า"),("07:00",7,19,["กะAC","กะACH"],"กะเช้า"),
         ("08:00",8,17,["ปกติ"],"เวลาปกติ"),("15:00",15,24,["กะB","กะBH"],"กะบ่าย"),("19:00",19,31,["กะBC","กะBCH"],"กะดึก"),
         ("23:00",23,32,["กะC","กะCH"],"กะดึก")]
PL = [("f2","KSP · ไฟฟ้าผลิต 2","f2/roster.json","#047857"),("f3","KPPP · ไฟฟ้าผลิต 3","roster.json","#1d4ed8")]
COL = {"มา":"#14864a","สาย":"#b7791f","ลา":"#2563eb","ขาด":"#c0392b"}
hh = lambda h: f"{h%24:02d}:00"
d, start = sys.argv[1], sys.argv[2]
atts = [json.load(open(p, encoding="utf-8")) for p in sys.argv[3:5]]
html, text, flags = [], [], []
for (key, name, rp, col), att in zip(PL, atts):
    r = json.loads((ROOT/rp).read_text(encoding="utf-8")); sc = r["sched"].get(d, {})
    A = {str(a["emp_id"]): a for a in att}
    rows = []
    for p in r["people"]:
        if p["role"] != "Temporary": continue
        c = next((c for c in CREWS if sc.get(p["id"]) in c[3]), None)
        if not c or c[0] != start: continue
        a = A.get(str(p["id"]), {})
        rows.append((p["name"], p["id"], "ทีม "+p["crew"].replace("กะ",""), hh(c[1]), hh(c[2]), a.get("status"), a.get("checked_by"), c[4]))
    link = f"{BASE}?p={key}&d={d}&s={start}"
    if not rows:
        html.append(f'<h3 style="color:{col}">{name}</h3><p>ไม่มีพนักงานชั่วคราวเข้ากะนี้</p>'); text.append(f"{name}: ไม่มีพนักงานชั่วคราวเข้ากะนี้"); continue
    pres = [x for x in rows if x[5] in ("มา","สาย")]; miss = [x for x in rows if x[5] and x[5] not in ("มา","สาย")]; wait = [x for x in rows if not x[5]]
    if len(wait) == len(rows): s, sc_ = f"⏳ ยังไม่เช็คชื่อ · ชั่วคราว {len(rows)} คน", "#6b7684"
    elif not miss and not wait: s, sc_ = f"✅ มาครบ {len(pres)}/{len(rows)} คน", "#14864a"
    else:
        s = f"❌ มา {len(pres)}/{len(rows)} คน" + (" · ขาด/ลา: "+", ".join(f"{x[0]} ({x[5]})" for x in miss) if miss else "") + (f" · ยังไม่เช็ค {len(wait)}" if wait else ""); sc_ = "#c0392b"
    flags.append("ครบ" if sc_=="#14864a" else "ยังไม่เช็ค" if sc_=="#6b7684" else "ขาด")
    teams = ", ".join(sorted({x[2] for x in rows}))
    by = next((x[6] for x in rows if x[6]), None)
    tr = "".join(f'<tr><td style="padding:6px 8px;border-bottom:1px solid #e2e6ea">{x[0]}</td><td style="padding:6px 8px;border-bottom:1px solid #e2e6ea">{x[1]}</td><td style="padding:6px 8px;border-bottom:1px solid #e2e6ea">{x[2]}</td><td style="padding:6px 8px;border-bottom:1px solid #e2e6ea">{x[3]}</td><td style="padding:6px 8px;border-bottom:1px solid #e2e6ea">{x[4]}</td><td style="padding:6px 8px;border-bottom:1px solid #e2e6ea;font-weight:700;color:{COL.get(x[5],"#6b7684")}">{x[5] or "ยังไม่เช็ค"}</td></tr>' for x in rows)
    html.append(f'''<h3 style="color:{col};margin:18px 0 6px">{name} · {rows[0][7]} {start} · {teams}</h3>
<div style="background:#f4f6f8;padding:8px 10px;border-radius:8px;font-weight:700;color:{sc_}">{s}</div>
<table style="border-collapse:collapse;margin-top:6px;font-size:14px"><tr style="color:#6b7684;text-align:left"><th style="padding:6px 8px">ชื่อ–นามสกุล</th><th style="padding:6px 8px">รหัส</th><th style="padding:6px 8px">ทีม</th><th style="padding:6px 8px">เข้า</th><th style="padding:6px 8px">ออก</th><th style="padding:6px 8px">สถานะ</th></tr>{tr}</table>
<p style="font-size:13px;color:#6b7684">{"ผู้เช็ค: "+by+" · " if by else ""}<a href="{link}">เปิดรายงาน (บันทึกรูป / Excel)</a></p>''')
    text.append(f"{name} {rows[0][7]} {start} · {teams}\n{s}\n" + "\n".join(f"- {x[0]} ({x[1]}) {x[2]} เข้า {x[3]} ออก {x[4]} — {x[5] or 'ยังไม่เช็ค'}" for x in rows) + f"\nรายงาน: {link}")
dd = f"{d[8:]}/{d[5:7]}/{d[:4]}"
tag = "ขาด" if "ขาด" in flags else "ยังไม่เช็ค" if "ยังไม่เช็ค" in flags else "ครบ"
subject = f"[ชั่วคราว {tag}] รายงานพนักงานชั่วคราว {dd} กะ {start} (F2+F3)"
body = f'<div style="font-family:Tahoma,sans-serif;color:#1d2430"><h2 style="margin:0">👷 รายงานการมาทำงาน พนักงานชั่วคราว</h2><div style="color:#6b7684">วันที่ {dd} · กะเริ่ม {start} · เวลาเข้า–ออกตามตารางกะ</div>{"".join(html)}<p style="font-size:12px;color:#9aa5b1">ส่งอัตโนมัติจากเว็บขายไฟ F2/F3</p></div>'
print(json.dumps({"subject": subject, "html": body, "text": f"รายงานพนักงานชั่วคราว {dd} กะ {start}\n\n" + "\n\n".join(text)}, ensure_ascii=False))
