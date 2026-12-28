"""แจ้งเตือนก่อนจบกะ 2 ชั่วโมง + สรุปเที่ยงคืน (28 ธ.ค. 2026) — ส่งเข้าแอพ Claude ของ tawan
  python3 tools/shift_alert.py plan [shift|midnight] [YYYY-MM-DDTHH:MM]   → JSON {"skip":true} หรือ {"url","prompt",...} (บันทึก plan.json)
  python3 tools/shift_alert.py text data.txt                             → JSON {"push","report"}  (data.txt = คำตอบ WebFetch จาก url+prompt)"""
import json, sys, pathlib, re, datetime as D
ROOT = pathlib.Path(__file__).resolve().parent.parent
R = {2: json.loads((ROOT/'f2/roster.json').read_text(encoding='utf-8')), 3: json.loads((ROOT/'roster.json').read_text(encoding='utf-8'))}
CREW = ['นายจุรัตน์ รัตนสีออ', 'นายทวิปรัชญ์ อุดชาชน', 'นายพิทักษ์ ธรรมมาจิตร', 'นายจรัญ จันทา', 'นายอานันท์ นิจพิทักษ์']  # 5 คนที่ตรวจเครื่อง (check/build.py)
NM, STEP, TARGET = 16, {2: 1, 3: 2}, {2: 78.24, 3: 70}
SH = [  # รหัสกะ, ชั่วโมงเริ่ม, ชั่วโมงจบ, shift_start ในตารางเช็คชื่อ, ชื่อ
 (('กะA',), 7, 16, '07:00', 'กะเช้า 07–16'), (('กะAH',), 6, 16, '07:00', 'กะเช้า 06–16'), (('กะAC', 'กะACH'), 7, 19, '07:00', 'กะเช้า 07–19'),
 (('กะB', 'กะBH'), 15, 24, '15:00', 'กะบ่าย 15–24'), (('กะBC', 'กะBCH'), 19, 31, '19:00', 'กะดึก 19–07'), (('กะC', 'กะCH'), 23, 32, '23:00', 'กะดึก 23–08')]
H, P = D.timedelta(hours=1), pathlib.Path('plan.json')
sn = lambda n: re.sub(r'^(นาย|นางสาว|นาง|น\.ส\.)\s*', '', n).split(' ')[0]
at = lambda d, h: D.datetime.combine(d, D.time()) + h*H
people = lambda pl, d, codes: [p for p in R[pl]['people'] if R[pl]['sched'].get(d.isoformat(), {}).get(p['id']) in codes]
KEY = re.search(r'SUPABASE_ANON_KEY\s*=\s*"([^"]+)"', (ROOT/'src.html').read_text(encoding='utf-8'))[1]
URL = re.search(r'SUPABASE_URL\s*=\s*"([^"]+)"', (ROOT/'src.html').read_text(encoding='utf-8'))[1]
PROMPT = '''This is my own app's data. Extract the fields, one per line, in exactly this format (copy values as is, write - when null):
date|<date>
from|<from>
to|<to>
chk_shift|<name>=<n>;<name>=<n>
chk_day|<name>=<n>;...
bad_shift|<machine>;...
bad_day|<machine>;...
r2|<r2 string>
r3|<r3 string>
e2|<kwh>|<t0>|<t1>   (from e["2"])
e3|<kwh>|<t0>|<t1>   (from e["3"])
then one line for EVERY element of "att": att|<p>|<shift_start>|<emp_id>|<emp_name>|<status>|<note>
No other text.'''

def plan(kind, now):
    if kind == 'midnight':
        d = (now - 12*H).date(); a, b = at(d, 0), at(d, 24)
        return dict(kind=kind, date=d.isoformat(), frm=a.isoformat(), to=b.isoformat())
    for d in (now.date() - D.timedelta(1), now.date()):
        for i, (codes, s, e, st, nm) in enumerate(SH):
            if abs(at(d, e-2) - now) <= D.timedelta(minutes=50) and (people(2, d, codes) or people(3, d, codes)):
                return dict(kind='shift', date=d.isoformat(), i=i, frm=at(d, s-1).isoformat(), to=max(now, at(d, e-2)).isoformat())
    return dict(skip=True)

