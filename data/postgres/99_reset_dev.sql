-- =====================================================================
-- /!\ DANGER — DÉVELOPPEMENT UNIQUEMENT /!\
-- Supprime les 4 schémas, TOUTES leurs données, et les 4 rôles de service.
-- Utile pour repartir de zéro, puis relancer 01 -> 05.
-- Ne jamais lancer sur une base partagée sans prévenir les autres utilisateurs de la base.
-- (Les mots de passe des rôles sont perdus : à redéfinir après 05_roles.sql.)
-- =====================================================================

DROP SCHEMA IF EXISTS orders    CASCADE;
DROP SCHEMA IF EXISTS inventory CASCADE;
DROP SCHEMA IF EXISTS payments  CASCADE;
DROP SCHEMA IF EXISTS auth      CASCADE;

DROP ROLE IF EXISTS orders_svc;
DROP ROLE IF EXISTS inventory_svc;
DROP ROLE IF EXISTS payments_svc;
DROP ROLE IF EXISTS auth_svc;
