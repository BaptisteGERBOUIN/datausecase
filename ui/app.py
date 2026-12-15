import json
import os
import secrets
import uuid

from dash import ALL, Dash, Input, Output, State, ctx, dcc, html, no_update

import api
import views

CATEGORIES = ["casque", "enceinte", "souris", "chargeur", "cable"]
STAFF = ("admin", "catalog_manager", "analyst", "logistics")
ROLES = [*STAFF, "customer"]
EVERYONE = STAFF
TABS = {
    "overview": ("Vue d'ensemble", EVERYONE),
    "orders": ("Commandes", ("admin", "analyst", "logistics")),
    "catalog": ("Catalogue", EVERYONE),
    "logistics": ("Logistique", ("admin", "analyst", "logistics")),
    "health": ("Observabilité", EVERYONE),
    "access": ("Accès et rôles", ("admin",)),
    "shop": ("Boutique", ("customer",)),
    "mine": ("Mes commandes", ("customer",)),
}
RIGHTS = [
    ("Lire toutes les commandes", ("admin", "analyst", "logistics")),
    ("Lire ses propres commandes", ("admin", "analyst", "logistics", "customer")),
    ("Créer une commande", ("admin", "customer")),
    ("Préparer et livrer", ("admin", "logistics")),
    ("Lire le catalogue", tuple(ROLES)),
    ("Modifier le catalogue", ("admin", "catalog_manager")),
    ("Lire les entrepôts", ("admin", "analyst", "logistics")),
    ("Modifier le stock", ("admin", "logistics")),
    ("Lire le tableau de bord", EVERYONE),
    ("Gérer les accès", ("admin",)),
]
PRODUCTS = "query($category: String, $search: String) { products(category: $category, search: $search, includeInactive: true) { productId name category priceCents status attributes } }"
GRAFANA_URL = os.environ.get("GRAFANA_PUBLIC_URL", "http://localhost:3000")
STOCK_ALERT_THRESHOLD = int(os.environ.get("STOCK_THRESHOLD", "3"))
REFRESH_MS = 10_000
LIVE_MS = 1_000
LIVE_TABS = ("overview", "logistics")

app = Dash(__name__, title="Market", suppress_callback_exceptions=True, update_title=None)
server = app.server


def empty_cart():
    return {"key": str(uuid.uuid4()), "items": {}}


def layout():
    return html.Div([
        dcc.Store(id="sid", storage_type="session"),
        dcc.Store(id="visitor", storage_type="session", data=f"s-{secrets.randbelow(10**9):09d}"),
        dcc.Store(id="cart", storage_type="session", data=empty_cart()),
        html.Div(id="root"),
    ])


app.layout = layout


def allowed(sid, roles):
    current = api.session(sid)
    return bool(current and set(current["roles"]) & set(roles))


def field(label, component):
    wrapper = html.Label if isinstance(component, dcc.Input) else html.Div
    return wrapper([html.Span(label), component], className="field")


def login_card():
    return views.card(
        "Se connecter",
        html.Div(
            [
                field("Email", dcc.Input(id="email", type="email", autoComplete="username")),
                field("Mot de passe", dcc.Input(id="password", type="password", autoComplete="current-password", n_submit=0)),
                html.Button("Se connecter", id="login", n_clicks=0),
                html.Div(id="login-error"),
            ],
            className="stack",
        ),
    )


def register_card():
    return views.card(
        "Créer un compte client",
        html.Div(
            [
                field("Nom", dcc.Input(id="register-name", type="text", autoComplete="name")),
                field("Adresse email", dcc.Input(id="register-email", type="email", autoComplete="email")),
                field("Choisir un mot de passe", dcc.Input(id="register-password", type="password", autoComplete="new-password")),
                html.Button("Créer mon compte", id="register", n_clicks=0),
                html.Div(id="register-error"),
            ],
            className="stack",
        ),
    )


