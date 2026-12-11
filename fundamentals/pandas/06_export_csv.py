"""Query CUBRID data with pandas, build summary stats, and export results to CSV."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
import pandas as pd

DATABASE_URL = "cubrid+pycubrid://dba@localhost:33000/testdb"
TABLE_NAME = "cookbook_monthly_sales"
OUTPUT_FILE = Path("cookbook_monthly_sales_summary.csv")


def export_summary_csv(summary_df: pd.DataFrame, path: Path, *, overwrite: bool = False) -> None:
    """Write the summary to ``path``; refuse to replace an existing file unless ``overwrite``.

    Mode ``"x"`` creates the file exclusively, so a file that appears between the early
    check in ``main()`` and this write is still never replaced.
    """
    with path.open("w" if overwrite else "x", encoding="utf-8", newline="") as handle:
        summary_df.to_csv(handle, index=False)


def run_demo(engine, *, overwrite: bool) -> int:
    """Create the demo table, build the summary and export it; return the exit status."""
    try:
        with engine.begin() as conn:
            # SECURITY: TABLE_NAME is a hardcoded constant. NEVER use f-string
            # interpolation with text() for user-supplied values.
            _ = conn.execute(text(f"DROP TABLE IF EXISTS {TABLE_NAME}"))
            _ = conn.execute(
                text(
                    f"""
                    CREATE TABLE {TABLE_NAME} (
                        sale_id INTEGER PRIMARY KEY,
                        sale_month VARCHAR(7) NOT NULL,
                        category_name VARCHAR(40) NOT NULL,
                        revenue_cents INTEGER NOT NULL,
                        is_promo INTEGER NOT NULL
                    )
                    """
                )
            )
            _ = conn.execute(
                text(
                    f"""
                    INSERT INTO {TABLE_NAME}
                        (sale_id, sale_month, category_name, revenue_cents, is_promo)
                    VALUES
                        (1, '2026-01', 'electronics', 189900, 1),
                        (2, '2026-01', 'electronics', 24900, 0),
                        (3, '2026-01', 'furniture', 56700, 0),
                        (4, '2026-01', 'accessories', 39500, 1),
                        (5, '2026-02', 'electronics', 129900, 0),
                        (6, '2026-02', 'furniture', 37800, 1),
                        (7, '2026-02', 'accessories', 31600, 0),
                        (8, '2026-02', 'office', 25200, 1),
                        (9, '2026-03', 'electronics', 259800, 1),
                        (10, '2026-03', 'furniture', 18900, 0),
                        (11, '2026-03', 'accessories', 23700, 0),
                        (12, '2026-03', 'office', 16800, 1)
                    """
                )
            )

        df = pd.read_sql(
            text(
                f"""
                SELECT sale_month, category_name, revenue_cents, is_promo
                FROM {TABLE_NAME}
                ORDER BY sale_month, category_name
                """
            ),
            engine,
        )
        df["revenue_dollars"] = df["revenue_cents"] / 100
        df["is_promo"] = df["is_promo"].map({0: False, 1: True})

        summary_df = (
            df.groupby(["sale_month", "category_name"], as_index=False)
            .agg(
                total_revenue_cents=("revenue_cents", "sum"),
                avg_revenue_cents=("revenue_cents", "mean"),
                row_cnt=("category_name", "count"),
            )
            .sort_values(["sale_month", "total_revenue_cents"], ascending=[True, False])
        )
        summary_df["total_revenue_dollars"] = summary_df["total_revenue_cents"] / 100
        summary_df["avg_revenue_dollars"] = summary_df["avg_revenue_cents"] / 100

        try:
            export_summary_csv(summary_df, OUTPUT_FILE, overwrite=overwrite)
        except FileExistsError:
            print(
                f"{OUTPUT_FILE.resolve()} was created while the demo ran and was left untouched. "
                "Move or rename it, or run again with --overwrite to replace it."
            )
            return 1
        except OSError as io_exc:
            print(f"CSV export error: {io_exc}")
            return 1

        print("=== Source DataFrame ===")
        print(df)
        print("\n=== Summary DataFrame ===")
        print(summary_df)
        print("\n=== Summary stats ===")
        print(summary_df[["total_revenue_dollars", "avg_revenue_dollars"]].describe())
        print(f"\nCSV exported to: {OUTPUT_FILE.resolve()}")
        return 0
    except SQLAlchemyError as exc:
        print(f"Database error: {exc}")
        return 1


def clean_up(engine) -> list[str]:
    """Drop the demo table and dispose the engine once; return any failures as messages.

    Disposal is attempted even when the drop fails, and nothing is raised, so the
    caller's own failure (or success) is not replaced by a cleanup error.
    """
    errors = []
    try:
        with engine.begin() as conn:
            # SECURITY: TABLE_NAME is a hardcoded constant. NEVER use f-string
            # interpolation with text() for user-supplied values.
            _ = conn.execute(text(f"DROP TABLE IF EXISTS {TABLE_NAME}"))
    except Exception as exc:  # report it, but still dispose the engine
        errors.append(f"could not drop {TABLE_NAME}: {exc}")
    try:
        engine.dispose()
    except Exception as exc:
        errors.append(f"could not dispose the engine: {exc}")
    return errors


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help=f"replace {OUTPUT_FILE} if it already exists (default: leave it untouched and stop)",
    )
    args = parser.parse_args(argv)

    if OUTPUT_FILE.exists() and not args.overwrite:
        print(
            f"{OUTPUT_FILE.resolve()} already exists and was left untouched. Move or rename it, "
            "or run again with --overwrite to replace it."
        )
        return 1

    engine = create_engine(DATABASE_URL)

    try:
        status = run_demo(engine, overwrite=args.overwrite)
    finally:
        # An exception already in flight still propagates; cleanup only reports its own failures.
        cleanup_errors = clean_up(engine)
        for message in cleanup_errors:
            print(f"Cleanup error: {message}", file=sys.stderr)
    if cleanup_errors and status == 0:
        return 1
    return status


if __name__ == "__main__":
    raise SystemExit(main())
