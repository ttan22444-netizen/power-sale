# สร้างหน้าเว็บจาก src.html ตัวเดียว:
#   index.html    = โรงงาน 3 (roster.json)
#   f2/index.html = โรงงาน 2 (f2/roster.json) — เปลี่ยนเฉพาะชื่อ/เป้า/สี/ตาราง DB
# แก้ src.html ครั้งเดียว → ได้ทั้ง 2 เว็บ
import pathlib
d = pathlib.Path(__file__).parent
s = (d/'src.html').read_text(encoding='utf-8')
assert '/*ROSTER*/null' in s

def put(src, roster_path, out_path):
    out_path.parent.mkdir(exist_ok=True)
    out_path.write_text(src.replace('/*ROSTER*/null', roster_path.read_text(encoding='utf-8').strip()), encoding='utf-8')

# ---- F3 (เว็บเดิม) ----
put(s, d/'roster.json', d/'index.html')

# ---- F2 ----
F2 = [  # (หา, แทน, จำนวนที่ต้องเจอ)
    ('const RPT_TITLE="KPPP · รายงานไฟฟ้าผลิต 3", RPT_BG="#1d4ed8"', 'const RPT_TITLE="KSP · รายงานไฟฟ้าผลิต 2", RPT_BG="#047857"', 1),
    ('ขายไฟ F3', 'ขายไฟ F2', None),
    ('ตามตารางกะ F3', 'ตามตารางกะ F2', None),
    ('โรงงาน 3', 'โรงงาน 2', None),
    ('ขายไฟF3_', 'ขายไฟF2_', 1),
    ('เป้า 70 MWh/วัน (3 MWh/ชม.)', 'เป้า 78.24 MWh/วัน (3.26 MWh/ชม.)', 1),
    ('const TARGET_DAY = 70, TARGET_HR = 3,', 'const TARGET_DAY = 78.24, TARGET_HR = 3.26,', 1),
    ('KPI_MW = 2.5;', 'KPI_MW = 0;', 1),
    ('const SEASON_START = "2026-12-08";', 'const SEASON_START = "2026-12-10";', 1),
    ('(เริ่ม 8 ธ.ค. 2026)', '(เริ่ม 10 ธ.ค. 2026)', 1),
    ('const MODE = "photo";', 'const MODE = "meters";', 1),
    ('const TABLE = "power_sale", ATT = "attendance",', 'const TABLE = "power_sale_f2", ATT = "attendance_f2",', 1),
    ('const path=`${row.rec_date}/', 'const path=`f2/${row.rec_date}/', 1),
    ('tinyurl.com/kppp-powersale', 'ttan22444-netizen.github.io/power-sale/f2/', None),
    # สีเขียว แทนน้ำเงิน
    ('#0d2a4a', '#0f3d26', None),   # หัวเว็บ / หัว Report
    ('#0b6bcb', '#15803d', None),   # สีหลัก ปุ่ม
    ('#eef5fd', '#eaf6ee', None),   # พื้นกล่องอ่อน
    ('#0b4a8a', '#14532d', None),   # ตัวอักษรเข้ม
    ('#cfe0f5', '#cdeed8', None),   # แท็บเมนู
    ('#bcd6f2', '#a9dcbe', None),   # ขอบกล่อง info
]
f2 = s
for a, b, n in F2:
    c = f2.count(a)
    assert c and (n is None or c == n), f'F2: "{a}" เจอ {c} ครั้ง'
    f2 = f2.replace(a, b)
assert 'F3' not in f2.replace('/*ROSTER*/null', ''), [l for l in f2.splitlines() if 'F3' in l][:5]
roster2 = d/'f2'/'roster.json'
put(f2, roster2 if roster2.exists() else d/'roster.json', d/'f2'/'index.html')
print('ok', '(F2 ยังใช้ roster ของ F3 ชั่วคราว)' if not roster2.exists() else '')
