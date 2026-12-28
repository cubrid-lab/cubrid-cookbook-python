"""Streamlit recipe: sidebar category and price filters with dynamic SQL WHERE clauses.

Set ``DASHBOARD_SOURCE`` to show a table or view that you already have instead of the demo
data. The page then only reads: it creates, seeds and drops nothing. The README section
"Use your own table" has the setup.
"""

from __future__ import annotations

from datetime import date, timedelta

import os
import re
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

DATABASE_URL = os.environ.get("DATABASE_URL", "cubrid+pycubrid://dba@localhost:33000/testdb")

# Your own table or view, such as "orders" or "sales_owner.orders", and the three columns
# that the page needs from it.
SOURCE = os.environ.get("DASHBOARD_SOURCE", "")
DATE_COLUMN = os.environ.get("DASHBOARD_DATE_COLUMN", "sale_date")
CATEGORY_COLUMN = os.environ.get("DASHBOARD_CATEGORY_COLUMN", "category")
AMOUNT_COLUMN = os.environ.get("DASHBOARD_AMOUNT_COLUMN", "amount")
DETAIL_LIMIT = 200

PRODUCTS_TABLE = "cookbook_dashboard_products"
SALES_TABLE = "cookbook_dashboard_sales"
DEMO_PRODUCT_NAMES = (
    "Laptop 14",
    "Wireless Mouse",
    "Desk Lamp",
    "Office Chair",
    "Notebook Pack",
    "Tea Kettle",
    "Fitness Band",
    "Water Bottle",
    "Monitor 27",
    "Standing Desk",
)


@st.cache_resource
def get_engine() -> Engine:
    return create_engine(DATABASE_URL)


class DemoDataError(RuntimeError):
    """The demo products cannot be identified, so sample sales are not seeded."""


def _demo_product_ids(connection) -> list[int]:
    """Return the real IDs of the ten demo products, in the order they are seeded.

    AUTO_INCREMENT values do not restart at 1 after earlier inserts and deletes, so sales
    must reference the IDs CUBRID actually assigned. The demo products are found by name,
    so unrelated rows in the table are never used; if a demo product is missing, renamed
    or ambiguous, nothing is seeded and the error says how to recover.
    """
    ids: list[int] = []
    problems: list[str] = []
    for name in DEMO_PRODUCT_NAMES:
        found = [
            int(row[0])
            for row in connection.execute(
                text(f"SELECT product_id FROM {PRODUCTS_TABLE} WHERE product_name = :name"),
                {"name": name},
            )
        ]
        if len(found) == 1:
            ids.append(found[0])
        else:
            problems.append(f"{name!r} ({'missing' if not found else f'{len(found)} rows'})")
    if problems:
        raise DemoDataError(
            "Cannot seed sample sales: the demo products "
            + ", ".join(problems)
            + " cannot be identified in "
            + f"{PRODUCTS_TABLE}. Restore them or use Reset Demo Data."
        )
    return ids


