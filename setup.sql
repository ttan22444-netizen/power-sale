-- วางใน Supabase > SQL Editor แล้วกด Run (ครั้งเดียว)

-- 1) ตารางข้อมูลขายไฟ
create table if not exists public.power_sale (
  id          bigint generated always as identity primary key,
  rec_date    date        not null,
  rec_time    text        not null,          -- 00:00, 02:00, ... 22:00
  shift       text,
  meter_kwh   numeric     not null,          -- ค่าอ่านมิเตอร์ kWh
  images      jsonb       not null default '[]'::jsonb,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  unique (rec_date, rec_time)
);

-- 2) สิทธิ์: ใครมีลิงค์ อ่าน/เพิ่ม/แก้ไขได้ — ลบไม่ได้ (ไม่มี policy delete)
alter table public.power_sale enable row level security;
create policy "ps_read"   on public.power_sale for select to anon using (true);
create policy "ps_insert" on public.power_sale for insert to anon with check (true);
create policy "ps_update" on public.power_sale for update to anon using (true) with check (true);

-- 3) ที่เก็บรูป (public bucket) — อัปโหลด/ดูได้ ลบไม่ได้
insert into storage.buckets (id, name, public) values ('power-sale', 'power-sale', true)
on conflict (id) do nothing;
create policy "ps_img_read"   on storage.objects for select to anon using (bucket_id = 'power-sale');
create policy "ps_img_upload" on storage.objects for insert to anon with check (bucket_id = 'power-sale');

-- 4) ตารางเช็คชื่อเริ่มกะ (เพิ่ม 10 ธ.ค. 2026) — อ่าน/เพิ่ม/แก้ไขได้ ลบไม่ได้
create table if not exists public.attendance (
  id          bigint generated always as identity primary key,
  att_date    date        not null,
  shift_start text        not null,          -- 07:00 / 15:00 / 19:00 / 23:00
  emp_id      text        not null,
  emp_name    text,
  status      text        not null,          -- มา / สาย / ลา / ขาด
  note        text,
  checked_by  text,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  unique (att_date, shift_start, emp_id)
);
alter table public.attendance enable row level security;
create policy "att_read"   on public.attendance for select to anon using (true);
create policy "att_insert" on public.attendance for insert to anon with check (true);
create policy "att_update" on public.attendance for update to anon using (true) with check (true);

-- 5) F3: STG1/STG2 (EP imp kWh จากจอ Generator) + รอบลูกหีบ (เพิ่ม 13 ธ.ค. 2026)
alter table public.power_sale add column if not exists stg1_kwh numeric;
alter table public.power_sale add column if not exists stg2_kwh numeric;
alter table public.power_sale add column if not exists mill_rpm numeric;
-- 6) F3: STG เปลี่ยนเป็น kW ปัจจุบัน (GE01 P / GE02 P จากจอ Power Management) — 13 ธ.ค. 2026
alter table public.power_sale add column if not exists stg1_kw numeric;
alter table public.power_sale add column if not exists stg2_kw numeric;
-- 7) F3: PRDS No.1/2/4 = Flow T/h, No.3 = % เปิดวาล์ว (ไม่มีตัววัด Flow) — 24 ธ.ค. 2026
alter table public.power_sale add column if not exists prds1_th numeric, add column if not exists prds2_th numeric,
  add column if not exists prds3_pct numeric, add column if not exists prds4_th numeric;
