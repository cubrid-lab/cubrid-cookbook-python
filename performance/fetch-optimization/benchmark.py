from __future__ import annotations

import sys
import time
import pycubrid


def main() -> None:
    """Benchmark fetch optimization strategies against CUBRID."""
    conn = None
    created_table = False
    failed = False
    try:
        conn = pycubrid.connect(
            host="localhost",
            port=33000,
            database="testdb",
            user="dba",
            password="",
        )
        cursor = conn.cursor()

        # Create test table with 10,000 rows. CREATE without IF NOT EXISTS refuses a
        # name collision without touching the existing table's rows.
        try:
            cursor.execute(
                """
                CREATE TABLE cookbook_fetch_test (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100),
                    val INT,
                    description VARCHAR(255),
                    is_active INT
                )
                """
            )
        except pycubrid.DatabaseError as exc:
            raise RuntimeError(
                "Cannot create cookbook_fetch_test; the benchmark will not replace an existing "
                "table. Use a fresh disposable database and check the underlying database error."
            ) from exc
        # Set ownership before COMMIT so a commit failure still attempts cleanup.
        created_table = True
        conn.commit()

        # Seed with 10,000 rows
        print("Seeding 10,000 rows...")
        for i in range(10000):
            cursor.execute(
                "INSERT INTO cookbook_fetch_test (name, val, description, is_active) VALUES (?, ?, ?, ?)",
                (f"row_{i}", i, f"Description for row {i}", 1),
            )
            if (i + 1) % 1000 == 0:
                conn.commit()
        conn.commit()
        print("Seeding complete.\n")

        # Benchmark 1: fetchone() loop
        start = time.time()
        cursor.execute("SELECT id, name, val, description, is_active FROM cookbook_fetch_test")
        fetchone_rows = 0
        while True:
            row = cursor.fetchone()
            if row is None:
                break
            fetchone_rows += 1
        fetchone_time = time.time() - start

        # Benchmark 2: fetchall()
        start = time.time()
        cursor.execute("SELECT id, name, val, description, is_active FROM cookbook_fetch_test")
        fetchall_rows = len(cursor.fetchall())
        fetchall_time = time.time() - start

        # Benchmark 3: SELECT specific columns only
        start = time.time()
        cursor.execute("SELECT id, name FROM cookbook_fetch_test")
        specific_cols_rows = len(cursor.fetchall())
        specific_cols_time = time.time() - start

        # Benchmark 4: fetchmany() batches (all columns). SELECT * would be the
        # same query as benchmark 2, because the table has only these 5 columns.
        start = time.time()
        cursor.execute("SELECT id, name, val, description, is_active FROM cookbook_fetch_test")
        fetchmany_rows = 0
        while True:
            batch = cursor.fetchmany(500)
            if not batch:
                break
            fetchmany_rows += len(batch)
        fetchmany_time = time.time() - start

        # Print results
        print("=== Fetch Optimization Benchmark ===")
        print(f"fetchone() loop:                 {fetchone_time:.3f}s  {fetchone_rows} rows")
        print(f"fetchall() (all columns):        {fetchall_time:.3f}s  {fetchall_rows} rows")
        print(
            f"fetchall() (specific columns):   {specific_cols_time:.3f}s  {specific_cols_rows} rows"
        )
        print(f"fetchmany(500) loop:             {fetchmany_time:.3f}s  {fetchmany_rows} rows")
        print()

    except BaseException:
        failed = True
        raise

    finally:
        cleanup_errors = []
        if conn:
            if created_table:
                try:
                    cursor = conn.cursor()
                    cursor.execute("DROP TABLE IF EXISTS cookbook_fetch_test")
                    conn.commit()
                except Exception as exc:
                    cleanup_errors.append(f"could not drop cookbook_fetch_test: {exc}")
            try:
                conn.close()
            except Exception as exc:
                cleanup_errors.append(f"could not close the connection: {exc}")
        if failed:
            # The benchmark's own error keeps propagating; cleanup problems are only reported.
            for message in cleanup_errors:
                print(f"Cleanup error: {message}", file=sys.stderr)
        elif cleanup_errors:
            raise RuntimeError(
                "Cleanup failed after the benchmark finished (drop cookbook_fetch_test by hand "
                "before running it again): " + "; ".join(cleanup_errors)
            )


if __name__ == "__main__":
    main()
