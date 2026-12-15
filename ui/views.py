from datetime import datetime
from zoneinfo import ZoneInfo

import plotly.graph_objects as go
from dash import dcc, html

ZONE = ZoneInfo("Europe/Paris")
ACCENT = "#2563EB"
LINE = "#E2E4E9"
MUTED = "#6B7280"

ORDER_STATUS = {
    "en_attente": ("En attente", "mut"),
    "payee": ("Payée", "ok"),
    "en_preparation": ("En préparation", "warn"),
    "livree": ("Livrée", "ok"),
    "paiement_echec": ("Paiement en échec", "bad"),
    "annulee": ("Annulée", "mut"),
    "compensation_en_attente": ("Compensation en attente", "warn"),
}
ALERT_TYPES = {
    "stock_low": "Rupture proche",
    "payment_failed": "Échec de paiement",
    "fraud_suspicion": "Suspicion de fraude",
    "order_spike": "Pic de commandes",
    "abandoned_cart": "Panier abandonné",
    "warehouse_full": "Entrepôt saturé",
}
SEVERITY = {"high": "bad", "medium": "warn", "low": "mut"}
WAREHOUSE_STATUS = {
    "normal": ("Normal", "ok"),
    "saturation_proche": ("Saturation proche", "warn"),
    "alerte": ("Alerte : plus de 90 %", "bad"),
}
HEALTH = {"ok": ("OK", "ok"), "degrade": ("Dégradé", "warn"), "panne": ("En panne", "bad"), "inconnu": ("Inconnu", "mut")}
ICONS = {"ok": "✓", "warn": "▲", "bad": "✕", "mut": "•"}


def money(cents):
    return f"{cents / 100:,.2f} €".replace(",", " ").replace(".", ",")


def count(value):
    return f"{value:,}".replace(",", " ")


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(ZONE).strftime("%d/%m %H:%M")


def badge(label, tone):
    return html.Span(f"{ICONS[tone]} {label}", className=f"badge {tone}")


def table(headers, rows, empty="Aucune donnée"):
    if not rows:
        return html.P(empty, className="mut-text")
    return html.Div(
        html.Table([
            html.Thead(html.Tr([html.Th(header) for header in headers])),
            html.Tbody([html.Tr([html.Td(cell) for cell in row]) for row in rows]),
        ]),
        className="scroll",
    )


def card(title, *children):
    return html.Div([html.H3(title), *children], className="card")


def tile(label, value):
    return html.Div([html.Div(label, className="label"), html.Div(value, className="value")], className="card tile")


def message(text, tone="ok"):
    return html.Div(text, className=f"message {tone}")


def stock_forecast(in_stock, ordered, threshold):
    left = in_stock - ordered
    if left < 0:
        return f"Stock actuel : {in_stock}. La commande de {ordered} sera refusée : stock insuffisant.", "bad"
    if left <= threshold:
        return f"Stock actuel : {in_stock}, il en restera {left}. Alerte « rupture proche » attendue (seuil : {threshold}).", "warn"
    return f"Stock actuel : {in_stock}, il en restera {left}. Aucune alerte attendue.", "ok"


def hourly_figure(hours):
    figure = go.Figure(
        go.Bar(
            x=[f"{row['hour']} h" for row in hours],
            y=[row["orders"] for row in hours],
            marker={"color": ACCENT, "cornerradius": 4},
            hovertemplate="%{x} : %{y} commandes<extra></extra>",
        )
    )
    figure.update_layout(
        height=260,
        margin={"l": 40, "r": 10, "t": 10, "b": 30},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": MUTED},
        bargap=0.3,
        xaxis={"showgrid": False, "linecolor": LINE, "tickangle": 0, "dtick": 3},
        yaxis={"gridcolor": LINE, "rangemode": "tozero", "zeroline": False},
    )
    return figure


def alert_table(alerts):
    rows = [
        [when(a["window_start"]), badge(ALERT_TYPES.get(a["type"], a["type"]), SEVERITY[a["severity"]]), a["message"]]
        for a in alerts
    ]
    return table(["Heure", "Alerte", "Détail"], rows, "Aucune alerte")


def overview(data):
    today = data["today"]
    stock = data["stock"]
    tiles = html.Div(
        [
            tile("Commandes du jour", count(today["orders"])),
            tile("Chiffre d'affaires", money(today["revenue_cents"])),
            tile("Panier moyen", money(today["average_basket_cents"])),
            tile("Taux de rupture", f"{stock['out_of_stock_rate']} %" if stock else "indisponible"),
        ],
        className="grid four",
    )
    if stock:
        low = table(
            ["Produit", "Stock restant", "Entrepôt"],
            [[row["name"], row["quantity"], row["warehouse_id"]] for row in stock["low_stock"]],
            "Aucun produit en tension",
        )
    else:
        low = message("Le stock ou le catalogue ne répond pas.", "warn")
    chart = dcc.Graph(figure=hourly_figure(data["orders_per_hour"]), config={"displayModeBar": False})
    return [
        tiles,
        html.Div([card("Commandes par heure", chart), card("Produits bientôt en rupture", low)], className="grid two"),
        card("Alertes en direct", alert_table(data["alerts"])),
    ]


