# Microservices

Un service = un dossier = un langage (ici Python / FastAPI). Structure détaillée : `docs/architecture/architecture.md` §2.

| Service | Rôle | Données | Port |
|---|---|---|---|
| `orders-service/` | Commandes, orchestre la **Saga** | PostgreSQL schéma `orders` | 8001 |
| `stock-service/` | Stock, entrepôts, réserve / rend du stock | PostgreSQL schéma `inventory` | 8002 |
| `payment-service/` | Encaisse (refuse > 200 €) | PostgreSQL schéma `payments` | 8003 |
| `catalog-service/` | Produits, prix, caractéristiques (GraphQL) | MongoDB collection `catalog` | 8004 |
| `auth-service/` | Login, JWT, rôles | PostgreSQL schéma `auth` | 8005 |

## Base de données d'un service PostgreSQL

- `alembic/sql/NN_<schema>.sql` : script de création du schéma (source de vérité, idempotent).
- `alembic/versions/0001_init_schema.py` : migration qui exécute ce script.
- Toute évolution = **nouvelle migration** (`alembic revision -m "..."`), jamais une modification d'un script déjà appliqué.
- Les migrations tournent avec le compte administrateur (`MIGRATION_DATABASE_URL`) ; le service, lui, se connecte avec son rôle limité (`DATABASE_URL`).

```bash
cd services/orders-service
pip install -r requirements.txt
alembic -c alembic/alembic.ini upgrade head   # crée le schéma orders
uvicorn app.main:app --reload --port 8001     # GET /health
pytest
```
