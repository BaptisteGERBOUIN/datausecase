const validator = {
  $jsonSchema: {
    bsonType: "object",
    required: ["product_id", "name", "category", "price_cents", "status", "attributes"],
    properties: {
      product_id: { bsonType: ["int", "long"], minimum: 1 },
      name: { bsonType: "string", minLength: 1 },
      category: { enum: ["casque", "enceinte", "souris", "chargeur", "cable"] },
      price_cents: { bsonType: ["int", "long"], minimum: 0 },
      status: { enum: ["active", "inactive"] },
      attributes: { bsonType: "object" },
    },
  },
};

if (!db.getCollectionNames().includes("catalog")) {
  db.createCollection("catalog", { validator: validator });
}

db.catalog.createIndex({ product_id: 1 }, { unique: true });
db.catalog.createIndex({ category: 1, status: 1 });
db.catalog.createIndex({ name: "text", category: "text" }, { name: "catalog_text", default_language: "french" });

const products = [
  {"product_id": 1, "name": "Casque Aria Pro", "category": "casque", "price_cents": 24990, "status": "active", "attributes": {"autonomie_h": 40, "reduction_bruit": true}},
  {"product_id": 2, "name": "Souris gaming Viper", "category": "souris", "price_cents": 5990, "status": "active", "attributes": {"dpi": 26000, "sans_fil": true}},
  {"product_id": 3, "name": "Câble USB-C 1 m", "category": "cable", "price_cents": 990, "status": "active", "attributes": {"longueur_m": 1, "connecteur": "USB-C"}},
  {"product_id": 4, "name": "Chargeur 65 W", "category": "chargeur", "price_cents": 3990, "status": "active", "attributes": {"puissance_w": 65, "ports": 2}},
  {"product_id": 5, "name": "Souris bureautique Calm", "category": "souris", "price_cents": 1990, "status": "active", "attributes": {"dpi": 1600, "sans_fil": true}},
  {"product_id": 6, "name": "Casque Studio One", "category": "casque", "price_cents": 8990, "status": "active", "attributes": {"autonomie_h": 25, "reduction_bruit": false}},
  {"product_id": 7, "name": "Écouteurs Loop Sport", "category": "casque", "price_cents": 3990, "status": "active", "attributes": {"autonomie_h": 8, "reduction_bruit": false}},
  {"product_id": 8, "name": "Casque Silence Max", "category": "casque", "price_cents": 32900, "status": "active", "attributes": {"autonomie_h": 35, "reduction_bruit": true}},
  {"product_id": 9, "name": "Enceinte Pocket", "category": "enceinte", "price_cents": 2990, "status": "active", "attributes": {"puissance_w": 5, "etanche": true}},
  {"product_id": 10, "name": "Enceinte Home", "category": "enceinte", "price_cents": 12900, "status": "active", "attributes": {"puissance_w": 40, "etanche": false}},
  {"product_id": 11, "name": "Enceinte Party XL", "category": "enceinte", "price_cents": 27900, "status": "active", "attributes": {"puissance_w": 120, "etanche": true}},
  {"product_id": 12, "name": "Enceinte Mini", "category": "enceinte", "price_cents": 1990, "status": "active", "attributes": {"puissance_w": 3, "etanche": false}},
  {"product_id": 13, "name": "Souris ergonomique", "category": "souris", "price_cents": 4990, "status": "active", "attributes": {"dpi": 4000, "sans_fil": true}},
  {"product_id": 14, "name": "Souris filaire Basic", "category": "souris", "price_cents": 990, "status": "active", "attributes": {"dpi": 1000, "sans_fil": false}},
  {"product_id": 15, "name": "Chargeur 20 W", "category": "chargeur", "price_cents": 1490, "status": "active", "attributes": {"puissance_w": 20, "ports": 1}},
  {"product_id": 16, "name": "Station de charge 140 W", "category": "chargeur", "price_cents": 8990, "status": "active", "attributes": {"puissance_w": 140, "ports": 4}},
  {"product_id": 17, "name": "Chargeur sans fil", "category": "chargeur", "price_cents": 2490, "status": "active", "attributes": {"puissance_w": 15, "ports": 1}},
  {"product_id": 18, "name": "Câble HDMI 2 m", "category": "cable", "price_cents": 1290, "status": "active", "attributes": {"longueur_m": 2, "connecteur": "HDMI"}},
  {"product_id": 19, "name": "Câble Lightning 1 m", "category": "cable", "price_cents": 1490, "status": "active", "attributes": {"longueur_m": 1, "connecteur": "Lightning"}},
  {"product_id": 20, "name": "Câble USB-C 3 m", "category": "cable", "price_cents": 1690, "status": "active", "attributes": {"longueur_m": 3, "connecteur": "USB-C"}},
];

products.forEach((product) => {
  db.catalog.updateOne({ product_id: product.product_id }, { $setOnInsert: product }, { upsert: true });
});

print("Produits dans le catalogue : " + db.catalog.countDocuments());
