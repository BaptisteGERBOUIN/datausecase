-- service Auth, bonus

CREATE SCHEMA IF NOT EXISTS auth;

-- Équipe Market (≠ orders.customers : aucun lien entre eux)
CREATE TABLE IF NOT EXISTS auth.users (
    id            serial PRIMARY KEY,
    email         text        NOT NULL UNIQUE,
    password_hash text        NOT NULL, --on stocke jamais de mdp mais un hash
    is_active     boolean     NOT NULL DEFAULT true, -- pour désactiver un compte sans le supprimer
    created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS auth.roles (
    id          serial PRIMARY KEY,
    name        text NOT NULL UNIQUE,
    description text
);

-- Table d'association N-N : 1 user -> N user_roles, 1 role -> N user_roles
-- Clé primaire composite (user_id, role_id), chaque colonne étant aussi une FK
CREATE TABLE IF NOT EXISTS auth.user_roles (
    user_id integer NOT NULL REFERENCES auth.users (id),
    role_id integer NOT NULL REFERENCES auth.roles (id),
    PRIMARY KEY (user_id, role_id)
);

-- La PK composite indexe déjà user_id ; on indexe role_id pour le sens inverse
CREATE INDEX IF NOT EXISTS idx_user_roles_role_id ON auth.user_roles (role_id);
