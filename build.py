# สร้าง index.html จาก src.html + roster.json (ตารางกะ F3)
import pathlib
d = pathlib.Path(__file__).parent
s = (d/'src.html').read_text(encoding='utf-8')
assert '/*ROSTER*/null' in s
(d/'index.html').write_text(s.replace('/*ROSTER*/null', (d/'roster.json').read_text(encoding='utf-8').strip()), encoding='utf-8')
print('ok')
