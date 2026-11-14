# Plateforme data

| Dossier | Contenu |
|---|---|
| `postgres/` | Partagé par les services : rôles PostgreSQL (`05_roles.sql`), reset dev. |
| `kafka/` | Création des topics, configuration du broker. |
| `generator/` | Générateur de trafic (producteur Kafka) : mode normal et mode « rush Black Friday » pour la démo. |
| `streaming/` | Jobs Spark Structured Streaming : fenêtres, watermark, état, checkpoint, alertes (fraude, rupture, entrepôt > 90 %). |
| `lakehouse/` | **Moteur batch** Spark + Delta Lake sur MinIO : raw → staging → curated → consumption, qualité, pseudonymisation, catalogue de données. |
| `dashboard-api/` | API qui expose les résultats (consumption + alertes temps réel) à l'UI via la gateway (`GET /v1/dashboard/summary`). |

Les volumes de données locaux vont dans `volumes/` (ignoré par Git), pas ici.
