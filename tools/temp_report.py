"""อีเมลรายงานพนักงานชั่วคราว รายกะ (ใช้กับงานตั้งเวลาส่งอัตโนมัติ)
ใช้: python3 tools/temp_report.py <วันที่ YYYY-MM-DD> <กะเริ่ม HH:MM> <att_f2.json> <att_f3.json>
  att_*.json = รายการ [{"emp_id":"..","status":"มา|สาย|ลา|ขาด","checked_by":".."}] ของวันที่นั้น (จาก Supabase)
พิมพ์ JSON {"subject":..,"html":..,"text":..}"""
import json, sys, pathlib, re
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
nick = lambda n: re.sub(r"^(นาย|นางสาว|นาง|น\.ส\.)\s*", "", n).split(" ")[0]
parts, subj, shift_txt = [], [], ""
for (key, name, rp, col), att in zip(PL, atts):
    plant = "โรง 2" if key == "f2" else "โรง 3"
    r = json.loads((ROOT/rp).read_text(encoding="utf-8")); sc = r["sched"].get(d, {})
    A = {str(a["emp_id"]): a for a in att}
    rows = []
    for p in r["people"]:
        if p["role"] != "Temporary": continue
        c = next((c for c in CREWS if sc.get(p["id"]) in c[3]), None)
        if not c or c[0] != start: continue
        a = A.get(str(p["id"]), {})
        rows.append(dict(name=p["name"], team="ทีม "+p["crew"].replace("กะ",""), tin=hh(c[1]), tout=hh(c[2]), st=a.get("status"), by=a.get("checked_by"), sh=c[4]))
    if not rows:
        parts.append(f"{plant} · ไม่มีชั่วคราวเข้ากะนี้"); subj.append(f"{plant} ไม่มีชั่วคราว"); continue
    pres = [x for x in rows if x["st"] in ("มา","สาย")]; miss = [x for x in rows if x["st"] and x["st"] not in ("มา","สาย")]; wait = [x for x in rows if not x["st"]]
    n = len(rows)
    if len(wait) == n: hd = f"⏳ {plant} ยังไม่เช็คชื่อ"; subj.append(f"{plant} ยังไม่เช็คชื่อ")
    elif not miss and not wait: hd = f"🟢 {plant} ครบ {len(pres)}/{n}"; subj.append(f"{plant} ครบ {len(pres)}/{n}")
    else:
        hd = f"🔴 {plant} มา {len(pres)}/{n}"
        subj.append(f"{plant} ขาด " + ", ".join(f"{nick(x['name'])}({x['st']})" for x in miss) if miss else f"{plant} ยังเช็คไม่ครบ")
    L = [hd]
    for x in rows:
        if x["st"] in ("มา","สาย"): L.append(f"✅ {x['name']}" + (" (สาย)" if x["st"]=="สาย" else ""))
        elif x["st"]: L.append(f"❌ {x['name']} ({x['st']})")
        else: L.append(f"⏳ {x['name']} (ยังไม่เช็ค)")
    by = next((x["by"] for x in rows if x["by"]), None)
    if by:
        ROLE = {"Unit Head":"หัวหน้ากะ","Team Leader":"หัวหน้าชุด","Operator":"Operator","Temporary":"ชั่วคราว"}
        bp = next((q for q in r["people"] if q["name"].replace(" ","") == by.replace(" ","")), None)
        L.append(f"ผู้เช็ค: {by}" + (f" ({ROLE.get(bp['role'], bp['role'])})" if bp else ""))
    parts.append("\n".join(L))
    if not shift_txt: shift_txt = f"{rows[0]['sh']} {rows[0]['tin'][:2]}–{'24' if rows[0]['tout']=='00:00' else rows[0]['tout'][:2]}"
dd = f"{d[8:]}/{d[5:7]}/{d[:4]}"
subject = f"เช็คชื่อพนักงานชั่วคราว {dd[:5]} กะ {start} | " + " | ".join(subj)
text = f"👷 เช็คชื่อเฉพาะพนักงานชั่วคราว\n{dd[:5]} {shift_txt or 'กะ '+start}\n\n" + "\n\n".join(parts)
complete = not any("ยังไม่เช็ค" in x or "ยังเช็คไม่ครบ" in x for x in subj)
print(json.dumps({"subject": subject, "text": text, "complete": complete}, ensure_ascii=False))
