-- =====================================================================
-- Market — rôles PostgreSQL (un par service)
-- Chaque service ne voit QUE son schéma : orders_svc -> orders, etc.
-- À lancer APRÈS 01 -> 04, avec le compte administrateur.
-- Script idempotent : peut être relancé sans erreur.
--
-- AUCUN mot de passe dans ce fichier (il est versionné dans Git).
-- Les rôles sont créés avec LOGIN mais sans mot de passe : ils ne peuvent
-- pas encore se connecter. Chacun définit les mots de passe en local :
--   ALTER ROLE orders_svc PASSWORD '...';   -- valeur lue dans le .env
-- (idem pour inventory_svc, payments_svc, auth_svc)
-- =====================================================================

-- 1) Création des rôles (si absents)
DO $$
DECLARE
    r text;
BEGIN
    FOREACH r IN ARRAY ARRAY['orders_svc', 'inventory_svc', 'payments_svc', 'auth_svc']
    LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) THEN
            EXECUTE format('CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE', r);
        END IF;
    END LOOP;
END
$$;

-- 2) Droits : un schéma <-> un rôle
-- Le rôle peut lire/écrire les données de son schéma, mais ne peut ni
-- créer, ni modifier, ni supprimer des tables (il n'en est pas propriétaire).

-- Service Commandes
REVOKE ALL ON SCHEMA orders FROM PUBLIC;
GRANT  USAGE ON SCHEMA orders TO orders_svc;
GRANT  SELECT, INSERT, UPDATE, DELETE ON ALL TABLES    IN SCHEMA orders TO orders_svc;
GRANT  USAGE, SELECT                  ON ALL SEQUENCES IN SCHEMA orders TO orders_svc;

-- Service Stock
REVOKE ALL ON SCHEMA inventory FROM PUBLIC;
GRANT  USAGE ON SCHEMA inventory TO inventory_svc;
GRANT  SELECT, INSERT, UPDATE, DELETE ON ALL TABLES    IN SCHEMA inventory TO inventory_svc;
GRANT  USAGE, SELECT                  ON ALL SEQUENCES IN SCHEMA inventory TO inventory_svc;

-- Service Paiement
REVOKE ALL ON SCHEMA payments FROM PUBLIC;
GRANT  USAGE ON SCHEMA payments TO payments_svc;
GRANT  SELECT, INSERT, UPDATE, DELETE ON ALL TABLES    IN SCHEMA payments TO payments_svc;
GRANT  USAGE, SELECT                  ON ALL SEQUENCES IN SCHEMA payments TO payments_svc;

-- Service Auth
REVOKE ALL ON SCHEMA auth FROM PUBLIC;
GRANT  USAGE ON SCHEMA auth TO auth_svc;
GRANT  SELECT, INSERT, UPDATE, DELETE ON ALL TABLES    IN SCHEMA auth TO auth_svc;
GRANT  USAGE, SELECT                  ON ALL SEQUENCES IN SCHEMA auth TO auth_svc;

-- 3) Tables créées plus tard (ex. un futur 06_...sql lancé avec le même
-- compte administrateur) : droits donnés automatiquement au bon rôle.
ALTER DEFAULT PRIVILEGES IN SCHEMA orders
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES    TO orders_svc;
ALTER DEFAULT PRIVILEGES IN SCHEMA orders
    GRANT USAGE, SELECT                  ON SEQUENCES TO orders_svc;

ALTER DEFAULT PRIVILEGES IN SCHEMA inventory
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES    TO inventory_svc;
ALTER DEFAULT PRIVILEGES IN SCHEMA inventory
    GRANT USAGE, SELECT                  ON SEQUENCES TO inventory_svc;

ALTER DEFAULT PRIVILEGES IN SCHEMA payments
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES    TO payments_svc;
ALTER DEFAULT PRIVILEGES IN SCHEMA payments
    GRANT USAGE, SELECT                  ON SEQUENCES TO payments_svc;

ALTER DEFAULT PRIVILEGES IN SCHEMA auth
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES    TO auth_svc;
ALTER DEFAULT PRIVILEGES IN SCHEMA auth
    GRANT USAGE, SELECT                  ON SEQUENCES TO auth_svc;
