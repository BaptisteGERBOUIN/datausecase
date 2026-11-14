# Market — PostgreSQL (partie partagée)

Un serveur PostgreSQL, quatre schémas (un par microservice), un rôle par service.

Chaque schéma appartient à son service et vit dans son dossier :

| Script | Schéma | Emplacement |
|---|---|---|
| `01_orders.sql` | `orders` : customers, orders, order_items | `services/orders-service/alembic/sql/` |
| `02_inventory.sql` | `inventory` : warehouses, stock | `services/stock-service/alembic/sql/` |
| `03_payments.sql` | `payments` : payments | `services/payment-service/alembic/sql/` |
| `04_auth.sql` | `auth` : users, roles, user_roles | `services/auth-service/alembic/sql/` |

Ce dossier ne garde que ce qui concerne **tous** les services :

| Fichier | Contenu |
|---|---|
| `05_roles.sql` | rôles `orders_svc`, `inventory_svc`, `payments_svc`, `auth_svc`, pour une installation manuelle (avec Docker, chaque service crée son rôle dans sa migration `0002`) |
| `99_reset_dev.sql` | **supprime tout** (schémas + rôles), dev uniquement |

## Ordre de lancement

**Avec Docker (méthode normale)** : rien à faire, `docker compose up` lance les 4 jobs `*-migrate`.
Chaque service applique ses migrations Alembic avec le compte administrateur :

| Migration | Contenu |
|---|---|
| `0001_init_schema` | Crée le schéma et ses tables (exécute le script `.sql` du service) |
| `0002_service_role` | Crée le rôle SQL du service, ses droits sur son schéma, et son mot de passe (lu dans `.env`) |

Alembic note la dernière migration appliquée dans `<schéma>.alembic_version` : à chaque `up`,
il n'applique que les migrations manquantes.

**Sans Docker (pgAdmin, installation manuelle)** : les scripts `.sql` restent exécutables tels quels
(Query Tool > Open File > F5), 01 → 04 puis `05_roles.sql` en dernier, puis les mots de passe (voir plus bas).
Les scripts sont idempotents : les relancer ne casse rien.

## Rôles PostgreSQL (un par service)

Chaque service ne voit que son schéma. Exemple : `orders_svc` peut lire et écrire dans `orders`,
mais prend `permission denied` sur `payments`, `inventory` et `auth`. Un rôle de service ne peut
ni créer, ni modifier, ni supprimer de tables : seul le compte administrateur le peut (d'où
`MIGRATION_DATABASE_URL` distinct de `DATABASE_URL` dans le `.env` de chaque service).

**Mots de passe : jamais dans Git.** Avec Docker, la migration `0002` de chaque service lit le mot de
passe dans `.env`. En installation manuelle, `05_roles.sql` crée les rôles sans mot de passe (ils ne
peuvent pas encore se connecter) : on les définit ensuite avec les valeurs du `.env` :

```sql
ALTER ROLE orders_svc    PASSWORD '...';
ALTER ROLE inventory_svc PASSWORD '...';
ALTER ROLE payments_svc  PASSWORD '...';
ALTER ROLE auth_svc      PASSWORD '...';
```

Ne confondez pas ces rôles PostgreSQL (qui protègent les tables) avec les rôles applicatifs
`admin`, `analyst`, etc. (qui protègent les API) : ce sont deux choses différentes.

## Liens applicatifs (sans contrainte SQL)

- `orders.order_items.product_id` -> MongoDB `catalog.product_id`
- `inventory.stock.product_id` -> MongoDB `catalog.product_id`
- `payments.payments.order_id` -> `orders.orders.id`

Ils sont vérifiés par le code (appels d'API entre services), pas par PostgreSQL.

## Travailler à deux (Git)

- Un fichier = un schéma : on évite de se marcher dessus. Dites-vous qui édite quoi.
- Une fois un script appliqué chez les deux, ne le modifiez plus : ajoutez une **nouvelle migration
  Alembic** dans le service concerné (`alembic revision -m "..."`). En dev, vous pouvez aussi
  tout rejouer via `99_reset_dev.sql` puis les migrations et `05_roles.sql`.
- Ne commitez jamais de mots de passe ni de données réelles.
