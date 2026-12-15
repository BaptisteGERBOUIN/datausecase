# ADR-012 — Dash pour l'interface

**Statut :** acceptée

## Contexte

Le sujet demande une application à cinq onglets qui affiche des données réelles, avec des droits différents selon le rôle. L'équipe connaît Python, pas une chaîne JavaScript.

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| **Dash (Python)** | Même langage que le reste, graphiques Plotly, rafraîchissement périodique intégré | Moins souple qu'une application JavaScript pour les interfaces très interactives |
| React avec Apollo | Très flexible, écosystème riche | Toute une chaîne JavaScript à apprendre, sans gain pour l'évaluation |
| Streamlit | Très rapide à écrire | Relance tout le script à chaque action, moins de contrôle sur les droits par onglet |

## Décision

Dash. Il consomme GraphQL par un simple `POST` HTTP.

- L'interface n'appelle que la passerelle Kong, jamais une base ni un service directement.
- Une petite API (`dashboard-api`) rassemble les flux Spark, le stock, le Data Lake et Prometheus : l'interface n'a aucune logique de données.
- Les onglets visibles dépendent du rôle (le responsable catalogue en voit trois). Cela ne remplace pas les contrôles côté serveur.
- Les vues en direct se rafraîchissent chaque seconde ; une boutique permet à un client de s'inscrire, de commander et de voir ses commandes.
- Le formulaire de commande affiche avant validation le stock actuel, ce qu'il en restera et si l'alerte « rupture proche » est attendue.
- L'onglet Observabilité intègre le tableau Grafana (iframe) sous l'état des services : voir ADR-011 pour le compromis de sécurité.
- Aucun chiffre n'est écrit à la main : tout vient des bases, des API ou de Kafka.

## Conséquences

- Les interfaces très riches (glisser-déposer, animations) seraient plus difficiles avec Dash.
- Les tests de l'interface vérifient les fonctions de transformation et la construction de la mise en page, pas les clics du navigateur ; le parcours par clics a été vérifié à la main sur la pile réelle.