def storefront(*side):
    cart = views.card(
        "Panier",
        html.Div(id="cart-content"),
        html.Div(
            [
                html.Button("Commander", id="cart-order", n_clicks=0),
                html.Button("Vider", id="cart-clear", n_clicks=0, className="ghost"),
            ],
            className="form",
        ),
    )
    return html.Div(
        [
            html.Div([
                field("Catégorie", dcc.Dropdown(id="shop-category", options=CATEGORIES, placeholder="Toutes")),
                html.Div(id="shop-products"),
            ]),
            html.Div([html.Div(id="shop-message"), cart, *side]),
        ],
        className="storefront",
    )


def public_page():
    return html.Main([html.H1("Market"), storefront(login_card(), register_card())])


def shell(current):
    tabs = [{"label": label, "value": key} for key, (label, roles) in TABS.items() if set(current["roles"]) & set(roles)]
    return html.Div(
        [
            html.Aside(
                [
                    html.H2("Market"),
                    dcc.RadioItems(id="tab", options=tabs, value=tabs[0]["value"] if tabs else None, className="nav"),
                    html.Div([html.Div(current["email"]), html.Div(", ".join(current["roles"]), className="role")], className="who"),
                    html.Button("Se déconnecter", id="logout", n_clicks=0, className="ghost"),
                ]
            ),
            html.Main(id="page"),
        ],
        className="shell",
    )


def live(name):
    return [dcc.Loading(html.Div(id=f"{name}-content"), delay_show=800), dcc.Interval(id=f"tick-{name}", interval=LIVE_MS if name in LIVE_TABS else REFRESH_MS)]


def grafana_frame():
    return html.Iframe(src=f"{GRAFANA_URL}/d/market?kiosk&refresh=5s", className="grafana")


def orders_page(sid):
    forms = []
    if allowed(sid, ("admin",)):
        forms.append(
            views.card(
                "Passer une commande",
                html.Div(
                    [
                        field("N° client", dcc.Input(id="order-customer", type="number", min=1, value=1)),
                        field("Produit", dcc.Dropdown(id="order-product")),
                        field("Quantité", dcc.Input(id="order-quantity", type="number", min=1, value=1)),
                        html.Button("Commander", id="order-create", n_clicks=0),
                    ],
                    className="form",
                ),
                html.Div(id="order-stock"),
            )
        )
    if allowed(sid, ("admin", "logistics")):
        forms.append(
            views.card(
                "Préparation et livraison",
                html.Div(
                    [
                        field("Commande", dcc.Dropdown(id="advance-order")),
                        html.Button("Étape suivante", id="advance", n_clicks=0),
                    ],
                    className="form",
                ),
            )
        )
    return [
        html.H1("Commandes"),
        html.Div(forms, className="grid two"),
        html.Div(id="order-message"),
        views.card("Commandes récentes", *live("orders")),
    ]


def catalog_page(sid):
    page = [
        html.H1("Catalogue"),
        field("Catégorie", dcc.Dropdown(id="category", options=CATEGORIES, placeholder="Toutes")),
        field("Recherche", dcc.Input(id="search", type="text", debounce=True, placeholder="Un mot du nom ou de la catégorie")),
        html.Div(id="catalog-message"),
    ]
    if allowed(sid, ("admin", "catalog_manager")):
        create = views.card(
            "Créer un produit",
            html.Div(
                [
                    field("Nom", dcc.Input(id="new-name", type="text")),
                    field("Catégorie", dcc.Dropdown(id="new-category", options=CATEGORIES)),
                    field("Prix (€)", dcc.Input(id="new-price", type="number", min=0, step=0.01)),
                    field("Attributs (JSON)", dcc.Input(id="new-attributes", type="text", placeholder='{"couleur": "noir"}')),
                    html.Button("Créer", id="product-create", n_clicks=0),
                ],
                className="form",
            ),
        )
        change = views.card(
            "Modifier, archiver, supprimer",
            html.Div(
                [
                    field("Produit", dcc.Dropdown(id="edit-product")),
                    field("Nouveau nom", dcc.Input(id="edit-name", type="text")),
                    field("Nouveau prix (€)", dcc.Input(id="edit-price", type="number", min=0, step=0.01)),
                    field("Nouveaux attributs (JSON)", dcc.Input(id="edit-attributes", type="text")),
                    html.Button("Enregistrer", id="product-update", n_clicks=0),
                    html.Button("Archiver", id="product-archive", n_clicks=0, className="ghost"),
                    dcc.ConfirmDialogProvider(
                        html.Button("Supprimer", className="danger"),
                        id="product-delete",
                        message="Supprimer définitivement ce produit ?",
                    ),
                ],
                className="form",
            ),
        )
        page.append(html.Div([create, change], className="grid two"))
    page.append(views.card("Fiches produits", dcc.Loading(html.Div(id="catalog-content"))))
    return page


