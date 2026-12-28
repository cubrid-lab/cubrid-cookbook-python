# Pandas + SQLAlchemy Batch ETL Template

## Overview

Production-style batch ETL template for CUBRID using pandas and SQLAlchemy.
It demonstrates a full data workflow: seed source data, read/query data, run analysis, write transformed datasets, and execute an end-to-end ETL pipeline.

The template uses `cookbook_` table names and includes defensive checks for missing tables and database errors.

## Quick Start

1. Move into this directory and install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Start CUBRID (for example from a repository-level compose file), then run scripts in order:

   ```bash
   python 00_seed_data.py
   python 01_read_data.py
   python 02_analysis.py
   python 03_write_data.py
   python 04_etl_pipeline.py
   python 05_rerun_date_range.py
   ```

3. Review terminal output and verify generated tables in CUBRID.

## Project Structure

```text
00_seed_data.py     # Creates and seeds cookbook_sales with realistic sample rows
01_read_data.py     # Demonstrates pd.read_sql_query, pd.read_sql, pd.read_sql_table
02_analysis.py      # Performs descriptive stats, groupby, pivot, and date-based analysis
03_write_data.py    # Demonstrates to_sql replace/append/chunked writes
04_etl_pipeline.py  # Runs extract-transform-load into cleaned and summary tables
05_rerun_date_range.py  # Publishes daily totals for a date range; safe to rerun
requirements.txt    # pandas, SQLAlchemy, CUBRID driver/dialect, matplotlib
```

## Configuration

All scripts define database configuration in-module:

- `DATABASE_URL` (current default: `cubrid+pycubrid://dba@localhost:33000/testdb`; `05_rerun_date_range.py` reads it from the environment)

Main table names used by the template:

- Source: `cookbook_sales`
- Write demo target: `cookbook_sales_write_demo`
- ETL cleaned output: `cookbook_sales_cleaned`
- ETL summary output: `cookbook_sales_summary`
- Daily totals output: `cookbook_etl_daily_totals` (its sample source is `cookbook_etl_orders`)
- Lock for daily totals runs: `cookbook_etl_publish_lock` (one row)

If your environment differs, update `DATABASE_URL` values consistently across all files.

## What Each Script Produces

- `00_seed_data.py`: recreates and seeds `cookbook_sales`.
- `01_read_data.py`: prints SQL read examples and revenue-by-region summary.
- `02_analysis.py`: prints dataset overview and analytics summaries.
- `03_write_data.py`: writes demo outputs into `cookbook_sales_write_demo`.
- `04_etl_pipeline.py`: creates cleaned/aggregated ETL output tables (`cookbook_sales_cleaned` and `cookbook_sales_summary`) for downstream reporting. Reruns replace both output tables atomically within a single database transaction (`engine.begin()`), so a failure during either write rolls back both tables and leaves the previous outputs intact.
- `05_rerun_date_range.py`: shows a first run, the same run again and a run after a correction on its own sample, prints the stored rows after each step and removes its tables.

## Rerun a Date Range

The pipeline above rebuilds its output from the whole source. For a table that
keeps growing, publish one period at a time instead. `05_rerun_date_range.py`
reads one date range, adds it up per day and replaces exactly those days in
`cookbook_etl_daily_totals`:

- the same range again gives the same rows
- a corrected price or a deleted order in the range replaces the old total; a day
  without orders disappears
- days outside the range stay as they are

The delete and the insert share one transaction. If the insert fails, the old
rows are still there.

### Two Runs at the Same Time

Runs of this script that write to the same database take turns, whatever their
ranges are. Each run first locks the one row in `cookbook_etl_publish_lock`, then
reads the source, replaces its days and commits. A second run waits at the lock and
reads the source only after the first run has finished. So a total from an older
read never replaces one from a newer read.

- If a run fails or is stopped, its transaction is rolled back and the next one goes on.
- If your database limits how long a transaction waits for a lock (`lock_timeout`),
  a waiting run can fail. It has changed nothing; run it again.
- If two runs create the tables at the same moment, on the very first use, one can
  fail with `already exists`. It has changed nothing; run it again.
- The lock covers this script only. It does not stop other programs that write to
  `cookbook_etl_daily_totals`.

### Use Your Own Table

The job needs two columns of your table or view, a date and an amount. It only
reads the source, so give it an account that can do nothing else. As `dba`:

```sql
CREATE USER etl_reader PASSWORD 'choose-a-password';
GRANT SELECT ON shop_orders TO etl_reader;
```

`DATABASE_URL` is the account that owns the output table; the job creates that
table and its lock table on the first run.

```bash
export DATABASE_URL='cubrid+pycubrid://dba@localhost:33000/testdb'
export ETL_SOURCE_URL='cubrid+pycubrid://etl_reader:choose-a-password@localhost:33000/testdb'
export ETL_SOURCE_TABLE=dba.shop_orders
export ETL_DATE_COLUMN=ordered_at
export ETL_AMOUNT_COLUMN=price
python 05_rerun_date_range.py --from 2026-01-01 --to 2026-01-31
```

On CUBRID 10.2 and 11.0 write the table name without its owner.

What it does not do: it does not notice corrections by itself, so rerun the
period that changed. Each run reads the source once. An order or a correction
that is committed after that read is missing until you run the period again.
