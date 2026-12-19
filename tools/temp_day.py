"""สรุปเช็คชื่อพนักงานชั่วคราวทั้งวัน (3 กะ) — ส่งให้ tawan คนเดียว
ใช้: python3 tools/temp_day.py <YYYY-MM-DD> <att_f2.json> <att_f3.json>  → JSON {"subject","text"}"""
import json, sys, subprocess, pathlib, re
HERE = pathlib.Path(__file__).resolve().parent
d, a2, a3 = sys.argv[1:4]
blocks, miss, cols = [], {"โรง 2": [], "โรง 3": []}, []
for st in ("07:00", "15:00", "23:00"):
    j = json.loads(subprocess.check_output([sys.executable, str(HERE/"temp_report.py"), d, st, a2, a3]))
    body = j["text"].split("\n", 2)[2]  # ตัดบรรทัด "👷 ..." และวันที่ออก
    cols.append((j['text'].split(chr(10))[1].split(' ',1)[1], {re.search(r'โรง (\d)', pp).group(1): pp.strip().split(chr(10)) for pp in body.split(chr(10)*2) if re.search(r'โรง (\d)', pp)}))
    blocks.append(f"━━ {j['text'].split(chr(10))[1].split(' ',1)[1]} ━━\n{body}")
    for part in j["subject"].split(" | ")[1:]:
        m = re.match(r"(โรง \d) (.*)", part)
        if m and not m.group(2).startswith(("ครบ", "ไม่มี")): miss[m.group(1)].append(f"{ {'07:00':'กะเช้า','15:00':'กะบ่าย','23:00':'กะดึก'}[st]} {m.group(2)}")
dd = f"{d[8:]}/{d[5:7]}"
subj = " | ".join(f"{k} " + ("ครบทุกกะ" if not v else "; ".join(v)) for k, v in miss.items())
import html as H
F = "font-family:'Segoe UI',Tahoma,'Noto Sans Thai',sans-serif"
SH = {"กะเช้า": ("☀️", "#b45309", "#fef3c7"), "กะบ่าย": ("🌤️", "#c2410c", "#ffedd5"), "กะดึก": ("🌙", "#4338ca", "#e0e7ff")}
PLC = {"2": ("#047857", "#ecfdf5", "KSP"), "3": ("#1d4ed8", "#eff6ff", "KPPP")}
def pill(hd):
    ok, bad = hd.startswith("🟢"), hd.startswith("🔴")
    txt = H.escape(hd.split(" ", 3)[-1])
    bg, fg = ("#dcfce7", "#15803d") if ok else ("#fee2e2", "#b91c1c") if bad else ("#f1f5f9", "#64748b")
    return f'<span style="display:inline-block;background:{bg};color:{fg};font-weight:700;font-size:15px;padding:3px 10px;border-radius:999px;white-space:nowrap">{"✓ " if ok else "✕ " if bad else ""}{txt}</span>'
def cell(lines, tint):
    if not lines: return f'<td style="background:{tint};border-radius:12px;padding:12px;color:#94a3b8;font-size:15px;vertical-align:top">—</td>'
    hd, rest = lines[0], lines[1:]
    if not hd.startswith(("🟢", "🔴", "⏳")):
        return f'<td style="background:{tint};border-radius:12px;padding:12px;color:#94a3b8;font-size:15px;vertical-align:top">ไม่มีชั่วคราว</td>'
    out = pill(hd) + '<div style="height:8px"></div>'
    for l in rest:
        if l.startswith("ผู้เช็ค:"):
            out += f'<div style="margin-top:10px;padding-top:8px;border-top:1px dashed #cbd5e1;color:#64748b;font-size:13px;line-height:1.4">👤 {H.escape(l[8:])}</div>'
        else:
            bad = l.startswith(("❌", "⏳")); name = H.escape(l[2:])
            dot = f'<span style="display:inline-block;width:20px;height:20px;line-height:20px;text-align:center;border-radius:50%;background:{"#ef4444" if l.startswith("❌") else "#94a3b8" if bad else "#22c55e"};color:#fff;font-size:12px;font-weight:700;margin-right:6px">{"✕" if l.startswith("❌") else "…" if bad else "✓"}</span>'
            out += f'<div style="font-size:16px;line-height:1.45;padding:3px 0;word-break:keep-all;color:{"#b91c1c" if bad else "#0f172a"};{"font-weight:700;" if bad else ""}">{dot}{name}</div>'
    return f'<td style="background:{tint};border-radius:12px;padding:10px 8px;vertical-align:top;width:33%">{out}</td>'
