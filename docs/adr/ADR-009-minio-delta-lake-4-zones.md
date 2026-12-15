# ADR-009 — MinIO, Delta Lake et quatre zones

**Statut :** acceptée

## Contexte

Trois sources (PostgreSQL, MongoDB, Kafka) doivent alimenter une zone d'analyse. Il faut garder les données brutes, contrôler la qualité, protéger les données personnelles et pouvoir revenir en arrière après une erreur.

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| **MinIO + Delta Lake** | Stockage objet compatible S3, local ; Delta ajoute transactions, historique (*time travel*) et schéma | Plus d'éléments à faire fonctionner ensemble |
| Fichiers Parquet simples sur disque | Très simple | Pas de transaction, pas de retour arrière |
| Entrepôt de données (Snowflake, BigQuery) | Tout fait | Service externe payant, pas de démarrage en une commande |

## Décision

MinIO et Delta Lake **3.2.1** avec Spark **3.5.3** : la version de Delta doit correspondre à celle de Spark, elles sont figées ensemble dans l'image.

| Zone | Contenu | Traitement |
|---|---|---|
| raw | Événements Kafka et extractions des bases, tels quels | Ingestion sans modification |
| staging | Données typées et nettoyées | Contrôles qualité ; lignes en erreur → **quarantaine** avec la raison ; **email remplacé par une empreinte salée** |
| curated | Commandes enrichies, taux de remplissage | Jointures, dédoublonnage |
| consumption | Chiffre d'affaires par jour et par catégorie, top produits, ruptures | Lu par `dashboard-api`, jamais directement par l'interface |

- **Protection des données :** le sel est dans `.env`, aucun email en clair hors de raw (vérifié par une recherche dans tout le lac). Le pipeline lit les bases en lecture seule ; le compte analyste ne voit que curated et consumption.
- **Retour arrière :** démonstration du time travel (écraser une table, puis revenir à la version précédente).
- **Catalogue de données :** origine, responsable et date de mise à jour de chaque table.

## Conséquences

- Le recalcul des zones aval est complet, pas incrémental : à améliorer avec le volume.
- Le Data Lake est rafraîchi à la demande ; MinIO n'est pas sauvegardé.
