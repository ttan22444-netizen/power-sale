-- เว็บตรวจเครื่องจักรประจำวัน โรง 2 (26 ธ.ค. 2026) — 1 เครื่อง 1 แถวต่อวัน
create table if not exists public.machine_check (
  id bigint generated always as identity primary key,
  check_date date not null, machine_id text not null, machine_name text,
  state text not null, items jsonb not null default '{}'::jsonb, vals jsonb not null default '{}'::jsonb,
  bad_count int not null default 0, note text, images jsonb not null default '[]'::jsonb, checked_by text not null,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
  unique (check_date, machine_id));
-- ใครมีลิงก์ อ่าน/เพิ่ม/แก้ไขได้ — ลบไม่ได้ · รูปใช้ bucket power-sale โฟลเดอร์ check/
alter table public.machine_check enable row level security;
create policy "mc_read" on public.machine_check for select to anon using (true);
create policy "mc_insert" on public.machine_check for insert to anon with check (true);
create policy "mc_update" on public.machine_check for update to anon using (true) with check (true);
-- (26 ธ.ค. 2026) แบ่งผู้รับผิดชอบเครื่อง — owner ใน machine_check = ผู้รับผิดชอบ ณ วันที่บันทึก
create table if not exists public.machine_owner (machine_id text primary key, owner text not null, updated_at timestamptz not null default now());
alter table public.machine_owner enable row level security;
create policy "mo_read" on public.machine_owner for select to anon using (true);
create policy "mo_insert" on public.machine_owner for insert to anon with check (true);
create policy "mo_update" on public.machine_owner for update to anon using (true) with check (true);
alter table public.machine_check add column if not exists owner text;
-- (28 ธ.ค. 2026) ตรวจแบบสั้น: 5 คนตรวจเครื่องที่ไม่ใช่เครื่องหลักของตัวเอง — 1 คน 1 เครื่อง 1 แถวต่อวัน
create table if not exists public.machine_quick (
  id bigint generated always as identity primary key,
  check_date date not null, machine_id text not null, machine_name text, checked_by text not null,
  state text not null, bad boolean not null default false, note text, images jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
  unique (check_date, machine_id, checked_by));
alter table public.machine_quick enable row level security;
create policy "mq_read" on public.machine_quick for select to anon using (true);
create policy "mq_insert" on public.machine_quick for insert to anon with check (true);
create policy "mq_update" on public.machine_quick for update to anon using (true) with check (true);
-- (28 ธ.ค. 2026) เครื่องที่ดูแลร่วมกัน ต้องตรวจเต็มทั้ง 2 คน — เปลี่ยนเป็น 1 คน 1 เครื่อง 1 แถวต่อวัน
alter table public.machine_check drop constraint if exists machine_check_check_date_machine_id_key;
alter table public.machine_check add constraint machine_check_day_machine_by_key unique (check_date, machine_id, checked_by);
-- (31 ธ.ค. 2026) ซ่อมแล้ว: ปิดเคสผิดปกติทีละอาการ — กดผิดใช้ voided_at (ไม่ลบแถว)
create table if not exists public.machine_fix (
  id bigint generated always as identity primary key,
  machine_id text not null, machine_name text, symptoms jsonb not null default '[]'::jsonb,
  fixed_date date not null, fixed_by text not null, note text not null, images jsonb not null default '[]'::jsonb,
  created_at timestamptz not null default now(), voided_at timestamptz);
alter table public.machine_fix enable row level security;
create policy "mf_read" on public.machine_fix for select to anon using (true);
create policy "mf_insert" on public.machine_fix for insert to anon with check (true);
create policy "mf_update" on public.machine_fix for update to anon using (true) with check (true);
