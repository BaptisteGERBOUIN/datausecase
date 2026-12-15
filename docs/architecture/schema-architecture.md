# Schéma d'architecture

Les schémas sont écrits en Mermaid : GitHub et VS Code (extension Markdown Preview Mermaid) les affichent directement.

## 1. Vue d'ensemble

Une seule porte d'entrée pour les appels : Kong. L'interface n'appelle jamais une base ni un service directement.

```mermaid
flowchart LR
    subgraph Clients
        UI[Interface Dash<br/>8050]
        EXT[Appels API<br/>jeton JWT]
    end

    KONG{{Kong<br/>8000<br/>JWT, limite d'appels}}

    subgraph Services["Microservices FastAPI"]
        ORD[orders<br/>x2 exemplaires]
        STK[stock]
        PAY[payment]
        CAT[catalog<br/>REST + GraphQL]
        AUT[auth]
        DASH[dashboard-api]
    end

    subgraph Bases
        PG[(PostgreSQL<br/>4 schémas)]
        MG[(MongoDB<br/>catalogue)]
    end

    subgraph Temps_reel["Temps réel"]
        K[(Kafka<br/>3 brokers)]
        SP[Spark Streaming]
    end

    subgraph Lac["Data Lake"]
        LK[Spark batch<br/>pipeline]
        S3[(MinIO + Delta<br/>raw, staging,<br/>curated, consumption)]
    end

    subgraph Obs["Observabilité"]
        PR[Prometheus]
        GR[Grafana]
        JA[Jaeger]
    end

    UI --> KONG
    EXT --> KONG
    KONG --> ORD & STK & PAY & CAT & AUT & DASH

    ORD --> STK
    ORD --> PAY
    ORD --> CAT
    ORD --> PG
    STK --> PG
    PAY --> PG
    AUT --> PG
    CAT --> MG

    ORD --> K
    K --> SP
    SP --> K
    K --> LK
    PG --> LK
    MG --> LK
    LK --> S3

    DASH --> K
    DASH --> STK
    DASH --> S3
    DASH --> PR

    ORD & STK & PAY & CAT & AUT -.métriques.-> PR
    PR --> GR
    ORD & STK & PAY & CAT -.traces.-> JA
    GR -. graphiques intégrés .-> UI
```

À lire :
- **Flèche pleine** : un appel ou un flux de données. **Pointillé** : observation.
- Seul `orders` appelle d'autres services (catalogue pour le prix, stock, paiement).
- Chaque service a ses propres données : un schéma PostgreSQL et un rôle SQL par service, ou une collection MongoDB.
- Spark lit **Kafka** pour le temps réel ; le pipeline du lac lit **Kafka, PostgreSQL (lecture seule) et MongoDB**.

## 2. Une commande : la Saga

Le service Commandes pilote les trois étapes. Si le paiement est refusé, il rend le stock.

```mermaid
sequenceDiagram
    actor C as Client
    participant K as Kong
    participant O as orders
    participant CT as catalog
    participant S as stock
    participant P as payment
    participant KF as Kafka

    C->>K: POST /v1/orders (jeton + Idempotency-Key)
    K->>O: 401 si jeton absent ou expiré
    O->>O: 1. crée la commande (en_attente)
    O->>CT: prix des produits
    O->>S: 2. réserve le stock (tout ou rien)
    alt stock insuffisant
        S-->>O: 409
        O->>O: commande annulée
    else stock réservé
        O->>P: 3. encaisse (refus si total > 200 €)
        alt paiement accepté
            P-->>O: accepted
            O->>O: commande payée
        else paiement refusé
            P-->>O: refused
            O->>S: compensation : rend le stock
            O->>O: commande en paiement_echec
        end
    end
    O-)KF: événements order, payment, stock
    O-->>C: 201 + statut
```

