# Application Market (Dash)

http://localhost:8050 : se connecter avec un compte de démonstration (mot de passe `DEMO_USERS_PASSWORD`).

| Onglet | Rôles | Données |
|---|---|---|
| Vue d'ensemble | admin, catalog_manager, analyst, logistics | `GET /v1/dashboard/summary` |
| Commandes | admin, analyst, logistics | `/v1/orders` (créer : admin ; préparer et livrer : admin, logistics) |
| Catalogue | tous (modifier : admin, catalog_manager) | GraphQL `/v1/graphql` et `/v1/inventory` |
| Logistique | admin, analyst, logistics | `GET /v1/dashboard/logistics` |
| Observabilité | tous | `GET /v1/dashboard/health` |
| Accès et rôles | admin | `/v1/admin/users`, `/v1/admin/roles` |

Règles :

- l'interface appelle **uniquement la gateway** (REST et GraphQL), jamais les bases ni les services ;
- les jetons restent dans le serveur Dash : le navigateur ne garde qu'un identifiant de session ;
- masquer un onglet est un confort, ce sont les services qui refusent (403).

Limites : les sessions sont en mémoire (un redémarrage déconnecte tout le monde), et tous les utilisateurs partagent la limite de 100 appels par minute de la gateway, car les appels partent du serveur Dash.

Tests : `pytest` dans ce dossier.
