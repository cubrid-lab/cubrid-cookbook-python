# Roadmap

> **Last updated**: 2026-12-09
>
> This roadmap lists current priorities for the existing Python examples and the
> issues that own them. It has no release schedule, deadline or milestone; work
> is done in the linked issues and is complete only when those issues close.

## Starting point: the existing examples

This repository contains Python examples only. The cookbook already ships its
quickstarts, migration guides, production templates, performance patterns,
pitfalls and fundamentals; see [What's Inside](README.md#whats-inside) for the
current list. This includes Alembic migrations
([`fundamentals/alembic/`](fundamentals/alembic/)) and async patterns with
`pycubrid.aio` and the SQLAlchemy async engine
([`fundamentals/async/`](fundamentals/async/)).

[SUPPORT_MATRIX.md](SUPPORT_MATRIX.md) is the authoritative record of which
CUBRID and Python versions are tested, and which recipes are verified offline,
by live CUBRID suites or manually (see its
[Recipe Coverage](SUPPORT_MATRIX.md#recipe-coverage)). Not every recipe runs on
every version or CI event, and this roadmap does not restate or extend those
claims.

## Current priorities

Each group improves examples that already exist. Issue and pull request states
were checked on 2026-12-09; the issues stay the owners, and an open pull request
does not make a group complete.

### 1. Data correctness and cleanup of existing examples

**Reader outcome:** running an existing example publishes the data it describes
consistently and leaves tables it did not create untouched.

- [#593](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/593): publish both ETL output tables in one transaction (closed by #680).
- [#622](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/622): seed dashboard sales with the product IDs CUBRID returns (closed by #643).
- [#623](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/623): clean up the async SQLAlchemy engine and keep an unowned demo table (open; contributor PR #642 open).
- [#627](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/627): keep existing staging and target tables intact in the MERGE lesson (closed by #640).

**Done when:** all four issues are closed by merged changes that meet their
acceptance criteria.

### 2. Successful first runs

**Reader outcome:** a reader starting from a fresh lab can follow the getting
started path and the first lessons, including the MCP example, without guessing
variables or tables, and finds troubleshooting help where a step fails.

- [#514](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/514): make the getting started MCP example work against a fresh lab (open).
- [#531](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/531): add first run troubleshooting for the CUBRID lab and starter lessons (open).

**Done when:** #514 and #531 are closed and the troubleshooting entries are
linked from the getting started guide and the first CUBRID lessons.

### 3. Finding and adapting existing recipes

**Reader outcome:** a reader can find a recipe by task and adapt the FastAPI and
Flask business recipes and the Streamlit dashboard to tables they already have.

- [#647](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/647): help readers find cookbook recipes by task (closed by #686).
- [#649](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/649): show how to adapt the FastAPI and Flask business recipes to an existing schema (open).
- [#650](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/650): adapt the Streamlit dashboard to an existing CUBRID table (open).

**Done when:** #649 and #650 are closed with their documented flows checked
against a disposable CUBRID database, as their acceptance criteria require.

### 4. Maintaining verification without redundant orchestration

**Reader outcome:** the checks behind each recipe stay trustworthy and simpler
to run, and the FastAPI reservation recipe's concurrency claim rests on a real
concurrent test.

- [#566](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/566): simplify recipe and verification test orchestration while keeping goldens, real CUBRID suites and fail closed result accounting (open).
- [#608](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/608): verify actual concurrent reservations in the existing FastAPI recipe (open). This issue owns the concurrency proof; #566 does not.

**Done when:** #566 and #608 are closed, with the live lanes that actually ran
recorded in their pull requests.

## Optional future additions

These are not scheduled. Each one starts only when an issue shows reader demand
and a maintainer triages it:

- a Devcontainer or GitHub Codespaces setup;
- more migration guides (for example PHP or C#);
- a multi service Docker Compose template.

New frameworks, languages, recipe families, CI matrices or release automation
are out of scope for this roadmap.
