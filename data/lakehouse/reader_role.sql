DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'lakehouse_reader') THEN
    CREATE ROLE lakehouse_reader LOGIN;
  END IF;
END
$$;

ALTER ROLE lakehouse_reader PASSWORD :'password';

GRANT USAGE ON SCHEMA orders, inventory, payments TO lakehouse_reader;
GRANT SELECT ON orders.orders, orders.order_items, orders.customers TO lakehouse_reader;
GRANT SELECT ON inventory.stock, inventory.warehouses TO lakehouse_reader;
GRANT SELECT ON payments.payments TO lakehouse_reader;
