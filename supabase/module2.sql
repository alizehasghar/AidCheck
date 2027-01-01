create table verified_charities (
  id bigint generated always as identity primary key,
  name text unique not null,
  website text,
  verification_source text,
  checked_on date
);

create table charity_payments (
  id bigint generated always as identity primary key,
  charity_id bigint not null references verified_charities on delete cascade,
  type text not null check (type in ('iban','account','wallet','btc','eth')),
  value text not null,
  source_url text not null,
  unique (type, value)
);

create table reported_entities (
  id bigint generated always as identity primary key,
  type text not null,
  value text not null,
  status text not null default 'pending' check (status in ('pending','approved','rejected')),
  reported_by uuid references profiles on delete set null,
  created_at timestamptz default now()
);

alter table verified_charities enable row level security;
alter table charity_payments enable row level security;
alter table reported_entities enable row level security;

grant all on verified_charities, charity_payments, reported_entities to service_role;

insert into verified_charities (name, website) values
  ('Edhi Foundation','https://edhi.org'),
  ('Alkhidmat Foundation','https://alkhidmat.org'),
  ('Pakistan Red Crescent','https://prcs.org.pk'),
  ('UNICEF','https://unicef.org'),
  ('Akhuwat Foundation','https://akhuwat.org.pk'),
  ('The Citizens Foundation','https://tcf.org.pk'),
  ('Saylani Welfare Trust','https://saylaniwelfare.com'),
  ('Shaukat Khanum Memorial Trust','https://shaukatkhanum.org.pk'),
  ('SIUT','https://siut.org'),
  ('Chhipa Welfare Association','https://chhipa.org'),
  ('International Committee of the Red Cross','https://icrc.org'),
  ('IFRC','https://ifrc.org'),
  ('UNHCR','https://unhcr.org'),
  ('World Food Programme','https://wfp.org'),
  ('Doctors Without Borders (MSF)','https://msf.org'),
  ('Islamic Relief Worldwide','https://islamic-relief.org'),
  ('Save the Children','https://savethechildren.net');