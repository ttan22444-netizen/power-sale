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
-- 7) F3: PRDS No.1/2/4 = Flow t/h, No.3 = % เปิดวาล์ว (ไม่มีตัววัด Flow) — 24 ธ.ค. 2026
alter table public.power_sale add column if not exists prds1_th numeric, add column if not exists prds2_th numeric,
  add column if not exists prds3_pct numeric, add column if not exists prds4_th numeric;

-- (28 ธ.ค. 2026) รหัสจริงของ น.ส. อริยา
update public.attendance set emp_id='2203567' where emp_id='T-ARIYA';
-- (28 ธ.ค. 2026) ข้อมูลรวมครั้งเดียวสำหรับแจ้งเตือนก่อนจบกะ / สรุปเที่ยงคืน (tools/shift_alert.py) — อ่านอย่างเดียว เวลาเป็นเวลาไทย
create or replace function public.tg_alert(p_date date, p_from timestamp, p_to timestamp) returns json language sql stable security invoker set search_path = public as $$
with c as (select check_date, machine_id, machine_name, checked_by, bad_count>0 as bad, updated_at at time zone 'Asia/Bangkok' as t from machine_check
           union all select check_date, machine_id, machine_name, checked_by, bad, updated_at at time zone 'Asia/Bangkok' from machine_quick),
 r as (select 2 as p, (rec_date::text||' '||rec_time::text)::timestamp as t, meter_kwh from power_sale_f2 where rec_date between p_date and p_date+1
       union all select 3, (rec_date::text||' '||rec_time::text)::timestamp, meter_kwh from power_sale where rec_date between p_date and p_date+1),
 a as (select 2 as p, shift_start, emp_id, emp_name, status, note from attendance_f2 where att_date=p_date
       union all select 3, shift_start, emp_id, emp_name, status, note from attendance where att_date=p_date)
select json_build_object(
 'date', p_date, 'from', p_from, 'to', p_to,
 'chk_shift', (select json_object_agg(checked_by,n) from (select checked_by, count(distinct machine_id) n from c where t between p_from and p_to group by 1) x),
 'chk_day', (select json_object_agg(checked_by,n) from (select checked_by, count(distinct machine_id) n from c where check_date=p_date group by 1) x),
 'bad_shift', (select json_agg(distinct machine_name) from c where bad and t between p_from and p_to),
 'bad_day', (select json_agg(distinct machine_name) from c where bad and check_date=p_date),
 'r2', (select string_agg(distinct to_char(t,'DD-HH24:MI'),' ') from r where p=2 and t between p_from and p_to),
 'r3', (select string_agg(distinct to_char(t,'DD-HH24:MI'),' ') from r where p=3 and t between p_from and p_to),
 'e', (select json_object_agg(p, json_build_object('kwh',k,'t0',t0,'t1',t1)) from (select p, to_char(min(t),'DD-HH24:MI') t0, to_char(max(t),'DD-HH24:MI') t1,
        (array_agg(meter_kwh order by t desc))[1]-(array_agg(meter_kwh order by t))[1] k from r where t between p_date and p_date+1 group by p) y),
 'att', (select json_agg(json_build_array(p,shift_start,emp_id,emp_name,status,note) order by p,shift_start,emp_id) from a)) $$;
grant execute on function public.tg_alert(date,timestamp,timestamp) to anon;
