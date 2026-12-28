# สร้าง Checklist A4 สำหรับพิมพ์ไว้หน้างาน (check/sop/off-check.pdf, on-check.pdf)
# ใช้: python3 tools/sop_check.py <โฟลเดอร์ฟอนต์ @fontsource/sarabun/files>  เลขขั้นต้องตรงกับ SOP และแผ่นหน้าตู้ (tools/sop_a4.py)
import asyncio, base64, pathlib, re, sys
from playwright.async_api import async_playwright
FD=pathlib.Path(sys.argv[1]); OUT=pathlib.Path(__file__).parent.parent/'check/sop'
# แผ่นนี้เป็นหน้าสุดท้ายของ SOP ฉบับเต็ม (off.pdf, on.pdf) ด้วย แก้แล้วต้องเปลี่ยนหน้านั้นและ <ชุด>-p<หน้าสุดท้าย>.webp
# [n] = ช่องเขียน กว้าง n มม.
PRE=('ก่อนเริ่ม','ผ่านอบรมแรงสูง · 2 คนขึ้นไป · สวม PPE · ปิดประตูตู้<br>ไม่มีคนทำงานหรือป้าย LOTO ค้าง')
D={
'off':dict(pg=10,c='#17733c',t='เอาไฟโรงงาน 3 มาจ่ายโรงงาน 2',u='ใช้เมื่อโรงงาน 2 ไม่มีไฟเลย และ Gen ยังไม่จ่ายไฟ เท่านั้น',w='ไม่แน่ใจว่าบัสดับจริง ให้ถือว่ามีไฟ ห้ามสับ และแจ้งหัวหน้ากะ',s=[
 ('ยืนยันบัสโรงงาน 2 ดับจริง','Sync TG1N, TG2N เปิดทั้งคู่ · ไฟ OPEN ติด 2 ตู้ · ปลดโหลดแล้ว<br>ห้องควบคุมยืนยันไม่มีแรงดัน ผู้ยืนยัน [46]'),
 ('เช็กแรงดัน 6.6 kV','ไฟ R S T ครบ · Vavg [24] V &nbsp;(6,270–6,930)'),
 ('Alarm ดับหมดทั้ง 2 ตู้','TRIP, LOCKOUT, EXTERNAL FAULT, EXTERNAL ALARM'),
 ('สับ 6.6 kV','แจ้งโรงงาน 3 และห้องควบคุมแล้ว · ไฟ CLOSE ติด เวลา [22] น.'),
 ('เช็กไฟถึงตู้ 3.3 kV','ไฟ R S T ครบ · หม้อแปลงปกติ · Vavg [24] V &nbsp;(3,135–3,465)'),
 ('ยืนยันบัสดับอีกครั้ง','Sync TG1N, TG2N ยังเปิดทั้งคู่ · ห้องควบคุมยืนยันไม่มีแรงดัน<br>ผู้ยืนยัน [46] เวลา [22] น.'),
 ('สับ 3.3 kV','หัวหน้ากะอนุญาตแล้ว · ไฟ CLOSE ติด เวลา [22] น.'),
 ('รับโหลดทีละตัว','กระแสสูงสุด [22] A &nbsp;(ไม่เกิน 700 A) · แจ้งโรงงาน 3 แล้ว')]),
'on':dict(pg=14,c='#c8161d',t='ขนานไฟโรงงาน 3 ช่วยโรงงาน 2',u='ใช้เมื่อ TG1N จ่ายไฟให้โรงงาน 2 อยู่เครื่องเดียว เท่านั้น',w='ห้ามสับ 3.3 kV เอง ทั้งที่หน้าตู้และโต๊ะขาว ให้ AUTO SYNC. สับเท่านั้น',s=[
 ('TG1N จ่ายเครื่องเดียว','52G1 สีแดง, 52G2 สีฟ้า · แรงดันบัส [20] V · ความถี่ [18] Hz'),
 ('เช็กแรงดัน 6.6 kV','ไฟ R S T ครบ · Vavg [24] V &nbsp;(6,270–6,930)'),
 ('Alarm ดับหมดทั้ง 2 ตู้','TRIP, LOCKOUT, EXTERNAL FAULT, EXTERNAL ALARM'),
 ('สับ 6.6 kV รอไว้','แจ้งโรงงาน 3 และห้องควบคุมแล้ว · ไฟ CLOSE ติด เวลา [22] น.'),
 ('เช็กไฟถึงตู้ 3.3 kV','ไฟครบ · สวิตช์อยู่ที่ REM · Vavg [24] V &nbsp;(3,135–3,465)'),
 ('SPEED DROOP = 30','ที่ Governor TG1N'),
 ('MANUAL ปรับ V และ Hz','ไฟ FAULT ดับ 2 ดวง · GEN SIDE [20] V [18] Hz<br>2 ฝั่งใกล้เคียงกัน · BUS SIDE [20] V [18] Hz'),
 ('AUTO กด ON ขนานติด','หัวหน้ากะอนุญาตแล้ว · ไฟ CLOSE 3.3 kV ติด เวลา [22] น.'),
 ('ดึงโหลดจากโรงงาน 3','ดึง [20] kW · กระแสสูงสุด [20] A &nbsp;(ไม่เกิน 700 A)'),
 ('คืนโหลดให้ TG1N','แจ้งโรงงาน 3 แล้ว · Bustie 3.3kV เหลือ [20] kW &nbsp;(ใกล้ 0)'),
 ('OPEN 6.6 แล้ว OPEN 3.3 kV','6.6 kV เวลา [20] น. · 3.3 kV เวลา [20] น.'),
 ('SPEED DROOP กลับ 0','หลัง OPEN ครบ 2 ตัว · ความถี่ [18] Hz &nbsp;(50 Hz)')])}