def access_page():
    matrix = views.table(
        ["Action", *ROLES],
        [[action, *["✓" if role in roles else "—" for role in ROLES]] for action, roles in RIGHTS],
    )
    create = views.card(
        "Créer un utilisateur",
        html.Div(
            [
                field("Email", dcc.Input(id="user-email", type="email")),
                field("Mot de passe", dcc.Input(id="user-password", type="password", autoComplete="new-password")),
                field("Rôles", dcc.Dropdown(id="user-roles", options=ROLES, multi=True)),
                html.Button("Créer", id="user-create", n_clicks=0),
            ],
            className="form",
        ),
    )
    assign = views.card(
        "Ajouter un rôle",
        html.Div(
            [
                field("N° utilisateur", dcc.Input(id="role-user", type="number", min=1)),
                field("Rôle", dcc.Dropdown(id="role-name", options=ROLES)),
                html.Button("Ajouter", id="role-add", n_clicks=0),
            ],
            className="form",
        ),
    )
    return [
        html.H1("Accès et rôles"),
        views.card("Matrice des droits", matrix),
        html.Div(id="access-message"),
        html.Div([create, assign], className="grid two"),
    ]


@app.callback(Output("root", "children"), Input("sid", "data"))
def render_root(sid):
    current = api.session(sid)
    return shell(current) if current else public_page()


@app.callback(
    Output("sid", "data"),
    Output("login-error", "children"),
    Input("login", "n_clicks"),
    Input("password", "n_submit"),
    State("email", "value"),
    State("password", "value"),
    prevent_initial_call=True,
)
def do_login(clicks, submits, email, password):
    if not (clicks or submits):
        return no_update, no_update
    if not email or not password:
        return no_update, views.message("Saisissez l'email et le mot de passe.", "bad")
    try:
        return api.login(email, password), None
    except api.ApiError as error:
        return no_update, views.message(str(error), "bad")


@app.callback(
    Output("sid", "data", allow_duplicate=True),
    Input("logout", "n_clicks"),
    State("sid", "data"),
    prevent_initial_call=True,
)
def do_logout(clicks, sid):
    if not clicks:
        return no_update
    api.logout(sid)
    return None


@app.callback(Output("page", "children"), Input("tab", "value"), State("sid", "data"))
def render_page(tab, sid):
    if tab not in TABS or not allowed(sid, TABS[tab][1]):
        return views.message("Accès refusé.", "bad")
    if tab == "orders":
        return orders_page(sid)
    if tab == "catalog":
        return catalog_page(sid)
    if tab == "access":
        return access_page()
    if tab == "shop":
        return [html.H1("Boutique"), storefront()]
    if tab == "health":
        return [html.H1("Observabilité"), *live(tab), views.card("Graphiques Grafana", grafana_frame())]
    return [html.H1(TABS[tab][0]), *live(tab)]


def show(sid, path, view):
    try:
        return view(api.call(sid, "GET", path))
    except api.ApiError as error:
        return views.message(str(error), "bad")


@app.callback(Output("overview-content", "children"), Input("tick-overview", "n_intervals"), State("sid", "data"))
def refresh_overview(tick, sid):
    return show(sid, "/v1/dashboard/summary", views.overview)


@app.callback(Output("logistics-content", "children"), Input("tick-logistics", "n_intervals"), State("sid", "data"))
def refresh_logistics(tick, sid):
    return show(sid, "/v1/dashboard/logistics", views.logistics)


@app.callback(Output("health-content", "children"), Input("tick-health", "n_intervals"), State("sid", "data"))
def refresh_health(tick, sid):
    return show(sid, "/v1/dashboard/health", views.platform)


