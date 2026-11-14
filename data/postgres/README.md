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
| `05_roles.sql` | rôles `orders_svc`, `inventory_svc`, `payments_svc`, `auth_svc` |
| `99_reset_dev.sql` | **supprime tout** (schémas + rôles), dev uniquement |

## Ordre de lancement

1. Les 4 migrations Alembic (n'importe quel ordre, aucune FK entre schémas), avec le compte administrateur :
   ```bash
   cd services/orders-service && alembic -c alembic/alembic.ini upgrade head
   # idem stock-service, payment-service, auth-service
   ```
2. `05_roles.sql` **en dernier**, avec le compte administrateur : il donne des droits sur des tables qui doivent exister.
3. Les mots de passe des rôles (voir plus bas).

Sans Alembic (pgAdmin) : les scripts `.sql` restent exécutables tels quels (Query Tool > Open File > F5), 01 → 04 puis 05.
Les scripts sont idempotents : les relancer ne casse rien.

## Rôles PostgreSQL (un par service)

Chaque service ne voit que son schéma. Exemple : `orders_svc` peut lire et écrire dans `orders`,
mais prend `permission denied` sur `payments`, `inventory` et `auth`. Un rôle de service ne peut
ni créer, ni modifier, ni supprimer de tables : seul le compte administrateur le peut (d'où
`MIGRATION_DATABASE_URL` distinct de `DATABASE_URL` dans le `.env` de chaque service).

**Mots de passe : jamais dans Git.** `05_roles.sql` crée les rôles sans mot de passe (ils ne peuvent
pas encore se connecter). Chacun les définit en local, avec les valeurs de son `.env` :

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
