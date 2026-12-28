"""Publish daily totals for a date range, so that running it again is safe.

A run reads one range from a source table and replaces exactly those days in the output
table, in one transaction. Running the same range again gives the same rows, a correction in
the source replaces the old total, and other days stay as they are. Two runs take turns, so
an older read never replaces a newer result.

Without arguments this script shows that on sample rows of its own. With ``--from`` and
``--to`` it publishes your table; the README section "Rerun a date range" has the settings.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Connection, Engine

DATABASE_URL = os.environ.get("DATABASE_URL", "cubrid+pycubrid://dba@localhost:33000/testdb")
# The source can use an account of its own that may only SELECT.
SOURCE_URL = os.environ.get("ETL_SOURCE_URL", DATABASE_URL)

OUTPUT_TABLE = "cookbook_etl_daily_totals"
# One row that every run locks first, so that runs publish one after the other.
LOCK_TABLE = "cookbook_etl_publish_lock"
SAMPLE_TABLE = "cookbook_etl_orders"
TABLES = (OUTPUT_TABLE, LOCK_TABLE, SAMPLE_TABLE)


@dataclass(frozen=True)
class Source:
    """The table or view to read, and the two columns that daily totals need."""

    table: str
    date_column: str
    amount_column: str


def quote_name(name: str) -> str:
    """Quote a table or column name; names cannot be bound as parameters."""
    parts = name.split(".")
    if len(parts) > 2 or not all(re.fullmatch(r"[^\W\d]\w*", part) for part in parts):
        raise ValueError(f"not a table or column name: {name!r}")
    return ".".join(f'"{part}"' for part in parts)


def read_daily_totals(
    connection: Connection, source: Source, first: date, last: date
) -> list[dict]:
    """Return one row per day with orders. The day after ``last`` is excluded, so a DATETIME
    column keeps the whole last day."""
    day, amount = quote_name(source.date_column), quote_name(source.amount_column)
    rows = connection.execute(
        text(
            f"SELECT CAST({day} AS DATE) AS sale_day, COUNT(*) AS orders, "
            f"COALESCE(SUM({amount}), 0) AS revenue FROM {quote_name(source.table)} "
            f"WHERE {day} >= :first AND {day} < :after GROUP BY CAST({day} AS DATE) ORDER BY 1"
        ),
        {"first": first, "after": last + timedelta(days=1)},
    )
    return [dict(row) for row in rows.mappings()]


def ensure_output(target: Engine) -> None:
    """Create the output and lock tables; refuse an output table that somebody else made."""
    with target.begin() as connection:
        connection.execute(
            text(
                f"CREATE TABLE IF NOT EXISTS {OUTPUT_TABLE} (sale_day DATE PRIMARY KEY, "
                "orders INTEGER NOT NULL, revenue NUMERIC(18, 2) NOT NULL)"
            )
        )
        connection.execute(
            text(
                f"CREATE TABLE IF NOT EXISTS {LOCK_TABLE} "
                "(id INTEGER PRIMARY KEY, runs INTEGER NOT NULL)"
            )
        )
    columns = [column["name"] for column in inspect(target).get_columns(OUTPUT_TABLE)]
    if columns != ["sale_day", "orders", "revenue"]:
        raise RuntimeError(f"{OUTPUT_TABLE} exists with other columns: {columns}")


def wait_for_turn(connection: Connection) -> None:
    """Lock the one row of the lock table until this transaction ends.

    A second run waits here while the first one is open. Locking the days themselves would
    not be enough: a day without a published row has nothing to lock.
    """
    connection.execute(
        text(
            f"INSERT INTO {LOCK_TABLE} (id, runs) VALUES (1, 1) "
            "ON DUPLICATE KEY UPDATE runs = runs + 1"
        )
    )


def publish(source_engine: Engine, target: Engine, source: Source, first: date, last: date) -> int:
    """Replace the totals of ``first`` to ``last`` and return the number of days written."""
    if first > last:
        raise ValueError(f"the range ends before it starts: {first} to {last}")
    with target.begin() as connection:
        # Read only after the lock: a run that waited then sees what changed in the meantime.
        wait_for_turn(connection)
        with source_engine.connect() as source_connection:
            rows = read_daily_totals(source_connection, source, first, last)
        # Delete the range, not only the days that have rows: a day whose orders are all gone
        # must disappear too. If the INSERT fails, the DELETE is rolled back with it.
        connection.execute(
            text(f"DELETE FROM {OUTPUT_TABLE} WHERE sale_day BETWEEN :first AND :last"),
            {"first": first, "last": last},
        )
        if rows:
            connection.execute(
                text(f"INSERT INTO {OUTPUT_TABLE} VALUES (:sale_day, :orders, :revenue)"), rows
            )
    return len(rows)


def show_output(target: Engine) -> None:
    with target.connect() as connection:
        for row in connection.execute(text(f"SELECT * FROM {OUTPUT_TABLE} ORDER BY sale_day")):
            print(f"  {row.sale_day}  orders={row.orders}  revenue={row.revenue}")


def drop_tables(engine: Engine) -> None:
    with engine.begin() as connection:
        for table in TABLES:
            connection.execute(text(f"DROP TABLE IF EXISTS {table}"))


def walkthrough(engine: Engine) -> None:
    """Run, rerun and correct a range on sample rows, then remove the tables."""
    taken = [name for name in TABLES if inspect(engine).has_table(name)]
    if taken:
        raise RuntimeError(
            f"the walkthrough needs {', '.join(taken)} for itself; it exists already"
        )

    source = Source(SAMPLE_TABLE, "ordered_at", "price")
    january, february = (date(2026, 1, 1), date(2026, 1, 31)), (date(2026, 2, 1), date(2026, 2, 28))
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    f"CREATE TABLE {SAMPLE_TABLE} (order_no INTEGER PRIMARY KEY, "
                    "ordered_at DATETIME NOT NULL, price NUMERIC(12, 2) NOT NULL)"
                )
            )
            connection.execute(
                text(f"INSERT INTO {SAMPLE_TABLE} VALUES (:no, :at, :price)"),
                [
                    {"no": 1, "at": "2026-01-05 09:00:00", "price": Decimal("12.50")},
                    {"no": 2, "at": "2026-01-05 17:30:00", "price": Decimal("7.50")},
                    {"no": 3, "at": "2026-01-31 23:59:59", "price": Decimal("40.00")},
                    {"no": 4, "at": "2026-02-01 00:00:00", "price": Decimal("99.90")},
                ],
            )
        ensure_output(engine)

        print("First run, January and then February:")
        publish(engine, engine, source, *january)
        publish(engine, engine, source, *february)
        show_output(engine)

        print("January again, nothing changed:")
        publish(engine, engine, source, *january)
        show_output(engine)

        with engine.begin() as connection:
            connection.execute(text(f"UPDATE {SAMPLE_TABLE} SET price = 10 WHERE order_no = 1"))
            connection.execute(text(f"DELETE FROM {SAMPLE_TABLE} WHERE order_no = 3"))
            # Not in the range below, so its day must keep the published total.
            connection.execute(text(f"UPDATE {SAMPLE_TABLE} SET price = 1 WHERE order_no = 4"))
        print("January again, after one price and one deleted order were corrected:")
        publish(engine, engine, source, *january)
        show_output(engine)
    finally:
        drop_tables(engine)


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish daily totals for a date range")
    parser.add_argument("--from", dest="first", type=date.fromisoformat, metavar="YYYY-MM-DD")
    parser.add_argument("--to", dest="last", type=date.fromisoformat, metavar="YYYY-MM-DD")
    args = parser.parse_args()
    if (args.first is None) != (args.last is None):
        parser.error("--from and --to belong together")

    target = create_engine(DATABASE_URL)
    source_engine = create_engine(SOURCE_URL)
    try:
        if args.first is None:
            walkthrough(target)
            return 0
        try:
            source = Source(
                os.environ["ETL_SOURCE_TABLE"],
                os.environ["ETL_DATE_COLUMN"],
                os.environ["ETL_AMOUNT_COLUMN"],
            )
        except KeyError as missing:
            parser.error(f"set {missing.args[0]} to name your table and columns")
        ensure_output(target)
        days = publish(source_engine, target, source, args.first, args.last)
        print(f"Published {days} days from {args.first} to {args.last} into {OUTPUT_TABLE}.")
        return 0
    finally:
        source_engine.dispose()
        target.dispose()


if __name__ == "__main__":
    sys.exit(main())
