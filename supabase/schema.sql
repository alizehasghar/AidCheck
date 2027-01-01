create table profiles (
  id uuid primary key references auth.users on delete cascade,
  role text not null default 'user' check (role in ('user','admin')),
  created_at timestamptz default now()
);

create table scans (
  id bigint generated always as identity primary key,
  user_id uuid not null references profiles on delete cascade,
  kind text not null,
  input_masked text not null,
  result text not null,
  created_at timestamptz default now()
);

alter table profiles enable row level security;
alter table scans enable row level security;

create policy own_profile on profiles for select to authenticated using (id = auth.uid());
create policy own_scans on scans for select to authenticated using (user_id = auth.uid());

grant select on profiles, scans to authenticated;
grant all on profiles, scans to service_role;

-- create a profile automatically when someone registers
create function handle_new_user() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id) values (new.id);
  return new;
end $$;

create trigger on_signup after insert on auth.users
for each row execute function handle_new_user();