-- เว็บขายไฟ โรงงาน 2 — ตารางแยกจาก F3 (โครงสร้างเหมือนกันทุกช่อง)
-- วางใน Supabase > SQL Editor แล้วกด Run (ครั้งเดียว)
create table if not exists public.power_sale_f2 (like public.power_sale including all);
create table if not exists public.attendance_f2 (like public.attendance including all);

-- สิทธิ์: ใครมีลิงค์ อ่าน/เพิ่ม/แก้ไขได้ — ลบไม่ได้
alter table public.power_sale_f2 enable row level security;
create policy "ps2_read"   on public.power_sale_f2 for select to anon using (true);
create policy "ps2_insert" on public.power_sale_f2 for insert to anon with check (true);
create policy "ps2_update" on public.power_sale_f2 for update to anon using (true) with check (true);

alter table public.attendance_f2 enable row level security;
create policy "att2_read"   on public.attendance_f2 for select to anon using (true);
create policy "att2_insert" on public.attendance_f2 for insert to anon with check (true);
create policy "att2_update" on public.attendance_f2 for update to anon using (true) with check (true);

-- รูป F2 เก็บใน bucket เดิม power-sale โฟลเดอร์ f2/ (ใช้สิทธิ์เดิม)

-- (11 ธ.ค. 2026) F2 กรอกมิเตอร์ 4 ตัว ทุก 1 ชม. — meter_kwh = 52G − IDF − Refine − ACB5N (สุทธิสะสม)
alter table public.power_sale_f2 add column if not exists m_52g numeric, add column if not exists m_idf numeric,
  add column if not exists m_ref numeric, add column if not exists m_acb numeric;

-- (11 ธ.ค. 2026) ยอดยกมา F2 — วันที่ไม่มีเลขมิเตอร์ (ยอดรวม kWh ต่อวัน)
create table if not exists public.power_sale_f2_manual (
  id bigint generated always as identity primary key, day date not null unique, kwh numeric not null,
  hrs numeric not null default 24, note text, created_at timestamptz not null default now(), updated_at timestamptz not null default now());
alter table public.power_sale_f2_manual enable row level security;
create policy "psm2_read" on public.power_sale_f2_manual for select to anon using (true);
create policy "psm2_insert" on public.power_sale_f2_manual for insert to anon with check (true);
create policy "psm2_update" on public.power_sale_f2_manual for update to anon using (true) with check (true);

-- (16 ธ.ค. 2026) F2 ค่าหน้าเครื่อง ทุกรอบ 1 ชม.: รอบลูกหีบ, ไอดี (°C, kg/cm²), ไอเสีย (kg/cm²), Gen2 ขดลวด (°C)
alter table public.power_sale_f2 add column if not exists mill_rpm numeric, add column if not exists st_in_temp numeric,
  add column if not exists st_in_press numeric, add column if not exists st_ex_press numeric, add column if not exists gen_temp numeric;
