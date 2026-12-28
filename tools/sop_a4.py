# สร้างแผ่นติดหน้าตู้ A4 (check/sop/off-a4.pdf, on-a4.pdf)  ใช้: python3 tools/sop_a4.py <โฟลเดอร์ฟอนต์ @fontsource/sarabun/files>
# เนื้อหาต้องตรงกับ SOP ฉบับเต็ม (check/sop/index.html และ PDF) แก้ที่นั่นแล้วต้องแก้ที่นี่ด้วย
import asyncio, base64, io, pathlib, sys, qrcode, qrcode.image.svg
from playwright.async_api import async_playwright
FD=pathlib.Path(sys.argv[1]); OUT=pathlib.Path(__file__).parent.parent/'check/sop'
URL='https://ttan22444-netizen.github.io/power-sale/check/sop/#'
D={
'off':dict(c='#c8161d',t='เอาไฟโรงงาน 3 มาจ่ายโรงงาน 2',u='ใช้เมื่อโรงงาน 2 ไม่มีไฟเลย และ Gen ยังไม่จ่ายไฟ เท่านั้น',
 w='ไม่แน่ใจว่าบัสดับจริง ให้ถือว่ามีไฟ ห้ามสับ และแจ้งหัวหน้ากะ',w2='ถ้า Gen จ่ายไฟอยู่ ห้ามใช้แผ่นนี้ ต้องขนาน (แผ่นสีเขียว)',
 s=[('ยืนยันบัสโรงงาน 2 ดับจริง','Sync TG1N, TG2N เปิดทั้งคู่ · ไม่มีแหล่งจ่ายอื่นเข้าบัส<br>ห้องควบคุมยืนยันว่าไม่มีแรงดัน · ปลดโหลดโรงงาน 2 แล้ว<br>เบรกเกอร์ 6.6 และ 3.3 kV: ไฟ OPEN ติด','ห้องควบคุม'),
 ('เช็กแรงดัน 6.6 kV','ไฟ R S T ครบ 3 ดวง · Vavg <b>6,270–6,930 V</b> · ไฟ VCB SERVICE POS. ติด','ตู้ 6.6 kV'),
 ('เคลียร์ Alarm ทั้ง 2 ตู้','TRIP, LOCKOUT, EXTERNAL FAULT, EXTERNAL ALARM ดับหมด<br>ถ้าติด: จดข้อความ แจ้งวิศวกร รออนุญาตก่อน Reset','ทั้ง 2 ตู้'),
 ('สับ 6.6 kV','แจ้งโรงงาน 3 และห้องควบคุม รอคำยืนยัน<br>บิด <b>LOC</b> → ดึงคัน บิด <b>ON</b> → ไฟ CLOSE ติด','ตู้ 6.6 kV'),
 ('เช็กไฟถึงตู้ 3.3 kV','ไฟ R S T ครบ · Vavg <b>3,135–3,465 V</b> · ไม่มี Alarm ใหม่<br>หม้อแปลงไม่มีเสียงดัง กลิ่นไหม้ หรือควัน','ตู้ 3.3 kV'),
 ('ยืนยันบัสดับอีกครั้ง','Sync TG1N, TG2N ยังเปิดทั้งคู่ · ห้องควบคุมยืนยันไม่มีแรงดัน<br>มิเตอร์หน้าตู้ 3.3 kV ใช้ยืนยันว่าบัสดับ<b>ไม่ได้</b>','ห้องควบคุม'),
 ('สับ 3.3 kV','หัวหน้ากะอนุญาต · บิด <b>LOC</b> → ดึงคัน บิด <b>ON</b> → ไฟ CLOSE ติด','ตู้ 3.3 kV'),
 ('รับโหลดทีละตัว','รอกระแสนิ่งก่อนเพิ่มตัวต่อไป · ไม่เกิน <b>700 A</b> ที่ 3.3 kV · แจ้งโรงงาน 3','โหลด<br>โรงงาน 2')],
 b=['สับแล้วทริป: <b>ห้ามสับซ้ำ</b> จดข้อความบนรีเลย์ แจ้งวิศวกร','Gen เริ่มจ่ายไฟระหว่างทำ: <b>หยุดทันที ห้ามสับ 3.3 kV</b>','เสียงดัง กลิ่นไหม้ ควัน: ถอยออก แจ้งโรงงาน 3 ตัดไฟ','หลังไฟเข้าแล้ว จะเอา Gen เข้าบัส <b>ต้องขนานทุกครั้ง</b>']),
'on':dict(c='#17733c',t='ขนานไฟโรงงาน 3 ช่วยโรงงาน 2',u='ใช้เมื่อ TG1N จ่ายไฟให้โรงงาน 2 อยู่เครื่องเดียว เท่านั้น',
 w='ห้ามสับ 3.3 kV เอง ทั้งที่หน้าตู้และโต๊ะขาว ให้ AUTO SYNC. สับเท่านั้น',w2='ถ้าโรงงาน 2 ไม่มีไฟเลย ห้ามใช้แผ่นนี้ ให้ใช้แผ่นสีแดง',
 s=[('ยืนยัน TG1N จ่ายเครื่องเดียว','จอ HMI: 52G1 สีแดง, 52G2 สีฟ้า · V, Hz นิ่ง · 6.6 และ 3.3 kV เปิดอยู่','โต๊ะขาว'),
 ('เช็กแรงดัน 6.6 kV','ไฟ R S T ครบ · Vavg <b>6,270–6,930 V</b> · ไฟ VCB SERVICE POS. ติด','ตู้ 6.6 kV'),
 ('เคลียร์ Alarm ทั้ง 2 ตู้','TRIP, LOCKOUT, EXTERNAL FAULT, EXTERNAL ALARM ดับหมด<br>ถ้าติด: จดข้อความ แจ้งวิศวกร รออนุญาตก่อน Reset','ทั้ง 2 ตู้'),
 ('สับ 6.6 kV รอไว้','แจ้งโรงงาน 3 และห้องควบคุม · บิด <b>LOC</b> → ดึงคัน บิด <b>ON</b> → ไฟ CLOSE ติด','ตู้ 6.6 kV'),
 ('เช็กไฟถึงตู้ 3.3 kV','ไฟ R S T ครบ · Vavg <b>3,135–3,465 V</b> · หม้อแปลงปกติ · แล้วบิดสวิตช์ไป <b>REM</b>','ตู้ 3.3 kV'),
 ('SPEED DROOP ไปที่ 30','หมุนช้าๆ ดูรอบกับ Hz · ยังไม่ถึง 30 ห้ามเริ่มขนาน','Governor TG1N'),
 ('MANUAL ปรับ V และ Hz','ไฟ FAULT ดับทั้ง 2 ดวง · SYNC. SELECT <b>3.3kV</b> · SYNC. MODE <b>MANUAL</b><br>ปรับสวิตช์ GEN 1 ให้ค่า GEN SIDE ใกล้ BUS SIDE','โต๊ะขาว'),
 ('AUTO กด ON รอ Sync','หัวหน้ากะอนุญาต · MODE <b>AUTO</b> · กด <b>ON</b> 1 ที รอไฟ CLOSE 3.3 kV ติด','โต๊ะขาว'),
 ('ดึงโหลดจากโรงงาน 3','FREQ./MW ADJUST ของ GEN 1 ไป <b>DEC.</b> ทีละนิด<br>Low Side ไม่เกิน <b>700 A</b> · อย่าลดจน kW ของ TG1N ใกล้ 0','โต๊ะขาว'),
 ('คืนโหลดให้ TG1N','แจ้งโรงงาน 3 · บิดไป <b>INC.</b> ทีละนิด จน Bustie 3.3kV ใกล้ 0 kW','โต๊ะขาว'),
 ('OPEN 6.6 kV แล้ว OPEN 3.3 kV','คันขวาก่อน แล้วคันซ้าย<b>ต่อทันที</b> · ไฟ OPEN ติดทั้งคู่ · แจ้งโรงงาน 3','โต๊ะขาว'),
 ('SPEED DROOP กลับไปที่ 0','ทำหลัง OPEN ครบ 2 ตัวเท่านั้น · แล้วปรับกลับมา <b>50 Hz</b>','Governor TG1N')],
 b=['ไม่ Sync: <b>ห้ามบิดคันสับเอง</b> กลับไป MANUAL ปรับใหม่ หรือแจ้งวิศวกร','ทริป: <b>ห้ามสับหรือขนานซ้ำ</b> จดข้อความบนรีเลย์ แจ้งวิศวกร','เกิน 700 A หรือ TG1N ทริป: ลดโหลดโรงงาน 2 ทันที แจ้งหัวหน้ากะ','เสียงดัง กลิ่นไหม้ ควัน: ถอยออก แจ้งโรงงาน 3 ตัดไฟ'])}