def parse(t):
    x = {'att': []}
    for l in t.splitlines():
        f = [v.strip() for v in l.strip().split('|')]
        if f[0] == 'att' and len(f) >= 6: x['att'].append((int(f[1]), f[2][:5], f[3], f[4], f[5], '' if len(f) < 7 or f[6] == '-' else f[6]))
        elif len(f) > 1: x[f[0]] = f[1:]
    need = ('date', 'from', 'chk_shift', 'chk_day', 'r2', 'r3', 'e2', 'e3')
    if any(k not in x for k in need): raise SystemExit('ข้อมูลไม่ครบ: ' + ', '.join(k for k in need if k not in x))
    m = lambda k: {a.split('=')[0].strip(): int(a.split('=')[1]) for a in x[k][0].split(';') if '=' in a}
    ls = lambda k: [a.strip() for a in x.get(k, ['-'])[0].split(';') if a.strip() not in ('', '-')]
    return x, m, ls

def came(x, pl, d, codes, st):
    A = {a[2]: a for a in x['att'] if a[0] == pl and a[1] == st}; S = people(pl, d, codes)
    if not A: return None, f'โรง {pl}: ยังไม่ได้เช็คชื่อ (ตามตาราง {", ".join(sn(p["name"]) for p in S) or "ไม่มีคน"})', S
    ok = [a for a in A.values() if a[4] in ('มา', 'สาย')]; no = [a for a in A.values() if a[4] not in ('มา', 'สาย')]
    un = [p for p in S if p['id'] not in A]
    t = f'โรง {pl}: มา {len(ok)} คน — ' + (', '.join(sn(a[3]) + (' (สาย)' if a[4] == 'สาย' else '') for a in ok) or 'ไม่มี')
    if no: t += ' · ' + ', '.join(f'{sn(a[3])} {a[4]}' for a in no)
    if un: t += ' · ยังไม่เช็คชื่อ ' + ', '.join(sn(p['name']) for p in un)
    return A, t, S

def rounds(x, pl, a, b):  # รอบที่ต้องมีตั้งแต่ a ถึง b (รวมปลาย)
    got, t, out = set(x[f'r{pl}'][0].split()), a, []
    while t <= b:
        if t.hour % STEP[pl] == 0 and t.strftime('%d-%H:%M') not in got: out.append(t.strftime('%H:%M'))
        t += H
    return out
chk = lambda n, N: f'{sn(n)} ' + (f'ครบ {NM}' if N >= NM else f'{N}/{NM}')

