-- Suppression de compte par le joueur ou la joueuse (exigée par le Play Store).
-- À coller une seule fois dans Supabase : SQL Editor → New query → Run.
-- La fonction efface le compte de la personne connectée, et seulement le sien (auth.uid()).
-- Sa sauvegarde est effacée avec (« on delete cascade » dans schema.sql).
create or replace function public.supprimer_mon_compte()
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  if auth.uid() is null then
    raise exception 'non connecté';
  end if;
  delete from public.sauvegardes where user_id = auth.uid();
  delete from auth.users where id = auth.uid();
end;
$$;

revoke all on function public.supprimer_mon_compte() from public, anon;
grant execute on function public.supprimer_mon_compte() to authenticated;
