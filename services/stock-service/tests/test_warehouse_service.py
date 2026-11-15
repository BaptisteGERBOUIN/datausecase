"""Tests de la règle métier "taux de remplissage" (sans base de données)."""
from app.services.warehouse_service import compute_fill_rate


def test_fill_rate_normal():
    assert compute_fill_rate(85, 100) == 0.85


def test_fill_rate_entrepot_vide():
    assert compute_fill_rate(0, 100) == 0.0


def test_fill_rate_capacite_zero_ne_plante_pas():
    # Une division par zéro ferait planter toute la route /v1/warehouses
    assert compute_fill_rate(10, 0) == 0.0


def test_fill_rate_au_dela_de_100_pourcent():
    # Possible après un gros réassort : c'est justement ce qui déclenche l'alerte
    assert compute_fill_rate(120, 100) == 1.2