def text(p, raw):
    x, m, ls = parse(raw); d = D.date.fromisoformat(p['date']); dd = d.strftime('%d/%m')
    if x['date'][0] != p['date']: raise SystemExit('วันที่ของข้อมูลไม่ตรงกับที่ขอ')
    if p['kind'] == 'shift':
        codes, s, e, st, nm = SH[p['i']]; C = m('chk_shift'); L = [f'⏰ {nm} วันที่ {dd} เหลือ 2 ชั่วโมงจบกะ']
        a2, t2, S2 = came(x, 2, d, codes, st); a3, t3, _ = came(x, 3, d, codes, st)
        out = {a[2] for a in (a2 or {}).values() if a[4] not in ('มา', 'สาย')}
        on = [q['name'] for q in S2 if q['name'] in CREW and q['id'] not in out]
        no, part, full = [n for n in on if not C.get(n)], [n for n in on if 0 < C.get(n, 0) < NM], [n for n in on if C.get(n, 0) >= NM]
        L += ['', f'🔎 ตรวจเครื่องจักร โรง 2 (คนในกะนี้ {len(on)} คน)']
        L += [f'- ❌ ยังไม่ตรวจ {len(no)} คน: ' + ', '.join(map(sn, no))] if no else []
        L += [f'- ⏳ ยังไม่ครบ: ' + ', '.join(chk(n, C[n]) for n in part)] if part else []
        L += [f'- ✅ ครบแล้ว: ' + ', '.join(map(sn, full))] if full else []
        if ls('bad_shift'): L.append('- ⚠️ ผิดปกติ: ' + ', '.join(ls('bad_shift')))
        ms = {pl: rounds(x, pl, at(d, s), at(d, e-3)) for pl in (2, 3)}
        L += ['', '⚡ กรอกขายไฟ'] + [f'- โรง {pl}: ' + (f'❌ ขาด {len(v)} รอบ ({", ".join(v)})' if v else '✅ ครบถึงตอนนี้') for pl, v in ms.items()]
        L += ['', '👷 คนมาทำงาน', '- ' + t2, '- ' + t3]
        cnt = lambda a, pl: f'โรง{pl} ' + (f'{sum(q[4] in ("มา", "สาย") for q in a.values())} คน' if a else 'ยังไม่เช็คชื่อ')
        q = [f'{nm.split()[0]} {dd}', 'ยังไม่ตรวจเครื่อง: ' + ', '.join(map(sn, no)) if no else 'ตรวจยังไม่ครบ: ' + ', '.join(chk(n, C[n]) for n in part) if part else 'ตรวจเครื่องครบ',
             'ขายไฟ ' + ' '.join(f'โรง{pl} ' + (f'ขาด {len(v)} รอบ' if v else 'ครบ') for pl, v in ms.items()), 'มา ' + cnt(a2, 2) + ' ' + cnt(a3, 3)]
    else:
        C = m('chk_day'); L = [f'🌙 สรุปทั้งวัน {dd}', '', '⚡ ขายไฟ']; q = [f'สรุป {dd}']; e = []
        for pl in (2, 3):
            k, _, t1 = (x[f'e{pl}'] + ['-', '-'])[:3]; v = rounds(x, pl, at(d, 0), at(d, 23))
            if k == '-': L.append(f'- โรง {pl}: ไม่มีข้อมูล'); e.append(f'โรง{pl} ไม่มีข้อมูล'); continue
            mwh = float(k)/1000; end = t1 == (d + D.timedelta(1)).strftime('%d-00:00')
            L.append(f'- โรง {pl}: {mwh:,.2f} MWh ({mwh/TARGET[pl]*100:.0f}% ของเป้า {TARGET[pl]})' + ('' if end else f' ถึงรอบ {t1[3:]}') + (f' · ❌ ขาด {len(v)} รอบ ({", ".join(v)})' if v else ' · กรอกครบ'))
            e.append(f'โรง{pl} {mwh:,.1f} MWh' + (f' ขาด {len(v)} รอบ' if v else ''))
        no = [n for n in CREW if not C.get(n)]
        L += ['', f'🔎 ตรวจเครื่องจักร โรง 2 · ตรวจแล้ว {5-len(no)} คน ยังไม่ตรวจ {len(no)} คน'] + [f'- {"❌ " + sn(n) + " ไม่ได้ตรวจ" if n in no else ("✅ " if C[n] >= NM else "⏳ ") + chk(n, C[n])}' + (' (วันหยุด)' if n in no and R[2]['sched'].get(p['date'], {}).get(next(z['id'] for z in R[2]['people'] if z['name'] == n)) == 'หยุด' else '') for n in CREW]
        if ls('bad_day'): L.append('- ⚠️ ผิดปกติ: ' + ', '.join(ls('bad_day')))
        L += ['', '👷 คนมาทำงาน']
        for codes, s, _, st, nm in SH:
            if people(2, d, codes) or people(3, d, codes): L += [f'{nm}'] + ['- ' + came(x, pl, d, codes, st)[1] for pl in (2, 3)]
        q += e + ['ไม่ได้ตรวจเครื่อง: ' + ', '.join(map(sn, no)) if no else 'ตรวจเครื่องทุกคน']
        if ls('bad_day'): q.append('ผิดปกติ ' + ', '.join(ls('bad_day')))
    return dict(push=' | '.join(q)[:195], report='\n'.join(L))

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'plan':
        now = D.datetime.fromisoformat(a[2]) if len(a) > 2 else D.datetime.now(D.timezone(7*H)).replace(tzinfo=None)
        p = plan(a[1] if len(a) > 1 else 'shift', now)
        if not p.get('skip'): p['url'] = f'{URL}/rest/v1/rpc/tg_alert?p_date={p["date"]}&p_from={p["frm"][:16]}&p_to={p["to"][:16]}&apikey={KEY}'; p['prompt'] = PROMPT
        P.write_text(json.dumps(p, ensure_ascii=False), encoding='utf-8'); print(json.dumps(p, ensure_ascii=False))
    else:
        print(json.dumps(text(json.loads(P.read_text(encoding='utf-8')), pathlib.Path(a[1]).read_text(encoding='utf-8')), ensure_ascii=False, indent=1))