@app.callback(
    Output("orders-content", "children"),
    Output("advance-order", "options"),
    Input("tick-orders", "n_intervals"),
    Input("order-message", "children"),
    State("sid", "data"),
)
def refresh_orders(tick, last_action, sid):
    try:
        orders = api.call(sid, "GET", "/v1/orders?limit=50")
    except api.ApiError as error:
        return views.message(str(error), "bad"), []
    following = {"payee": "en préparation", "en_preparation": "livrée"}
    options = [
        {"label": f"{o['reference']} → {following[o['status']]}", "value": f"{o['id']}:{o['status']}"}
        for o in orders
        if o["status"] in following
    ]
    return views.order_table(orders), options


@app.callback(Output("order-product", "options"), Input("order-create", "id"), State("sid", "data"))
def order_products(button, sid):
    try:
        products = api.graphql(sid, "{ products { productId name priceCents } }")["products"]
    except api.ApiError:
        return []
    return [{"label": f"{p['name']} ({views.money(p['priceCents'])})", "value": p["productId"]} for p in products]


@app.callback(
    Output("order-stock", "children"),
    Input("order-product", "value"),
    Input("order-quantity", "value"),
    Input("order-message", "children"),
    State("sid", "data"),
)
def show_stock(product, quantity, last_action, sid):
    if not product:
        return None
    try:
        stock = api.call(sid, "GET", f"/v1/inventory/{product}")
    except api.ApiError as error:
        return views.message(str(error), "bad")
    text, tone = views.stock_forecast(stock["quantity"], quantity or 1, STOCK_ALERT_THRESHOLD)
    return views.message(f"{text} Entrepôt {stock['warehouse_id']}.", tone)


@app.callback(
    Output("order-message", "children"),
    Input("order-create", "n_clicks"),
    State("order-customer", "value"),
    State("order-product", "value"),
    State("order-quantity", "value"),
    State("sid", "data"),
    prevent_initial_call=True,
)
def place_order(clicks, customer, product, quantity, sid):
    if not clicks:
        return no_update
    if not (customer and product and quantity):
        return views.message("Renseignez le client, le produit et la quantité.", "bad")
    try:
        order = api.create_order(sid, customer, product, quantity)
    except api.ApiError as error:
        return views.message(str(error), "bad")
    label, tone = views.ORDER_STATUS[order["status"]]
    reason = f" ({order['failure_reason']})" if order.get("failure_reason") else ""
    return views.message(f"{order['reference']} : {label}{reason}", tone)


@app.callback(
    Output("order-message", "children", allow_duplicate=True),
    Input("advance", "n_clicks"),
    State("advance-order", "value"),
    State("sid", "data"),
    prevent_initial_call=True,
)
def advance_order(clicks, choice, sid):
    if not clicks:
        return no_update
    if not choice:
        return views.message("Choisissez une commande.", "bad")
    order_id, status = choice.split(":")
    target = "en_preparation" if status == "payee" else "livree"
    try:
        order = api.call(sid, "PATCH", f"/v1/orders/{order_id}/status", json={"status": target})
    except api.ApiError as error:
        return views.message(str(error), "bad")
    return views.message(f"{order['reference']} : {views.ORDER_STATUS[order['status']][0]}")


@app.callback(
    Output("catalog-content", "children"),
    Output("edit-product", "options"),
    Input("category", "value"),
    Input("search", "value"),
    Input("catalog-message", "children"),
    State("sid", "data"),
)
def refresh_catalog(category, search, last_action, sid):
    try:
        products = api.graphql(sid, PRODUCTS, {"category": category, "search": search or None})["products"]
        stock = api.call(sid, "GET", "/v1/inventory")
    except api.ApiError as error:
        return views.message(str(error), "bad"), []
    options = [{"label": f"{p['productId']} - {p['name']}", "value": p["productId"]} for p in products]
    return views.product_table(products, stock), options


def parse_attributes(text):
    if not text or not text.strip():
        return None
    try:
        value = json.loads(text)
    except ValueError:
        raise api.ApiError('Les attributs doivent être en JSON, par exemple {"couleur": "noir"}.')
    if not isinstance(value, dict):
        raise api.ApiError("Les attributs doivent être un objet JSON.")
    return value