gap = '<td style="width:6px"></td>'
head = gap.join(f'<td style="background:{SH[n.split()[0]][2]};border-radius:12px;padding:10px 12px;text-align:center"><div style="font-size:22px">{SH[n.split()[0]][0]}</div><div style="font-weight:800;font-size:16px;color:{SH[n.split()[0]][1]}">{n.split()[0]}</div><div style="font-size:13px;color:#64748b">{n.split()[1]} น.</div></td>' for n, _ in cols)
body_rows = ""
for k in ("2", "3"):
    c, tint, co = PLC[k]
    body_rows += f'<tr><td colspan="5" style="padding:14px 0 6px"><div style="background:{c};border-radius:10px;padding:8px 12px;color:#fff;font-weight:800;font-size:18px">🏭 โรง {k} <span style="font-weight:600;font-size:13px;color:#ffffffcc">· {co}</span></div></td></tr><tr>'
    body_rows += gap.join(cell(cc.get(k), tint) for _, cc in cols) + "</tr>"
chips = "".join(f'<td style="padding:4px"><div style="background:{"#dcfce7" if not v else "#fee2e2"};border-left:5px solid {"#22c55e" if not v else "#ef4444"};border-radius:10px;padding:10px 12px;font-size:16px;color:#0f172a"><b>โรง {k[-1]}</b> · {"ครบทุกกะ ✓" if not v else H.escape("; ".join(v))}</div></td>' for k, v in miss.items())
html = (f'<div style="background:#f1f5f9;padding:10px 4px;{F}"><div style="max-width:760px;margin:0 auto;background:#ffffff;border-radius:18px;overflow:hidden;box-shadow:0 2px 10px rgba(15,23,42,.08)">'
        f'<div style="background:linear-gradient(135deg,#0f172a,#1e3a8a);background-color:#0f172a;padding:20px 20px 18px;color:#fff">'
        f'<div style="font-size:14px;letter-spacing:.5px;color:#93c5fd;font-weight:700">👷 พนักงานชั่วคราว · เช็คชื่อ</div>'
        f'<div style="font-size:26px;font-weight:800;margin-top:4px">สรุปประจำวัน {dd}</div>'
        f'<div style="font-size:14px;color:#cbd5e1;margin-top:2px">โรง 2 (KSP) และโรง 3 (KPPP) · ครบ 3 กะ</div></div>'
        f'<div style="padding:12px 6px 4px"><table role="presentation" style="width:100%;border-collapse:collapse"><tr>{chips}</tr></table></div>'
        f'<div style="padding:0 10px 16px"><table role="presentation" style="width:100%;border-collapse:separate;border-spacing:0">'
        f'<tr>{head}</tr>{body_rows}</table></div>'
        f'<div style="background:#f8fafc;padding:12px 20px;color:#94a3b8;font-size:12px;border-top:1px solid #e2e8f0">✓ มา · ✕ ขาด/ลา · … ยังไม่เช็ค — ส่งอัตโนมัติจากเว็บขายไฟ</div>'
        f'</div></div>')
print(json.dumps({"subject": f"สรุปเช็คชื่อพนักงานชั่วคราว {dd} (3 กะ) | {subj}",
                  "html": html, "text": f"👷 สรุปเช็คชื่อเฉพาะพนักงานชั่วคราว\nวันที่ {dd} · 3 กะ\n\n" + "\n\n".join(blocks)}, ensure_ascii=False))