Protections sur chaque appel entre services : timeout 2 s, 3 essais avec attente croissante, circuit breaker (ouvert après 3 échecs, réessai après 15 s), bulkhead de 10 appels simultanés. Voir [ADR-004](../adr/ADR-004-microservices-saga-orchestree.md).

## 3. Temps réel : de l'événement à l'écran

```mermaid
flowchart LR
    GEN[Générateur de trafic<br/>normal ou rush] --> T1
    ORD[Vraies commandes] --> T1

    subgraph Kafka
        T1[orders.events<br/>payments.events<br/>stock.events]
        T2[logistics.movements]
        T3[clickstream]
        T4[metrics.orders]
        T5[alerts]
    end

    GEN --> T2
    GEN --> T3
    T1 --> SP[Spark Streaming<br/>fenêtres 1 min<br/>watermark 2 min<br/>checkpoint]
    T2 --> SP
    T3 --> SP
    SP --> T4
    SP --> T5
    T4 --> DASH[dashboard-api]
    T5 --> DASH
    DASH --> UI[Interface Dash<br/>rafraîchie chaque seconde]
```

Alertes calculées : fraude (5 refus d'un même client en 1 minute), rupture proche (stock ≤ 3), entrepôt plein (> 90 %), pic de commandes, panier abandonné. Voir [ADR-008](../adr/ADR-008-kafka-spark-streaming.md) et [ADR-010](../adr/ADR-010-batch-et-streaming.md).

## 4. Data Lake : les quatre zones

```mermaid
flowchart LR
    PGS[(PostgreSQL<br/>lecture seule)] --> RAW
    MGS[(MongoDB)] --> RAW
    KFS[(Kafka)] --> RAW

    RAW[raw<br/>données telles quelles] -->|typage, contrôles,<br/>email pseudonymisé| STG[staging]
    STG -->|jointures,<br/>dédoublonnage| CUR[curated]
    CUR -->|agrégats| CON[consumption]

    STG -. lignes en erreur .-> Q[quarantaine<br/>avec la raison]
    CON --> API[dashboard-api]
```

Une donnée passe à la zone suivante seulement si elle passe les contrôles (valeurs non vides, pas de doublon, valeurs normales). Sinon elle va en quarantaine avec la raison. Voir [ADR-009](../adr/ADR-009-minio-delta-lake-4-zones.md) et le [catalogue de données](../dossier-technique/catalogue-donnees.md).

## 5. Sécurité

```mermaid
flowchart LR
    U[Utilisateur] -->|1. email + mot de passe| AUTH[auth-service]
    AUTH -->|2. JWT 15 min + jeton de renouvellement| U
    U -->|3. Authorization: Bearer| KONG{{Kong}}
    KONG -->|signature et expiration<br/>sinon 401| SVC[Service]
    SVC -->|rôle du jeton<br/>sinon 403| DATA[(Données)]
    SVC -->|chaque 401 et 403 journalisé| LOG[Logs JSON]
```

Les rôles applicatifs (`admin`, `catalog_manager`, `analyst`, `logistics`, `customer`, `service_account`) protègent les API. Les rôles PostgreSQL (un par service) protègent les tables. Les deux ne se confondent pas : voir [ADR-007](../adr/ADR-007-authentification-jwt-rbac.md).

## 6. Disponibilité

- **Kafka** : 3 brokers, réplication 3, au moins 2 copies pour confirmer. Un broker perdu : rien n'est perdu. Deux perdus : les écritures sont refusées.
- **Commandes** : 2 exemplaires derrière Kong, qui retire un exemplaire arrêté en moins de 2 secondes. Un verrou PostgreSQL garantit qu'un seul rejoue les commandes bloquées.
- **Spark** : reprise par checkpoint après un arrêt.
- **Limites** : PostgreSQL, MongoDB et Kong restent uniques. Tout tourne sur une seule machine : la démonstration prouve les mécanismes, pas la tolérance à la perte d'une machine. Mesures : [disponibilité et performance](../dossier-technique/disponibilite-performance.md).
