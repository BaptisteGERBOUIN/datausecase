// =====================================================================
// Market — compte MongoDB du catalog-service
//
// Exécuté automatiquement par l'image officielle mongo (docker-compose monte
// ce dossier dans /docker-entrypoint-initdb.d), UNE SEULE FOIS : quand le
// volume mongo_data est vide. Pour le rejouer : docker compose down -v.
//
// Le préfixe "00_" le fait passer avant les autres scripts du dossier
// (ex. le futur init.js qui créera la collection catalog).
// =====================================================================

// Se placer dans la base "market" (le compte y sera rattaché : authSource=market)
const market = db.getSiblingDB("market");

market.createUser({
  user: "catalog_svc",
  // Mot de passe lu dans l'environnement du conteneur (vient du .env).
  // process.env fonctionne car mongosh tourne sur Node.js.
  pwd: process.env.CATALOG_SVC_PASSWORD,
  // Moindre droit : lire/écrire dans "market" uniquement, aucun droit d'administration
  roles: [{ role: "readWrite", db: "market" }],
});

print("Utilisateur catalog_svc créé.");
