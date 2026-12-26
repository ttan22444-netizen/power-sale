# สร้าง check/index.html จาก check/src.html + machines.json + รายชื่อโรง 2 (../f2/roster.json)
import json, pathlib, re
d=pathlib.Path(__file__).parent
s=(d/'src.html').read_text(encoding='utf-8'); m=json.loads((d/'machines.json').read_text(encoding='utf-8'))
R=json.loads((d/'../f2/roster.json').read_text(encoding='utf-8'))['people']; p=[x['name'] for x in R]
# ผู้รับผิดชอบ (26 ธ.ค. 2026): หัวหน้ากะ + คนร่วม — เครื่องของใครดู owner ใน machines.json
h=[['นายจุรัตน์ รัตนสีออ','นายทวิปรัชญ์ อุดชาชน'],['นายพิทักษ์ ธรรมมาจิตร'],['นายจรัญ จันทา','นายอานันท์ นิจพิทักษ์']]
assert all(n in p for t in h for n in t) and all(any(x['owner']==t[0] for t in h) for x in m)
main=(d/'../src.html').read_text(encoding='utf-8')
url=re.search(r'SUPABASE_URL\s*=\s*"([^"]+)"',main)[1]; key=re.search(r'SUPABASE_ANON_KEY\s*=\s*"([^"]+)"',main)[1]
for a,b in (('/*M*/[]',json.dumps(m,ensure_ascii=False)),('/*P*/[]',json.dumps(p,ensure_ascii=False)),('/*H*/[]',json.dumps(h,ensure_ascii=False)),('__URL__',url),('__KEY__',key)):
    assert s.count(a)==1,a; s=s.replace(a,b)
(d/'index.html').write_text(s,encoding='utf-8'); print('ok',len(m),'เครื่อง',len(p),'คน')