def setup_schema(seed_only: bool = False) -> None:
    with get_engine().begin() as connection:
        if not seed_only:
            connection.execute(text(f"DROP TABLE IF EXISTS {SALES_TABLE}"))
            connection.execute(text(f"DROP TABLE IF EXISTS {PRODUCTS_TABLE}"))

        connection.execute(
            text(
                f"""
                CREATE TABLE IF NOT EXISTS {PRODUCTS_TABLE} (
                    product_id INTEGER AUTO_INCREMENT PRIMARY KEY,
                    product_name VARCHAR(100) NOT NULL,
                    category_name VARCHAR(50) NOT NULL,
                    unit_price_cents INTEGER NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1
                )
                """
            )
        )
        connection.execute(
            text(
                f"""
                CREATE TABLE IF NOT EXISTS {SALES_TABLE} (
                    sale_id INTEGER AUTO_INCREMENT PRIMARY KEY,
                    product_id INTEGER NOT NULL,
                    quantity INTEGER NOT NULL,
                    sale_date DATE NOT NULL,
                    FOREIGN KEY (product_id) REFERENCES {PRODUCTS_TABLE}(product_id)
                )
                """
            )
        )

        count_products = int(
            connection.execute(text(f"SELECT COUNT(*) FROM {PRODUCTS_TABLE}")).scalar_one()
        )
        if count_products == 0:
            connection.execute(
                text(
                    f"""
                    INSERT INTO {PRODUCTS_TABLE}
                        (product_name, category_name, unit_price_cents, is_active)
                    VALUES
                        (:product_name, :category_name, :unit_price_cents, :is_active)
                    """
                ),
                [
                    {
                        "product_name": "Laptop 14",
                        "category_name": "Electronics",
                        "unit_price_cents": 109900,
                        "is_active": 1,
                    },
                    {
                        "product_name": "Wireless Mouse",
                        "category_name": "Electronics",
                        "unit_price_cents": 3900,
                        "is_active": 1,
                    },
                    {
                        "product_name": "Desk Lamp",
                        "category_name": "Home",
                        "unit_price_cents": 2900,
                        "is_active": 1,
                    },
                    {
                        "product_name": "Office Chair",
                        "category_name": "Office",
                        "unit_price_cents": 17900,
                        "is_active": 1,
                    },
                    {
                        "product_name": "Notebook Pack",
                        "category_name": "Office",
                        "unit_price_cents": 1200,
                        "is_active": 1,
                    },
                    {
                        "product_name": "Tea Kettle",
                        "category_name": "Home",
                        "unit_price_cents": 5400,
                        "is_active": 1,
                    },
                    {
                        "product_name": "Fitness Band",
                        "category_name": "Lifestyle",
                        "unit_price_cents": 12900,
                        "is_active": 1,
                    },
                    {
                        "product_name": "Water Bottle",
                        "category_name": "Lifestyle",
                        "unit_price_cents": 1500,
                        "is_active": 1,
                    },
                    {
                        "product_name": "Monitor 27",
                        "category_name": "Electronics",
                        "unit_price_cents": 21900,
                        "is_active": 1,
                    },
                    {
                        "product_name": "Standing Desk",
                        "category_name": "Office",
                        "unit_price_cents": 35900,
                        "is_active": 0,
                    },
                ],
            )

        count_sales = int(
            connection.execute(text(f"SELECT COUNT(*) FROM {SALES_TABLE}")).scalar_one()
        )
        if count_sales == 0:
            product_ids = _demo_product_ids(connection)
            start = date(2026, 1, 1)
            sales_rows = [
                {
                    "product_id": product_ids[i % len(product_ids)],
                    "quantity": ((i % 4) + 1),
                    "sale_date": start + timedelta(days=i),
                }
                for i in range(12)
            ]
            connection.execute(
                text(
                    f"INSERT INTO {SALES_TABLE} (product_id, quantity, sale_date) VALUES (:product_id, :quantity, :sale_date)"
                ),
                sales_rows,
            )


def fetch_filtered(category_name: str, min_cents: int, max_cents: int) -> pd.DataFrame:
    where_parts: list[str] = ["p.unit_price_cents BETWEEN :min_cents AND :max_cents"]
    params: dict[str, int | str] = {"min_cents": min_cents, "max_cents": max_cents}
    if category_name != "All":
        where_parts.append("p.category_name = :category_name")
        params["category_name"] = category_name

    where_sql = " AND ".join(where_parts)
    sql = text(
        f"""
        SELECT
            s.sale_id,
            s.sale_date,
            p.product_name,
            p.category_name,
            p.unit_price_cents,
            s.quantity,
            s.quantity * p.unit_price_cents AS total_cents,
            p.is_active
        FROM {SALES_TABLE} s
        JOIN {PRODUCTS_TABLE} p ON p.product_id = s.product_id
        WHERE {where_sql}
        ORDER BY s.sale_date DESC, s.sale_id DESC
        """
    )
    with get_engine().connect() as connection:
        return pd.read_sql_query(sql, connection, params=params)


def load_categories() -> list[str]:
    sql = text(f"SELECT DISTINCT category_name FROM {PRODUCTS_TABLE} ORDER BY category_name")
    with get_engine().connect() as connection:
        categories_df = pd.read_sql_query(sql, connection)
    categories = categories_df["category_name"].astype(str).tolist()
    return ["All", *categories]


def quote_name(name: str) -> str:
    """Quote a table or column name from the settings.

    Names cannot be bound as parameters, so only plain identifiers are accepted.
    """
    parts = name.split(".")
    if len(parts) > 2 or not all(re.fullmatch(r"[^\W\d]\w*", part) for part in parts):
        raise ValueError(f"not a table or column name: {name!r}")
    return ".".join(f'"{part}"' for part in parts)


