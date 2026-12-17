# ADR-007 — Authentification : JWT et RBAC

**Statut :** acceptée

## Contexte

Toutes les API demandent une identification. Il y a des personnes (administrateur, analyste, responsable catalogue, logistique, client) et des services qui s'appellent entre eux. Le sujet interdit les mots de passe dans le dépôt.

## Options

| Option | Forces | Faiblesses |
|---|---|---|
| **JWT signé, courte durée, plus un jeton de renouvellement** | Pas de session côté serveur ; chaque service vérifie seul ; Kong peut le contrôler | Un jeton émis ne peut pas être annulé avant son expiration |
| Sessions côté serveur | Révocation immédiate | État partagé à gérer, un appel de plus par requête |
| OAuth2 avec un fournisseur externe | Standard, délégation | Trop lourd pour un projet de cette taille |

## Décision

- Connexion `POST /v1/auth/login` : un JWT de 15 minutes (`sub`, `roles`, `exp`, rien de sensible) et un jeton de renouvellement de 7 jours. Mots de passe hachés avec bcrypt.
- **RBAC** : rôles `admin`, `analyst`, `catalog_manager`, `logistics`, `customer`, `service_account`. Un contrôle réutilisable `require_role` (moindre droit) ; chaque 401 et 403 est journalisé.
- Entre services : compte technique `service_account` ; le service envoie sa clé d'API fixe dans l'en-tête `X-API-Key` et les autres services lui donnent le rôle limité `service_account`.
- Inscription : toujours le rôle `customer`, jamais un rôle choisi par le client. L'identité du client vient du jeton, pas de la requête ; lire la commande d'un autre renvoie 404.
- Secrets et mots de passe de démonstration dans `.env`, jamais dans le dépôt.

## Conséquences

- Limites assumées : pas de révocation d'un jeton émis ; clé HS256 partagée (RS256 avec clé publique serait plus sûr) ; pas de vérification de l'email à l'inscription.
- Un JWT est signé, pas chiffré : on n'y met aucune donnée sensible.
