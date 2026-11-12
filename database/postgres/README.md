# Market — base PostgreSQL

Un serveur PostgreSQL, quatre schémas (un par microservice), un rôle par service.

| Fichier | Contenu | Service |
|---|---|---|
| `01_orders.sql` | schéma `orders` : customers, orders, order_items | Commandes |
| `02_inventory.sql` | schéma `inventory` : warehouses, stock | Stock |
| `03_payments.sql` | schéma `payments` : payments | Paiement |
| `04_auth.sql` | schéma `auth` : users, roles, user_roles | Auth (bonus) |
| `05_roles.sql` | rôles `orders_svc`, `inventory_svc`, `payments_svc`, `auth_svc` | tous |
| `99_reset_dev.sql` | **supprime tout** (schémas + rôles), dev uniquement | — |

## Lancer les scripts dans pgAdmin

1. Clic droit sur ta base > **Query Tool**
2. Icône dossier (**Open File**) > choisis `01_orders.sql`
3. **F5** (Execute). Répète pour 02, 03, 04, puis **05 en dernier**.
4. Clic droit sur la base > **Refresh** pour voir les schémas.

Les schémas 01 à 04 peuvent être lancés dans n'importe quel ordre (aucune FK entre schémas),
mais `05_roles.sql` doit passer après eux : il donne des droits sur des tables qui doivent exister.
Les scripts sont idempotents : les relancer ne casse rien.

## Rôles PostgreSQL (un par service)

Chaque service ne voit que son schéma. Exemple : `orders_svc` peut lire et écrire dans `orders`,
mais prend `permission denied` sur `payments`, `inventory` et `auth`. Un rôle de service ne peut
ni créer, ni modifier, ni supprimer de tables : seul le compte administrateur le peut.

**Mots de passe : jamais dans Git.** `05_roles.sql` crée les rôles sans mot de passe (ils ne peuvent
pas encore se connecter). Chacun les définit en local, avec les valeurs de son `.env` :

```sql
ALTER ROLE orders_svc    PASSWORD '...';
ALTER ROLE inventory_svc PASSWORD '...';
ALTER ROLE payments_svc  PASSWORD '...';
ALTER ROLE auth_svc      PASSWORD '...';
```

Ne distinguez pas ces rôles PostgreSQL (qui protègent les tables) des rôles applicatifs
`admin`, `analyst`, etc. (qui protègent les API) : ce sont deux choses différentes.

## Liens applicatifs (sans contrainte SQL)

- `orders.order_items.product_id` -> MongoDB `catalog.product_id`
- `inventory.stock.product_id` -> MongoDB `catalog.product_id`
- `payments.payments.order_id` -> `orders.orders.id`

Ils sont vérifiés par le code (appels d'API entre services), pas par PostgreSQL.

## Travailler à deux (Git)

- Un dépôt Git partagé contenant ces fichiers.
- Un fichier = un schéma : on évite de se marcher dessus. Dites-vous qui édite quoi.
- Une fois un script appliqué chez les deux, ne le modifiez plus : ajoutez un
  nouveau fichier (`06_...sql`) avec des `ALTER TABLE`. En dev, vous pouvez aussi
  tout rejouer via `99_reset_dev.sql` puis 01 -> 05.
- Ne commitez jamais de mots de passe ni de données réelles.