fs=''.join("@font-face{font-family:S;font-weight:%d;src:url(data:font/woff2;base64,%s);unicode-range:%s}"%(w,base64.b64encode((FD/f'sarabun-{x}-{w}-normal.woff2').read_bytes()).decode(),u) for w in(400,700) for x,u in(('thai','U+0E00-0E7F,U+200C-200D,U+25CC'),('latin','U+0000-00FF,U+2000-206F')))
CSS=fs+'''@page{size:A4;margin:0}*{box-sizing:border-box;margin:0}body{font-family:S,"DejaVu Sans";color:#111;-webkit-print-color-adjust:exact}
.a{width:210mm;height:296.8mm;padding:7mm 9mm 6mm;display:flex;flex-direction:column;gap:2mm;overflow:hidden}
.h{background:var(--c);color:#fff;border-radius:3mm;padding:1.6mm 5mm 2.6mm}.h small{font-size:11pt}.h h1{font-size:30pt;line-height:1.22}.h p{font-size:16.5pt;font-weight:700;line-height:1.3}
.w{border:1mm solid #111;background:#ffe24a;border-radius:2.5mm;padding:1.2mm 4mm;font-weight:700;line-height:1.32}.w b{display:block;font-size:17pt}.w span{font-size:13.5pt}
.p{font-size:12.5pt;line-height:1.35}
ol{list-style:none;padding:0;flex:1;display:flex;flex-direction:column;border:.5mm solid #111;border-radius:2.5mm;overflow:hidden}
li{flex:1;display:grid;grid-template-columns:13mm 1fr 27mm;align-items:center;border-bottom:.3mm solid #777}li:last-child{border:0}
li>i{align-self:stretch;display:grid;place-items:center;background:var(--c);color:#fff;font:700 22pt S}
li>div{padding:.3mm 2.5mm}li h2{font-size:var(--h);line-height:1.18}li p{font-size:var(--p);line-height:1.24}
li>em{font-style:normal;font-weight:700;font-size:12pt;text-align:center;align-self:stretch;display:grid;place-items:center;background:#eceff1;border-left:.3mm solid #777;padding:0 1mm;line-height:1.2}
.f{display:grid;grid-template-columns:1fr 27mm;gap:4mm;border:.7mm solid var(--c);border-radius:2.5mm;padding:1.6mm 3mm 1mm 4mm}.f h3{color:var(--c);font-size:14pt;line-height:1.25}.f ul{padding:0;font-size:12pt;line-height:1.3}
.q{text-align:center;font-size:9pt;line-height:1.2}.q svg{width:21mm;height:21mm;display:block;margin:auto}
.t{display:flex;justify-content:space-between;font-size:12.5pt}.z{display:flex;justify-content:space-between;font-size:10pt;color:#333}'''
def qr(k):
    b=io.BytesIO(); qrcode.make(URL+k,image_factory=qrcode.image.svg.SvgPathImage,border=1).save(b); return b.getvalue().decode().split('?>',1)[1]