def source_categories() -> list[object]:
    """Return the categories after None, which stands for all of them.

    The text "All" would not do, because it can be a category of its own.
    """
    category = quote_name(CATEGORY_COLUMN)
    sql = text(
        f"SELECT DISTINCT {category} FROM {quote_name(SOURCE)} "
        f"WHERE {category} IS NOT NULL ORDER BY 1"
    )
    with get_engine().connect() as connection:
        return [None, *connection.execute(sql).scalars()]


def fetch_source(
    category: object | None, first_day: date, last_day: date
) -> tuple[int, object, pd.DataFrame]:
    """Return the row count, the total amount and the newest rows for one set of filters.

    Both statements share the same WHERE clause and one transaction, so the total always
    belongs to the rows that the table is cut from. The day after ``last_day`` is excluded,
    so a DATETIME column keeps the whole last day.
    """
    date_name, amount = quote_name(DATE_COLUMN), quote_name(AMOUNT_COLUMN)
    scope = f"{date_name} >= :first_day AND {date_name} < :next_day"
    params: dict[str, object] = {"first_day": first_day, "next_day": last_day + timedelta(days=1)}
    if category is not None:
        scope += f" AND {quote_name(CATEGORY_COLUMN)} = :category"
        params["category"] = category

    source = quote_name(SOURCE)
    with get_engine().connect().execution_options(isolation_level="REPEATABLE READ") as connection:
        row_count, total = connection.execute(
            text(f"SELECT COUNT(*), COALESCE(SUM({amount}), 0) FROM {source} WHERE {scope}"),
            params,
        ).one()
        details = pd.read_sql_query(
            text(
                f"SELECT {date_name}, {quote_name(CATEGORY_COLUMN)}, {amount} FROM {source} "
                f"WHERE {scope} ORDER BY {date_name} DESC LIMIT {DETAIL_LIMIT}"
            ),
            connection,
            params=params,
            coerce_float=False,  # Keep NUMERIC amounts exact.
        )
    return int(row_count), total, details


def show_source() -> None:
    """Filter, total and detail rows of an existing table. Reads only."""
    st.caption(f"Read-only view of {SOURCE}.")
    category = st.sidebar.selectbox(
        "Category",
        source_categories(),
        format_func=lambda value: "(all)" if value is None else str(value),
    )
    first_day = st.sidebar.date_input("From", date(2026, 1, 1))
    last_day = st.sidebar.date_input("To", date(2026, 12, 31))

    row_count, total, details = fetch_source(category, first_day, last_day)
    if row_count == 0:
        st.info("No rows match these filters.")
        return
    left, right = st.columns(2)
    left.metric("Rows", f"{row_count:,}")
    right.metric("Total", f"{total:,}")
    st.dataframe(details, use_container_width=True, hide_index=True)
    if row_count > len(details):
        st.caption(f"The table shows the newest {len(details)} rows; the totals cover all of them.")


def main() -> None:
    st.set_page_config(page_title="02 Filters", layout="wide")
    st.title("02 Filters")
    if SOURCE:
        if not os.environ.get("DATABASE_URL"):
            # The default is the lab's administrator, which could read any table.
            st.error("Set DATABASE_URL to an account that may only read your table.")
            st.stop()
        show_source()
        return
    st.caption("Sidebar filters with st.selectbox, st.slider, and dynamic WHERE clause building.")

    seed_error = None
    try:
        setup_schema(seed_only=True)
    except DemoDataError as exc:
        # Keep the explicit reset action reachable; nothing is reset automatically.
        seed_error = exc
    if st.button("Reset Demo Data"):
        setup_schema(seed_only=False)
        seed_error = None
        st.success("Demo tables recreated and reseeded.")
    if seed_error is not None:
        st.error(str(seed_error))
        st.stop()

    categories = load_categories()
    selected_category = st.sidebar.selectbox("Category", categories, index=0)
    min_price, max_price = st.sidebar.slider("Unit price range (USD)", 0, 1500, (0, 500))

    df = fetch_filtered(selected_category, min_price * 100, max_price * 100)
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.caption(f"Rows after filters: {len(df)}")


if __name__ == "__main__":
    main()
