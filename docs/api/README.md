# Documentation des API

Les contrats sont écrits **avant** le code (contract-first) et versionnés dans `contracts/`. Si le code s'écarte du contrat, c'est le code qui a tort : des tests le vérifient et la CI les valide à chaque envoi.

| Contrat | Fichier |
|---|---|
| Auth | [contracts/openapi/auth-service.yaml](../../contracts/openapi/auth-service.yaml) |
| Commandes | [contracts/openapi/orders-service.yaml](../../contracts/openapi/orders-service.yaml) |
| Stock | [contracts/openapi/stock-service.yaml](../../contracts/openapi/stock-service.yaml) |
| Paiement | [contracts/openapi/payment-service.yaml](../../contracts/openapi/payment-service.yaml) |
| Tableau de bord | [contracts/openapi/dashboard-api.yaml](../../contracts/openapi/dashboard-api.yaml) |
| Catalogue (GraphQL, protégé) | [contracts/graphql/catalog.graphql](../../contracts/graphql/catalog.graphql) |
| Catalogue (GraphQL, public) | [contracts/graphql/catalog-public.graphql](../../contracts/graphql/catalog-public.graphql) |
| Événements Kafka | [contracts/events/README.md](../../contracts/events/README.md) |

Chaque service REST publie aussi sa documentation interactive (Swagger) sur `/docs`, par exemple http://localhost:8001/docs. Elle est générée par le code : elle sert à essayer, le contrat fait foi.

## Règles communes

- **Point d'entrée :** Kong, http://localhost:8000. Les ports 8001 à 8006 servent aux tests en direct.
- **Version :** tous les chemins commencent par `/v1`.
- **Identification :** `Authorization: Bearer <jeton>`. Le jeton s'obtient par `POST /v1/auth/login` (valable 15 minutes) et se renouvelle par `POST /v1/auth/refresh`.
- **Comptes techniques :** un service qui en appelle un autre s'identifie avec sa clé d'API (en-tête `X-API-Key`) et reçoit le rôle limité `service_account`. Les clés sont dans `.env`, jamais dans le dépôt.
- **Santé :** `GET /health` est public.
- **Limite d'appels :** 100 par minute par défaut (429 au-delà). Inscription : 10 par minute. Catalogue public et événements de la boutique : 120 par minute. Tableau de bord : 300 par minute.
- **Erreurs :** toujours `{"code": "...", "message": "..."}`, le `code` est stable, le message est pour les humains.