def page(k,d):
    big=len(d['s'])<10
    return f'''<div class="a" style="--c:{d['c']};--h:{'19pt' if big else '15pt'};--p:{'14pt' if big else '12pt'}"><div class="h"><h1>{d['t']}</h1><p>{d['u']}</p></div>
<div class="w"><b>{d['w']}</b><span>{d['w2']}</span></div>
<div class="p"><b>ก่อนเริ่ม:</b> ผ่านอบรมแรงสูง · 2 คนขึ้นไป · สวม PPE · ปิดประตูตู้ · ไม่มีคนทำงานหรือป้าย LOTO ค้าง</div>
<ol>{''.join(f'<li><i>{i}</i><div><h2>{a}</h2><p>{b}</p></div><em>{c}</em></li>' for i,(a,b,c) in enumerate(d['s'],1))}</ol>
<div class="f"><div><h3>ขั้นไหนไม่ผ่าน หยุด แจ้งหัวหน้ากะ</h3><ul>{''.join(f'<li2>{x}</li2>' for x in d['b']).replace('<li2>','<div>• ').replace('</li2>','</div>')}</ul></div><div class="q">{qr(k)}สแกนดู SOP เต็ม</div></div>
<div class="t"><span>โทร หัวหน้ากะ ........................</span><span>โรงงาน 3 ........................</span><span>วิศวกร ........................</span></div>
<div class="z"><span>SOP หน้าตู้ · ฉบับร่าง แก้ไขครั้งที่ 00 ยังไม่ผ่านการอนุมัติ</span><span>ผู้อนุมัติ .............................. วันที่ ....../....../......</span></div></div>'''
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for k,d in D.items():
            g=await b.new_page(); await g.set_content(f'<!DOCTYPE html><html lang="th"><meta charset="utf-8"><title>{d["t"]}</title><style>{CSS}</style>{page(k,d)}'); await g.evaluate('document.fonts.ready')
            print(k,await g.evaluate("(()=>{const o=[...document.querySelectorAll('.a,li>div,li>em,ol')].filter(e=>e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1).length;return [o,document.querySelector('.a').scrollHeight,document.querySelector('.a').clientHeight,...[...document.querySelectorAll('li')].map(l=>Math.round(l.clientHeight-l.children[1].offsetHeight))]})()"))
            assert not await g.evaluate("document.querySelector('ol').scrollHeight>document.querySelector('ol').clientHeight+1"),'ล้นหน้า'
            await g.pdf(path=str(OUT/f'{k}-a4.pdf'),prefer_css_page_size=True,print_background=True)
        await b.close()
asyncio.run(main())
