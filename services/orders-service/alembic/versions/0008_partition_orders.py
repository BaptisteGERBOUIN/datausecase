from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

MONTHS = [f"{year}-{month:02d}" for year in (2026, 2027) for month in range(1, 13)]
COLUMNS = "id, customer_id, status, total_cents, created_at, idempotency_key, failure_reason"
STATUSES = (
    "'en_attente', 'payee', 'en_preparation', 'livree', 'paiement_echec', 'annulee', 'compensation_en_attente'"
)
TABLE = f"""
    CREATE TABLE orders.orders (
        id              integer     NOT NULL DEFAULT nextval('orders.orders_id_seq'),
        customer_id     integer     NOT NULL REFERENCES orders.customers (id),
        status          text        NOT NULL CONSTRAINT orders_status_check CHECK (status IN ({STATUSES})),
        total_cents     integer     NOT NULL CHECK (total_cents >= 0),
        created_at      timestamptz NOT NULL DEFAULT now(),
        idempotency_key text,
        failure_reason  text,
"""
INDEXES = [
    "CREATE INDEX idx_orders_created ON orders.orders (created_at DESC, id DESC)",
    "CREATE INDEX idx_orders_status_created ON orders.orders (status, created_at DESC, id DESC)",
    "CREATE INDEX idx_orders_customer_created ON orders.orders (customer_id, created_at DESC, id DESC)",
]
READER_GRANT = """
    DO $$
    BEGIN
        IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'lakehouse_reader') THEN
            GRANT SELECT ON orders.orders TO lakehouse_reader;
        END IF;
    END
    $$
"""


def next_month(month: str) -> str:
    year, number = (int(part) for part in month.split("-"))
    return f"{year + number // 12}-{number % 12 + 1:02d}"


def set_aside(old_name: str) -> None:
    op.execute("ALTER SEQUENCE orders.orders_id_seq OWNED BY NONE")
    op.execute(f"ALTER TABLE orders.orders RENAME TO {old_name}")
    op.execute(f"ALTER TABLE orders.{old_name} DROP CONSTRAINT orders_pkey")
    for name in ("idx_orders_created", "idx_orders_status_created", "idx_orders_customer_created"):
        op.execute(f"DROP INDEX orders.{name}")


def move_rows(old_name: str) -> None:
    op.execute(f"INSERT INTO orders.orders ({COLUMNS}) SELECT {COLUMNS} FROM orders.{old_name}")
    op.execute(f"DROP TABLE orders.{old_name}")
    op.execute("ALTER SEQUENCE orders.orders_id_seq OWNED BY orders.orders.id")
    for statement in INDEXES:
        op.execute(statement)
    op.execute(READER_GRANT)


def upgrade() -> None:
    op.execute("ALTER TABLE orders.order_items DROP CONSTRAINT order_items_order_id_fkey")
    set_aside("orders_unpartitioned")
    op.execute("ALTER TABLE orders.orders_unpartitioned DROP CONSTRAINT orders_idempotency_key_key")
    op.execute(TABLE + "        PRIMARY KEY (id, created_at)\n    ) PARTITION BY RANGE (created_at)")
    for month in MONTHS:
        op.execute(
            f"CREATE TABLE orders.orders_{month.replace('-', '_')} PARTITION OF orders.orders "
            f"FOR VALUES FROM ('{month}-01') TO ('{next_month(month)}-01')"
        )
    op.execute("CREATE TABLE orders.orders_default PARTITION OF orders.orders DEFAULT")
    op.execute("CREATE TABLE orders.order_keys (order_id integer PRIMARY KEY, idempotency_key text UNIQUE)")
    op.execute("""
        CREATE FUNCTION orders.register_order_key() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            INSERT INTO orders.order_keys (order_id, idempotency_key) VALUES (NEW.id, NEW.idempotency_key);
            RETURN NEW;
        END
        $$
    """)
    op.execute(
        "CREATE TRIGGER orders_register_key AFTER INSERT ON orders.orders "
        "FOR EACH ROW EXECUTE FUNCTION orders.register_order_key()"
    )
    move_rows("orders_unpartitioned")
    op.execute("CREATE INDEX idx_orders_idempotency ON orders.orders (idempotency_key)")
    op.execute(
        "ALTER TABLE orders.order_items ADD CONSTRAINT order_items_order_id_fkey "
        "FOREIGN KEY (order_id) REFERENCES orders.order_keys (order_id)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE orders.order_items DROP CONSTRAINT order_items_order_id_fkey")
    op.execute("DROP TRIGGER orders_register_key ON orders.orders")
    op.execute("DROP INDEX orders.idx_orders_idempotency")
    set_aside("orders_partitioned")
    op.execute(TABLE + "        CONSTRAINT orders_pkey PRIMARY KEY (id),\n"
               "        CONSTRAINT orders_idempotency_key_key UNIQUE (idempotency_key)\n    )")
    move_rows("orders_partitioned")
    op.execute("DROP FUNCTION orders.register_order_key()")
    op.execute("DROP TABLE orders.order_keys")
    op.execute(
        "ALTER TABLE orders.order_items ADD CONSTRAINT order_items_order_id_fkey "
        "FOREIGN KEY (order_id) REFERENCES orders.orders (id)"
    )