| Code | Sens | Vérifié par |
|---|---|---|
| 401 | pas de jeton valide (absent, invalide, expiré) | Kong |
| 403 | jeton valide, rôle insuffisant | chaque service |
| 404 | introuvable (aussi la commande d'un autre client) | service |
| 409 | demande valide mais impossible dans l'état actuel (stock insuffisant) | service |
| 422 | demande mal formée | service |
| 429 | trop d'appels | Kong |

## API REST

| Méthode et chemin | Rôles autorisés | Rôle |
|---|---|---|
| `POST /v1/auth/login` | public | connexion, rend un JWT de 15 minutes |
| `POST /v1/auth/refresh` | public | nouveaux jetons sans mot de passe |
| `POST /v1/auth/register` | public | crée un compte, toujours `customer` |
| `GET /v1/auth/me` | tout compte connecté | son propre compte |
| `POST /v1/admin/users` | admin | crée un utilisateur |
| `POST /v1/admin/roles` | admin | attribue un rôle |
| `POST /v1/orders` | admin, service_account, customer (pour soi) | crée une commande, lance la Saga |
| `GET /v1/orders` | admin, analyst, logistics, service_account, customer (les siennes) | liste des commandes |
| `GET /v1/orders/{id}` | idem | une commande (404 si c'est celle d'un autre client) |
| `PATCH /v1/orders/{id}/status` | admin, logistics | fait avancer la préparation |
| `POST /v1/shop/events` | public | visite ou ajout au panier (publié dans `clickstream`) |
| `GET /v1/warehouses` | admin, analyst, logistics | entrepôts et taux de remplissage |
| `GET /v1/inventory` | admin, catalog_manager, analyst, logistics, service_account | stock de tous les produits |
| `GET /v1/inventory/{product_id}` | idem | stock d'un produit |
| `PUT /v1/inventory/{product_id}` | admin, logistics, service_account | définit le stock (création ou réassort) |
| `POST /v1/reservations` | admin, service_account | réserve le stock d'une commande |
| `POST /v1/reservations/{order_id}/release` | admin, service_account | rend le stock (compensation) |
| `POST /v1/payments` | admin, service_account | encaisse (refus au-dessus de 200 €) |
| `GET /v1/payments/{order_id}` | admin, service_account | lit un paiement |
| `GET /v1/dashboard/summary` | admin, catalog_manager, analyst, logistics | chiffres du jour, alertes |
| `GET /v1/dashboard/logistics` | idem | entrepôts, Data Lake |
| `GET /v1/dashboard/health` | idem | santé de la plateforme |

Les rôles et le principe du contrôle des droits sont décrits dans l'[ADR-007](../adr/ADR-007-authentification-jwt-rbac.md).

### Idempotence

- `POST /v1/orders` accepte l'en-tête `Idempotency-Key` : la même clé rend la même commande, jamais deux.
- Réservation et libération du stock, paiement : la clé est `order_id`. Rejouer un appel rend `200` avec le résultat existant, au lieu de `201`.
- `PUT /v1/inventory/{id}` remplace la valeur : le rejouer ne change rien.

## API GraphQL du catalogue

Deux points d'entrée, deux schémas.

| | Protégé | Public |
|---|---|---|
| Chemin | `POST /v1/graphql` | `POST /v1/public/graphql` |
| Jeton | oui | non |
| Lecture | tous les rôles (un client ne voit que les produits actifs) | produits actifs seulement |
| Mutations | `admin`, `catalog_manager` | aucune |
| Limites | 100 appels par minute | 120 par minute, 5 alias par requête |

### Exemples

Lire les produits sans jeton, chercher par mot :

```bash
curl -s http://localhost:8000/v1/public/graphql \
  -H "Content-Type: application/json" \
  -d '{"query":"{ products(search: \"casque\") { productId name priceCents } }"}'
```

Créer un produit (jeton `admin` ou `catalog_manager`) :

```bash
curl -s http://localhost:8000/v1/graphql \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"query":"mutation { createProduct(input: {name: \"Casque Test\", category: \"casque\", priceCents: 9990, attributes: {autonomie_h: 20}}) { productId status } }"}'
```

Opérations disponibles : `products(category, includeInactive, search)`, `product(productId)`, `createProduct`, `updateProduct`, `archiveProduct`, `deleteProduct`. Un produit déjà commandé ne se supprime pas : on l'archive.

Erreurs GraphQL : `errors[].extensions.code` vaut `UNAUTHENTICATED`, `FORBIDDEN`, `PRODUCT_NOT_FOUND` ou `VALIDATION_ERROR`.

## Obtenir un jeton et appeler une API

```bash
TOKEN=$(curl -s http://localhost:8000/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@market.example","password":"<valeur de DEMO_USERS_PASSWORD dans .env>"}' \
  | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

curl -s http://localhost:8000/v1/orders -H "Authorization: Bearer $TOKEN"
```

Les comptes de démonstration sont dans la [fiche de connexion](../fiche-connexion.md).

## Démonstration des droits

| Appel | Résultat attendu |
|---|---|
| `GET /v1/orders` sans jeton | 401 |
| `GET /v1/orders` avec un jeton expiré | 401 |
| `POST /v1/orders` avec le jeton d'un `analyst` | 403 |
| `POST /v1/orders` avec le jeton d'un `admin` | 201 |
| `GET /v1/orders/{id}` d'une commande d'un autre client | 404 |

Chaque 401 et 403 est écrit dans les logs avec la date, l'utilisateur et l'action demandée.
