"""Données de démo : 2 entrepôts et le stock des 5 premiers produits.

Calibrage pour les scénarios de démo (STARTER.md §10) :
- Entrepôt Paris rempli à 85 % (85 / 100) : un réassort le fait passer au-delà de 90 % (scénario 4).
- Produit 2 = produit « star » à stock bas (3 unités) : alerte de rupture (scénario 3).
Les product_id 1 à 5 devront correspondre aux 5 produits du catalogue MongoDB.

ON CONFLICT DO NOTHING : rejouable sans doublon, et ne touche pas une ligne déjà modifiée.

Revision ID: 0003
Revises: 0002
"""
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        INSERT INTO inventory.warehouses (id, name, capacity_units) VALUES
            (1, 'Entrepôt Paris', 100),
            (2, 'Entrepôt Lyon', 200)
        ON CONFLICT (id) DO NOTHING;
    """)
    # id fixés à la main : on recale le compteur "serial" pour les prochains INSERT
    op.execute("SELECT setval('inventory.warehouses_id_seq', (SELECT MAX(id) FROM inventory.warehouses))")

    op.execute("""
        INSERT INTO inventory.stock (product_id, warehouse_id, quantity) VALUES
            (1, 1, 10),   -- produit > 200 € (paiement refusé)
            (2, 2,  3),   -- produit star, stock bas (alerte rupture)
            (3, 1, 30),
            (4, 1, 25),
            (5, 1, 20)    -- Paris : 10 + 30 + 25 + 20 = 85 / 100
        ON CONFLICT (product_id) DO NOTHING;
    """)


def downgrade() -> None:
    op.execute("DELETE FROM inventory.stock WHERE product_id BETWEEN 1 AND 5")
    op.execute("DELETE FROM inventory.warehouses WHERE id IN (1, 2)")