fs=''.join("@font-face{font-family:S;font-weight:%d;src:url(data:font/woff2;base64,%s);unicode-range:%s}"%(w,base64.b64encode((FD/f'sarabun-{x}-{w}-normal.woff2').read_bytes()).decode(),u) for w in(400,700) for x,u in(('thai','U+0E00-0E7F,U+200C-200D,U+25CC'),('latin','U+0000-00FF,U+2000-206F')))
CSS=fs+'''@page{size:A4;margin:0}*{box-sizing:border-box;margin:0}body{font-family:S;color:#111;-webkit-print-color-adjust:exact}
.a{width:210mm;height:296.8mm;padding:8mm 10mm 7mm 14mm;display:flex;flex-direction:column;gap:2.4mm;overflow:hidden}
.h{border:.7mm solid var(--c);border-left-width:6mm;border-radius:2mm;padding:1.4mm 4mm 2mm}.h h1{font-size:22pt;line-height:1.25;color:var(--c)}.h p{font-size:14pt;font-weight:700;line-height:1.3}
.w{border:.7mm solid #111;border-radius:2mm;padding:1.2mm 3mm;font-size:13.5pt;font-weight:700}
.d{display:flex;justify-content:space-between;font-size:13pt;padding-top:2.5mm}u{display:inline-block;text-decoration:none;border-bottom:.3mm dotted #111;height:1em;vertical-align:baseline}
table{width:100%;flex:1;border-collapse:collapse;table-layout:fixed}td,th{border:.3mm solid #444;padding:.5mm 2.5mm}th{background:#e8ebed;font-size:12pt;height:8mm}
td.n{text-align:center;font-weight:700;font-size:17pt;color:var(--c);padding:0}td b{display:block;font-size:14pt;line-height:1.25}td span{display:block;font-size:12pt;line-height:var(--l)}
td.k{text-align:center;padding:0}td.k i{display:inline-block;width:7mm;height:7mm;border:.5mm solid #111;border-radius:1mm;vertical-align:middle}
.r{font-size:12.5pt;line-height:2}.r u{height:.9em}.s{display:flex;justify-content:space-between;font-size:12.5pt;padding-top:3.5mm}.z{display:flex;justify-content:space-between;font-size:10pt;color:#333}'''
fill=lambda s:re.sub(r'\[(\d+)\]',lambda m:f'<u style="width:{m[1]}mm"></u>',s)
def page(d):
    rows=''.join(f'<tr><td class="n"{" style=font-size:11pt" if n=="" else ""}>{n or "–"}</td><td><b>{a}</b><span>{fill(b)}</span></td><td class="k"><i></i></td><td class="k"><i></i></td></tr>' for n,(a,b) in [('',PRE)]+list(enumerate(d['s'],1)))
    return f'''<div class="a" style="--c:{d['c']};--l:{1.62 if len(d['s'])<10 else 1.45}"><div class="h"><h1>Checklist {d['t']}</h1><p>{d['u']}</p></div><div class="w">{d['w']}</div>
<div class="d">{fill('<span>วันที่ [38]</span><span>กะ [22]</span><span>เริ่ม [22] น.</span><span>เสร็จ [22] น.</span>')}</div>
<table><colgroup><col style="width:13mm"><col><col style="width:17mm"><col style="width:17mm"></colgroup><tr><th>ขั้น</th><th style="text-align:left">รายการ</th><th style="padding:0">ผ่าน</th><th style="padding:0">ไม่ผ่าน</th></tr>{rows}</table>
<div class="r"><b>ขั้นไหนไม่ผ่าน หยุด แจ้งหัวหน้ากะ</b> &nbsp;หมายเหตุ / ข้อความบนรีเลย์ {fill('<u style="width:58mm"></u><br><u style="width:186mm"></u>')}</div>
<div class="s">{fill('<span>ผู้ปฏิบัติงาน 1 [36]</span><span>ผู้ปฏิบัติงาน 2 [36]</span><span>หัวหน้ากะ [36]</span>')}</div>
<div class="z"><span>SOP ฉบับร่าง แก้ไขครั้งที่ 00 · หน้า {d['pg']} / {d['pg']} หัวข้อ 11</span><span>1 แผ่นต่อ 1 ครั้ง ใช้แล้วเก็บเข้าแฟ้ม</span></div></div>'''
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for k,d in D.items():
            g=await b.new_page(); await g.set_content(f'<!DOCTYPE html><html lang="th"><meta charset="utf-8"><title>Checklist {d["t"]}</title><style>{CSS}</style>{page(d)}'); await g.evaluate('document.fonts.ready')
            m=await g.evaluate("(()=>{const a=document.querySelector('.a');return [a.scrollHeight-a.clientHeight,a.scrollWidth-a.clientWidth,...[...document.querySelectorAll('tr')].map(t=>Math.round(t.offsetHeight/3.78))]})()"); print(k,m); assert m[0]<=1 and m[1]<=1,'ล้นหน้า'
            await g.pdf(path=str(OUT/f'{k}-check.pdf'),prefer_css_page_size=True,print_background=True)
        await b.close()
asyncio.run(main())