def product_cards(products):
    if not products:
        return html.P("Aucun produit", className="mut-text")
    return html.Div(
        [
            card(
                product["name"],
                html.P(product["category"], className="mut-text"),
                html.Div(money(product["priceCents"]), className="value"),
                html.P(attributes_text(product["attributes"]), className="mut-text"),
                html.Button("Ajouter au panier", id={"type": "add", "product": product["productId"]}, n_clicks=0),
            )
            for product in products
        ],
        className="grid three",
    )


def cart_lines(cart):
    items = (cart or {}).get("items") or {}
    if not items:
        return html.P("Votre panier est vide.", className="mut-text")
    total = sum(line["price"] * line["quantity"] for line in items.values())
    return [
        table(
            ["Produit", "Qté", "Montant"],
            [[line["name"], line["quantity"], money(line["price"] * line["quantity"])] for line in items.values()],
        ),
        html.Div(f"Total : {money(total)}", className="value"),
    ]


def my_orders(orders, names):
    rows = [
        [
            order["reference"],
            when(order["created_at"]),
            ", ".join(
                f"{line['quantity']} × {names.get(line['product_id'], 'Produit ' + str(line['product_id']))}"
                for line in order["items"]
            ),
            money(order["total_cents"]),
            badge(*ORDER_STATUS[order["status"]]),
        ]
        for order in orders
    ]
    return table(["Référence", "Date", "Articles", "Montant", "Statut"], rows, "Vous n'avez pas encore commandé.")


def order_table(orders):
    rows = [
        [
            order["reference"],
            order["customer_name"],
            money(order["total_cents"]),
            when(order["created_at"]),
            badge(*ORDER_STATUS[order["status"]]),
        ]
        for order in orders
    ]
    return table(["Référence", "Client", "Montant", "Date", "Statut"], rows, "Aucune commande")


def attribute_value(value):
    if isinstance(value, bool):
        return "oui" if value else "non"
    return value


def attributes_text(attributes):
    return ", ".join(f"{key.replace('_', ' ')} : {attribute_value(value)}" for key, value in (attributes or {}).items())


def product_table(products, stock):
    quantities = {row["product_id"]: row["quantity"] for row in stock}
    rows = [
        [
            product["productId"],
            product["name"],
            product["category"],
            money(product["priceCents"]),
            quantities.get(product["productId"], "—"),
            attributes_text(product["attributes"]),
            badge("Actif", "ok") if product["status"] == "ACTIVE" else badge("Archivé", "mut"),
        ]
        for product in products
    ]
    return table(["N°", "Nom", "Catégorie", "Prix", "Stock", "Attributs", "Statut"], rows, "Aucun produit")


def meter(percent, tone):
    return html.Div(html.Div(style={"width": f"{min(percent, 100)}%"}, className=f"fill {tone}"), className="meter")


def logistics(data):
    if data["warehouses"] is None:
        live = [message("Le service Stock ne répond pas.", "warn")]
    else:
        live = [
            card(
                row["name"],
                html.Div(f"{row['fill_percent']} %", className="value"),
                meter(row["fill_percent"], WAREHOUSE_STATUS[row["status"]][1]),
                html.P(f"{count(row['used_units'])} unités sur {count(row['capacity_units'])}", className="mut-text"),
                badge(*WAREHOUSE_STATUS[row["status"]]),
            )
            for row in data["warehouses"]
        ]
    lake = data["lake"]
    if lake:
        history = [
            html.P(f"Dernier passage du pipeline : {when(lake['updated_at'])}", className="mut-text"),
            table(
                ["Jour", "Entrepôt", "Entrées", "Sorties"],
                [[m["event_date"], m["warehouse_id"], count(m["units_in"]), count(m["units_out"])] for m in lake["movements"]],
                "Aucun mouvement",
            ),
        ]
    else:
        history = [message("Data Lake indisponible : lancer docker compose run --rm lakehouse.", "warn")]
    return [
        html.Div(live, className="grid two"),
        card("Alertes de remplissage en direct", alert_table(data["alerts"])),
        card("Mouvements par jour (Data Lake, zone curated)", *history),
    ]


def metric(value, unit):
    return "—" if value is None else f"{value:g} {unit}"


def platform(components):
    return html.Div(
        [
            card(
                item["name"],
                badge(*HEALTH[item["status"]]),
                html.Dl([
                    html.Dt("Temps de réponse (p95)"), html.Dd(metric(item["p95_ms"], "ms")),
                    html.Dt("Taux d'erreur"), html.Dd(metric(item["error_rate"], "%")),
                    html.Dt("Débit"), html.Dd(metric(item["throughput"], "/s")),
                ]),
                html.P(item["detail"], className="mut-text"),
            )
            for item in components
        ],
        className="grid three",
    )
