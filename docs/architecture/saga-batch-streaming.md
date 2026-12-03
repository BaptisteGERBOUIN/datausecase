# Saga, moteur batch et scénarios de démo — à ne pas oublier

> Notes de décision de l'équipe (13/11/2026). Complète `contexte.md`. À transformer en ADR une fois les choix figés.

## 1. Domaine de vente : accessoires high-tech

- Catégories : casques, enceintes, claviers, souris, chargeurs, câbles (6 listées, objectif 4 à 5 → à trancher).
- MongoDB `catalog` : chaque catégorie a ses propres `attributes`.
  - casque → autonomie (h), réduction de bruit
  - souris → DPI
  - chargeur → puissance (W)
  - câble → longueur (m)
- 20 à 30 produits, dont **3 ou 4 à plus de 200 €** (démo du paiement refusé).
- Argent en **euros**, `NUMERIC(10,2)` dans PostgreSQL (décidé le 02/12/2026).

### Calibrage des données pour que la démo réagisse vite
- [ ] 2 ou 3 produits « stars » avec un **stock bas** (ex. souris gaming à 15 unités) → alerte rupture en quelques secondes.
- [ ] 1 entrepôt rempli à **~85 %** → un réassort le fait passer au-dessus de 90 %.
- [ ] La règle des 200 € porte sur le **total de la commande** : prévoir un panier de plusieurs produits bon marché qui dépasse 200 €.

---

## 2. Saga : paiement refusé → rollback du stock

### Principe
Une commande touche 3 services (Commandes, Stock, Paiement), chacun avec sa base/schéma. Pas de transaction distribuée possible → **Saga** : une suite de transactions locales, et en cas d'échec, des **actions de compensation** qui défont les étapes déjà faites.

Choix proposé : **Saga orchestrée** par le service **Commandes** (c'est lui qui appelle les autres, cf. `contexte.md` §4). Plus simple à expliquer et à déboguer qu'une chorégraphie par événements.

### Déroulé

```
Client ──POST /v1/orders──► Commandes
                              │ 1. INSERT commande (status = en_attente)
                              │ 2. Stock : réserver ──────────► UPDATE stock SET quantity = quantity - n
                              │                                  WHERE product_id = ? AND quantity >= n
                              │      └─ échec (stock insuffisant) → commande = annulee, FIN
                              │ 3. Paiement : encaisser ───────► refuse si total > 200 €
                              │      ├─ OK      → commande = payee
                              │      └─ REFUSÉ  → COMPENSATION :
                              │                    Stock : libérer (quantity = quantity + n)
                              │                    commande = paiement_echec
```

| Étape | Action | Compensation si une étape suivante échoue |
|---|---|---|
| 1 | Créer la commande (`en_attente`) | Passer la commande en `paiement_echec` / `annulee` |
| 2 | Réserver le stock (décrément atomique) | **Rendre le stock** (incrément) |
| 3 | Encaisser le paiement | — (dernière étape) |

### Points à ne pas rater
- [ ] **Décrément atomique** : `UPDATE ... WHERE quantity >= n` (le `CHECK (quantity >= 0)` protège en dernier recours). Jamais « lire puis écrire ».
- [ ] **Idempotence** : chaque appel porte une clé (`Idempotency-Key`, ex. `order_id` + étape). Si Commandes rejoue après un timeout, le stock ne doit pas être décrémenté ou rendu deux fois. → nécessite une colonne/table de clés traitées : à ajouter via une **nouvelle migration Alembic** dans `stock-service` (on ne modifie pas les scripts déjà appliqués).
- [ ] **Timeout du paiement** (service lent ou arrêté) = même traitement qu'un refus → compensation. Combiner avec le **circuit breaker** (volet 3).
- [ ] **Compensation qui échoue** (Stock indisponible au moment de rendre) : retry avec backoff, et la commande reste dans un état visible (ex. `compensation_en_attente`) plutôt que d'être perdue.
- [ ] Statuts des commandes : `en_attente`, `payee`, `en_preparation`, `livree`, `paiement_echec`, `annulee`.
- [ ] Chaque étape publie un événement Kafka (`order.created`, `stock.reserved`, `payment.refused`, `stock.released`…) → alimente le streaming et le Data Lake raw.
- [ ] Test d'intégration automatique : commande > 200 € ⇒ stock identique avant/après + statut `paiement_echec`.

---

## 3. Moteur batch (Lakehouse)

Le streaming couvre le temps réel ; le **batch** couvre les traitements lourds et le reporting J+1 que le sujet reproche à l'existant de faire mal.

- Moteur : **Spark** (batch), mêmes images que le streaming.
- Stockage : **MinIO** + **Delta Lake** (time travel pour la démo de retour arrière).
- Déclenchement : job planifié (conteneur cron / `spark-submit` programmé) + lancement manuel possible pour la démo.

### Pipeline 4 zones

| Zone | Contenu | Traitement |
|---|---|---|
| raw | Événements Kafka bruts + extractions PostgreSQL/MongoDB, tels quels | Ingestion, aucune modification |
| staging | Données typées, nettoyées, **email client pseudonymisé** | Contrôles qualité : lignes en erreur → **quarantaine** |
| curated | Modèle propre : commandes enrichies (catégorie, prix), taux de remplissage des entrepôts | Jointures, dédoublonnage |
| consumption | Agrégats prêts à afficher : CA/jour, CA par catégorie, top produits, ruptures | Lus par l'API dashboard (pas directement par Dash) |

### À faire
- [ ] Job raw → staging avec rapport qualité (nb lignes OK / en quarantaine).
- [ ] Pseudonymisation de l'email (hash salé, sel dans `.env`).
- [ ] Job curated → consumption (agrégats journaliers).
- [ ] Démo Delta Lake : écraser une table par erreur, puis revenir à la version précédente.
- [ ] Catalogue de données : origine, responsable, date de mise à jour de chaque table.
- [ ] ADR : pourquoi batch **et** streaming (et quels rôles n'ont pas besoin du temps réel).

---

## 4. Scénarios de panne à montrer en direct

| # | Ce qu'on provoque | Réaction attendue | Volet |
|---|---|---|---|
| 1 | Commande d'un produit > 200 € | Paiement refusé → **Saga** rend le stock → `paiement_echec` | 3 |
| 2 | 5 refus de paiement en 1 min, même client | Alerte « suspicion de fraude » (fenêtre + état Spark) | 4 |
| 3 | Rush sur un produit star | Stock sous le seuil → alerte rupture live | 4 |
| 4 | Gros réassort d'enceintes | Entrepôt > 90 % → alerte Logistique | 4 + 2 |
| 5 | `docker stop` du job Spark Streaming puis redémarrage | Lag Kafka monte puis redescend, reprise par **checkpoint**, sans doublon | 4 |
| 6 | `docker stop` du service Paiement | **Circuit breaker** ouvert, commandes en échec propre, Observabilité au rouge | 3 |
| 7 | Événement mal formé (quantité négative, `product_id` inconnu) | Mis en **quarantaine**, le pipeline continue | 2 |
| 8 | Événement en retard de 10 min | Géré selon le **watermark** | 4 |

En direct pendant la soutenance : **1, 3, 5, 6**. Les autres en captures / tests automatiques.

### Générateur de trafic (indispensable)
- [ ] Script producteur Kafka : mode **normal** (1 commande / 2-3 s) et mode **rush Black Friday** (pic à la demande).
- [ ] Sans lui, avec ~100 données, ni Grafana ni les alertes ne bougent.