def cents(price):
    return None if price is None else round(float(price) * 100)


@app.callback(
    Output("catalog-message", "children"),
    Input("product-create", "n_clicks"),
    State("new-name", "value"),
    State("new-category", "value"),
    State("new-price", "value"),
    State("new-attributes", "value"),
    State("sid", "data"),
    prevent_initial_call=True,
)
def create_product(clicks, name, category, price, attributes, sid):
    if not clicks:
        return no_update
    if not name or not category or price is None:
        return views.message("Renseignez le nom, la catégorie et le prix.", "bad")
    try:
        fields = {"name": name, "category": category, "priceCents": cents(price),
                  "attributes": parse_attributes(attributes) or {}}
        created = api.graphql(
            sid, "mutation($input: ProductInput!) { createProduct(input: $input) { productId name } }", {"input": fields}
        )["createProduct"]
    except api.ApiError as error:
        return views.message(str(error), "bad")
    return views.message(f"Produit {created['productId']} créé : {created['name']}")


@app.callback(
    Output("catalog-message", "children", allow_duplicate=True),
    Input("product-update", "n_clicks"),
    Input("product-archive", "n_clicks"),
    Input("product-delete", "submit_n_clicks"),
    State("edit-product", "value"),
    State("edit-name", "value"),
    State("edit-price", "value"),
    State("edit-attributes", "value"),
    State("sid", "data"),
    prevent_initial_call=True,
)
def change_product(update, archive, delete, product_id, name, price, attributes, sid):
    if not ctx.triggered or not ctx.triggered[0]["value"]:
        return no_update
    if not product_id:
        return views.message("Choisissez un produit.", "bad")
    variables = {"id": product_id}
    try:
        if ctx.triggered_id == "product-update":
            changes = {"name": name or None, "priceCents": cents(price), "attributes": parse_attributes(attributes)}
            variables["changes"] = {key: value for key, value in changes.items() if value is not None}
            api.graphql(sid, "mutation($id: Int!, $changes: ProductUpdate!) { updateProduct(productId: $id, changes: $changes) { productId } }", variables)
            return views.message(f"Produit {product_id} modifié")
        if ctx.triggered_id == "product-archive":
            api.graphql(sid, "mutation($id: Int!) { archiveProduct(productId: $id) { productId } }", variables)
            return views.message(f"Produit {product_id} archivé")
        api.graphql(sid, "mutation($id: Int!) { deleteProduct(productId: $id) }", variables)
        return views.message(f"Produit {product_id} supprimé")
    except api.ApiError as error:
        return views.message(str(error), "bad")


@app.callback(
    Output("access-message", "children"),
    Input("user-create", "n_clicks"),
    State("user-email", "value"),
    State("user-password", "value"),
    State("user-roles", "value"),
    State("sid", "data"),
    prevent_initial_call=True,
)
def create_user(clicks, email, password, roles, sid):
    if not clicks:
        return no_update
    if not (email and password and roles):
        return views.message("Renseignez l'email, le mot de passe et au moins un rôle.", "bad")
    try:
        user = api.call(sid, "POST", "/v1/admin/users", json={"email": email, "password": password, "roles": roles})
    except api.ApiError as error:
        return views.message(str(error), "bad")
    return views.message(f"Utilisateur créé (n° {user.get('id', '?')}) : {email}")


@app.callback(
    Output("access-message", "children", allow_duplicate=True),
    Input("role-add", "n_clicks"),
    State("role-user", "value"),
    State("role-name", "value"),
    State("sid", "data"),
    prevent_initial_call=True,
)
def add_role(clicks, user_id, role, sid):
    if not clicks:
        return no_update
    if not (user_id and role):
        return views.message("Renseignez le numéro d'utilisateur et le rôle.", "bad")
    try:
        api.call(sid, "POST", "/v1/admin/roles", json={"user_id": user_id, "role": role})
    except api.ApiError as error:
        return views.message(str(error), "bad")
    return views.message(f"Rôle {role} ajouté à l'utilisateur {user_id}")


