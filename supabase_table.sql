-- Run this once in the Supabase SQL Editor.
create table public.user_answers (
    user_id text primary key,
    answers jsonb not null
);

-- No policies are added, so the public key can't read or write anything.
-- Only the app, which holds the secret key, can.
alter table public.user_answers enable row level security;

grant select, insert, update, delete on public.user_answers to service_role;
