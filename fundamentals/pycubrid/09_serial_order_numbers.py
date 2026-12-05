"""09_serial_order_numbers.py - Business order IDs with SERIAL.

Demonstrates:
- Creating and using SERIAL for business order numbers
- Inserting order headers and line items in one transaction
- Listing generated order numbers and totals

Run it against a fresh disposable database. It refuses to start when
``cookbook_order_seq``, ``cookbook_serial_orders`` or ``cookbook_order_lines``
already exists, and it drops only the objects this run created.
"""

from __future__ import annotations

# pyright: reportAttributeAccessIssue=false, reportMissingImports=false

import sys
from datetime import datetime, timezone

import pycubrid


DB_CONFIG = {
    "host": "localhost",
    "port": 33000,
    "database": "testdb",
    "user": "dba",
    "password": "",
}


def get_connection():
    return pycubrid.connect(**DB_CONFIG)


SERIAL_NAME = "cookbook_order_seq"
ORDERS_TABLE = "cookbook_serial_orders"
LINES_TABLE = "cookbook_order_lines"

CREATE_STATEMENTS = (
    (
        "SERIAL",
        SERIAL_NAME,
        f"CREATE SERIAL {SERIAL_NAME} START WITH 1000 INCREMENT BY 1",
    ),
    (
        "TABLE",
        ORDERS_TABLE,
        f"""
        CREATE TABLE {ORDERS_TABLE} (
            id             INT AUTO_INCREMENT PRIMARY KEY,
            order_no       INT NOT NULL UNIQUE,
            customer_name  VARCHAR(120) NOT NULL,
            created_at_utc DATETIME NOT NULL,
            total_cents    INT NOT NULL
        )
        """,
    ),
    (
        "TABLE",
        LINES_TABLE,
        f"""
        CREATE TABLE {LINES_TABLE} (
            id               INT AUTO_INCREMENT PRIMARY KEY,
            order_no         INT NOT NULL,
            product_name     VARCHAR(120) NOT NULL,
            qty              INT NOT NULL,
            unit_price_cents INT NOT NULL,
            line_total_cents INT NOT NULL
        )
        """,
    ),
)


def _close_quietly(obj, label, primary_active):
    """Close ``obj``; keep an earlier error in flight instead of replacing it.

    If ``close`` raises while ``primary_active`` is true, report it on stderr and
    swallow it so the original exception reaches the caller. Otherwise re-raise.
    """
    try:
        obj.close()
    except Exception as exc:
        if not primary_active:
            raise
        print(f"{label} close also failed: {exc}", file=sys.stderr)


def setup_schema(conn, created):
    """Create the demo objects, recording each one in ``created`` once it exists.

    CREATE without IF NOT EXISTS fails on a name collision, so an existing
    object is never replaced. ``created`` lists only what this run made, which
    is all that ``cleanup`` may drop.
    """
    cursor = conn.cursor()
    try:
        for kind, name, statement in CREATE_STATEMENTS:
            try:
                cursor.execute(statement)
            except pycubrid.DatabaseError as exc:
                raise RuntimeError(
                    f"Cannot create {kind.lower()} {name}; the recipe will not replace an "
                    "existing object. Use a fresh disposable database and check the "
                    "underlying database error."
                ) from exc
            created.append((kind, name))
        conn.commit()
    finally:
        _close_quietly(cursor, "Cursor", sys.exc_info()[0] is not None)
    print("✓ Created serial 'cookbook_order_seq' and order tables")


def next_order_number(cursor):
    cursor.execute("SELECT cookbook_order_seq.NEXT_VALUE")
    row = cursor.fetchone()
    return row[0]


def create_order(cursor, customer, lines):
    order_no = next_order_number(cursor)
    created_at_utc = datetime.now(timezone.utc)
    total_cents = 0
    line_rows = []
    for product_name, qty, unit_price_cents in lines:
        line_total_cents = qty * unit_price_cents
        total_cents += line_total_cents
        line_rows.append((order_no, product_name, qty, unit_price_cents, line_total_cents))

    cursor.execute(
        """
        INSERT INTO cookbook_serial_orders (order_no, customer_name, created_at_utc, total_cents)
        VALUES (?, ?, ?, ?)
        """,
        (order_no, customer, created_at_utc, total_cents),
    )
    cursor.executemany(
        """
        INSERT INTO cookbook_order_lines
            (order_no, product_name, qty, unit_price_cents, line_total_cents)
        VALUES (?, ?, ?, ?, ?)
        """,
        line_rows,
    )
    print(
        f"✓ Created order_no={order_no} customer={customer} "
        f"lines={len(line_rows)} total_cents={total_cents}"
    )


def list_orders(cursor):
    cursor.execute(
        """
        SELECT order_no, customer_name, created_at_utc, total_cents
          FROM cookbook_serial_orders
         ORDER BY order_no
        """
    )
    orders = cursor.fetchall()
    print(f"\nOrders ({len(orders)} rows):")
    for order in orders:
        print(
            f"  order_no={order[0]} customer={order[1]} "
            f"created_at_utc={order[2]} total_cents={order[3]}"
        )
        cursor.execute(
            """
            SELECT product_name, qty, unit_price_cents, line_total_cents
              FROM cookbook_order_lines
             WHERE order_no = ?
             ORDER BY id
            """,
            (order[0],),
        )
        for line in cursor.fetchall():
            print(
                f"    - product={line[0]} qty={line[1]} "
                f"unit_price_cents={line[2]} line_total_cents={line[3]}"
            )


def cleanup(conn, created):
    """Drop only the objects in ``created``, newest first.

    Every drop is attempted even if an earlier one fails, and no driver error
    is ignored: failures are collected and raised together at the end.
    """
    if not created:
        return
    failures = []
    cursor = conn.cursor()
    try:
        for kind, name in reversed(created):
            try:
                cursor.execute(f"DROP {kind} {name}")
            except Exception as exc:  # keep dropping the remaining owned objects
                failures.append(f"DROP {kind} {name}: {exc}")
        conn.commit()
    finally:
        _close_quietly(cursor, "Cursor", bool(failures) or sys.exc_info()[0] is not None)
    if failures:
        raise RuntimeError("Cleanup left demo objects behind: " + "; ".join(failures))
    print("\n✓ Cleaned up order tables and serial 'cookbook_order_seq'")


def run_demo(conn, created):
    setup_schema(conn, created)
    cursor = conn.cursor()
    try:
        create_order(
            cursor,
            "Alice",
            [
                ("Keyboard", 1, 4999),
                ("Mouse", 2, 2599),
            ],
        )
        create_order(
            cursor,
            "Bob",
            [
                ("Monitor", 1, 18999),
                ("HDMI Cable", 3, 1299),
            ],
        )
        conn.commit()
        list_orders(cursor)
    finally:
        _close_quietly(cursor, "Cursor", sys.exc_info()[0] is not None)


def main():
    conn = get_connection()
    created = []
    failed = False
    try:
        run_demo(conn, created)
    except BaseException:
        failed = True
        raise
    finally:
        try:
            cleanup(conn, created)
        except Exception as exc:
            if not failed:
                raise
            # Keep the original failure; report the leftover objects beside it.
            print(f"Cleanup also failed: {exc}", file=sys.stderr)
        finally:
            _close_quietly(conn, "Connection", failed or sys.exc_info()[0] is not None)


if __name__ == "__main__":
    main()