@app.callback(Output("cart", "data", allow_duplicate=True), Input("logout", "n_clicks"), prevent_initial_call=True)
def forget_cart(clicks):
    return empty_cart() if clicks else no_update


@app.callback(
    Output("sid", "data", allow_duplicate=True),
    Output("register-error", "children"),
    Input("register", "n_clicks"),
    State("register-name", "value"),
    State("register-email", "value"),
    State("register-password", "value"),
    prevent_initial_call=True,
)
def do_register(clicks, name, email, password):
    if not clicks:
        return no_update, no_update
    if not (name and email and password):
        return no_update, views.message("Renseignez le nom, l'email et le mot de passe.", "bad")
    if len(password) < 8:
        return no_update, views.message("Le mot de passe doit faire au moins 8 caractères.", "bad")
    try:
        return api.register(name, email, password), None
    except api.ApiError as error:
        return no_update, views.message(str(error), "bad")


@app.callback(Output("shop-products", "children"), Input("shop-category", "value"), State("visitor", "data"))
def show_shop(category, visitor):
    try:
        products = api.public_catalog()
    except api.ApiError as error:
        return views.message(str(error), "bad")
    api.track({"type": "page_view", "session_id": visitor, "page": "home"})
    return views.product_cards([p for p in products if not category or p["category"] == category])


@app.callback(Output("cart-content", "children"), Input("cart", "data"))
def show_cart(cart):
    return views.cart_lines(cart)


@app.callback(
    Output("cart", "data"),
    Input({"type": "add", "product": ALL}, "n_clicks"),
    State("cart", "data"),
    State("visitor", "data"),
    prevent_initial_call=True,
)
def add_to_cart(clicks, cart, visitor):
    if not ctx.triggered or not ctx.triggered[0]["value"]:
        return no_update
    product_id = ctx.triggered_id["product"]
    product = next((p for p in api.public_catalog() if p["productId"] == product_id), None)
    if product is None:
        return no_update
    items = dict((cart or {}).get("items") or {})
    quantity = items.get(str(product_id), {}).get("quantity", 0) + 1
    items[str(product_id)] = {"name": product["name"], "price": product["priceCents"], "quantity": quantity}
    api.track({"type": "add_to_cart", "session_id": visitor, "product_id": product_id, "quantity": 1})
    return {"key": str(uuid.uuid4()), "items": items}


@app.callback(Output("cart", "data", allow_duplicate=True), Input("cart-clear", "n_clicks"), prevent_initial_call=True)
def clear_cart(clicks):
    return empty_cart() if clicks else no_update


@app.callback(
    Output("shop-message", "children"),
    Output("cart", "data", allow_duplicate=True),
    Input("cart-order", "n_clicks"),
    State("cart", "data"),
    State("visitor", "data"),
    State("sid", "data"),
    prevent_initial_call=True,
)
def order_cart(clicks, cart, visitor, sid):
    if not clicks:
        return no_update, no_update
    if not (cart or {}).get("items"):
        return views.message("Votre panier est vide.", "bad"), no_update
    if not api.session(sid):
        return views.message("Connectez-vous ou créez un compte pour commander.", "warn"), no_update
    items = [{"product_id": int(key), "quantity": line["quantity"]} for key, line in cart["items"].items()]
    try:
        order = api.order_cart(sid, items, cart["key"], visitor)
    except api.ApiError as error:
        return views.message(str(error), "bad"), no_update
    label, tone = views.ORDER_STATUS[order["status"]]
    reason = f" ({order['failure_reason']})" if order.get("failure_reason") else ""
    kept = empty_cart() if order["status"] == "payee" else {**cart, "key": str(uuid.uuid4())}
    return views.message(f"{order['reference']} : {label}{reason}", tone), kept


@app.callback(Output("mine-content", "children"), Input("tick-mine", "n_intervals"), State("sid", "data"))
def refresh_mine(tick, sid):
    try:
        orders = api.call(sid, "GET", "/v1/orders?limit=50")
        names = {p["productId"]: p["name"] for p in api.public_catalog()}
    except api.ApiError as error:
        return views.message(str(error), "bad")
    return views.my_orders(orders, names)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050)
