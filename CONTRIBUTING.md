# Contributing to cubrid-cookbook-python

## Pull request preparation and writing

- Before starting, verify the repository's current default branch (`main`), the owning issue/assignee, and existing open or recently merged PRs. Keep one coherent, independently reviewable change; coordinate overlap instead of duplicating work or rewriting a contributor's branch.
- Open ready PRs against the current default branch. A maintainer-approved release/backport or other integration branch is an explicit, documented exception. If work depends on an unmerged PR, keep it local or draft, name the prerequisite, and rebuild/rebase on the updated target after it merges (including squash merges); check the actual diff and rerun applicable final-head checks before requesting review.
- Follow this repository's existing PR title convention. Describe the concrete behavior or outcome in plain English, not a vague update, internal task ID, unexplained acronym, or agent narration.
- Write a concise, self-contained body: problem and before/after behavior, why the approach is needed, focused changes and non-goals, related issue/acceptance criteria and dependencies, and user-facing compatibility/risk when relevant. Use a closing keyword only when the change actually completes its linked issue.
- Report commands actually run, observed results (including failures/skips), applicable versions and final-head CI links; identify unrun checks and remaining limitations. Distinguish offline/mock checks from real system evidence. Never invent test, review, or approval results, or mark pending work complete. Disclose material agent involvement and actual human verification without generated boilerplate.
- For feature proposals, claimed gaps or significant design changes, separate observed behavior from inference. Test the strongest plausible existing alternative or counterexample, using the actual supported environment for environment-dependent claims where feasible. Prefer the least new contract; stop implementation and correct the issue if its premise is disproved.
- For maintainer-directed changes that add a stable public contract, runtime dependency, or material compatibility/support commitment, record the user need, alternatives, continuing maintenance cost and an explicit local product decision before implementation. Triage or green CI is not product approval; research is not implementation authorization. This does not restrict human-led outside contributors from proposing changes under local contribution rules or add a blanket approval gate for ordinary fixes.
- For a bug fix, include the minimal reproduction and a durable regression check when feasible, or explain why not. Report the environment and classify product, upstream/server or environment limitations; do not hide failures through broad skips or suppressions. For claims about another project, link its evidence as context; keep acceptance, validation and ownership local.
- If adding temporary tooling, identify its purpose, owner, local issue, evidence location and removal/review trigger. Prefer one-off manual execution over permanent CI for one-off work; justify new ongoing CI/test cost. Preserve stable supported tools and existing required checks.
- Before readiness and merge, recheck the base, head, focused diff, dependencies, actual CI/review results and unresolved findings. A skipped/stale/rate-limited bot review is not evidence of review. Preserve the repository's existing CI, security, contributor, independent review and release requirements; this guidance adds no new required check or merge authority.

**Issue titles:** use `feat:`, `bug:`, `docs:`, etc. without a required scope, following the local issue forms and [AGENTS.md](AGENTS.md). **PR/commit titles:** retain Conventional Commits and local CI rules. Triage owns validity, relative priority and size; PR checks own syntax and tested changes.

Thank you for your interest in contributing! This document provides guidelines
and instructions for contributing to the project.

Use English for GitHub issues, pull requests, and comments; localized documentation
is welcome, and no specific tool is required.


## Try CUBRID in five minutes

Before you change a recipe, run one against a real CUBRID server. You need Docker with
Compose v2, `make` and Python 3.11 or later. The first start also downloads the
database image, which takes longer on a slow connection.

**1. Start it.** From your clone of this repository:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r fundamentals/pycubrid/requirements.txt pytest
make try
```

`make try` starts CUBRID on this machine, adds a small sample table and shows its two rows.
Port 33000 must be free: if Docker says it is already allocated, stop the program that uses it.

**2. Query it.** First with CUBRID's own SQL shell, then from Python:

```bash
make csql SQL="SELECT note FROM cookbook_first_cubrid_notes WHERE id = 1"
python quickstart/first-cubrid/01_first_query.py
```

`make csql` without `SQL` opens the shell, where you can type any SQL. End a statement
with `;` and leave with `;exit`. This is a practice database, so create tables and try things.

**3. Change a recipe and run it again.** Run one, and read its output:

```bash
python fundamentals/pycubrid/02_crud.py
```

Now open that file, change the name filter `"%li%"` to `"%an%"` and run it again: the
filtered list shows Diana instead of Alice and Charlie (its heading still says `li`).
Then compare every pycubrid recipe with its recorded output, which is the live check CI
runs for these recipes:

```bash
make verify-goldens VERIFY_PATHS=fundamentals/pycubrid
```

It reports `MISMATCH` for `02_crud.py` and prints the lines you changed. Undo the edit
with `git checkout fundamentals/pycubrid/02_crud.py`, run the check again, and every
recipe passes. Each recipe creates and drops its own `cookbook_` tables.

**4. Stop it.** Remove the sample table, with any rows you added to it, then stop the database:

```bash
python quickstart/first-cubrid/04_cleanup.py
make docker-down
```

`make docker-down` keeps everything else you created for the next `make try`. If a step
fails, see [first-run problems](TROUBLESHOOTING.md). For a slower introduction, follow
the [first CUBRID tutorial](quickstart/first-cubrid/README.md).

**In your pull request.** If you changed SQL, connections, types or transactions, add
the command you ran, the CUBRID version and what it printed.
`make csql SQL="SELECT VERSION()"` shows the version. If you could not run it, say so;
that does not stop you from opening the pull request. Changes to documentation only
do not need this.

## Suggest improvements and credit problem discovery

You can contribute by **finding problems**, not just implementing a ready-made
task. Confusing docs and onboarding, missing tests, an unexpected result or
an awkward workflow are worth reporting. Select **Improvement Idea** from
[New issue](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/new/choose).
One clear observation is enough; the fix, root cause, reproduction and
acceptance criteria can be unknown at intake. Maintainers check duplicates,
evidence, relative priority, ownership and implementation scope during triage.

Keep secrets, private logs, personal data and security vulnerabilities out
of public issues. A suggestion is not permission to implement a new public
feature or to bypass design, safety, CI or release gates. Don't open a
separate issue merely to satisfy a checkbox before a small PR **where local
implementation rules permit a direct PR**; check existing issues and PRs.

When a reported problem leads to a PR, **link the originating issue** and
acknowledge its verified reporter as a reporter. In reviews, distinguish
discovery from code authorship; in curated release notes, preserve the
repository's verified implementation-author credits and, where useful and
allowed, add a separate `reported by @handle` credit. Do not invent
identities or require repetitive credit boilerplate.

## Table of Contents

- [Try CUBRID in five minutes](#try-cubrid-in-five-minutes)
- [Development Workflow](#development-workflow)
- [Adding Examples](#adding-examples)
- [Code Style](#code-style)
- [Pull Request Guidelines](#pull-request-guidelines)
- [Pull request and commit titles](#pull-request-and-commit-titles)
- [Reporting Issues](#reporting-issues)

---

## Development Workflow

Every change to an example ships its implementation, tests, and affected docs
**together**; code without affected doc updates is incomplete. Unaffected docs
retain the existing docs-not-needed process.

All contributions follow the same review and merge policy regardless of
human or AI implementation (OpenCode, Codex, Claude Code, ChatGPT, Copilot,
and other tools). Use required GitHub Actions CI as final test evidence,
including `make check test` and applicable live CUBRID checks. Local
validation is encouraged but not an extra merge requirement. AI reviewers
(Oracle, Copilot and `agent-review`) are optional advisory resources.
The responsible maintainer confirms review findings and final checks
before deciding to merge. Preserve current security and release controls.

The existing documentation/coverage rule, not the review-route requirement, is
checked in CI by `scripts/check_docs_sync.py` (the **Docs sync gate** job).
The gate fails when an example directory is missing from README.md,
and warns when an example ships no `expected/` golden file or `tests/` suite.
Run it locally before opening a PR:

```bash
python3 scripts/check_docs_sync.py
```

Intentional coverage exceptions live in `scripts/docs-sync-allowlist.txt`, one
`path  # reason` per line. The reason is required: an entry without one fails the
gate with an error naming the line.

### Offline contributor checks

From the repository root, install the existing quickstart dependencies and the
small offline test toolchain in a virtual environment:

```bash
python3 -m pip install -r quickstart/5min-fastapi/requirements.txt -r templates/django/requirements.txt pytest httpx sqlalchemy ruff==0.17.7
make check test
```

`make check` is the non-test quality gate: `make lint` (`ruff check`),
`make format-check` (`ruff format --check`), the documentation checks
(`make check-docs`) and the golden-coverage check (`make check-coverage`); none of
them changes a file. `make format` is the only target that rewrites source files
(`ruff check --fix`, then `ruff format`). `make test` (alias `make test-offline`)
runs every offline suite: output-normalizer tests (`make test-normalize`), mocked
quickstart and AI-agent tests, release dependency guards, workflow guards and fake
Make/Compose regression tests. The suite list lives in
`scripts/run_offline_tests.py`, and each suite runs in its own process to avoid
conflicting recipe module names.
`make test` also writes `test-results/test/` (ignored by git, removed by `make clean`, #461):
one JUnit file per suite in `junit/` and `summary.json` with the schema version, the
overall status (`PASS`, `FAIL` or `INCOMPLETE`), per-suite and total counts and the
suites not run after a failure; the last console line repeats the same status and
counts. Coverage is not measured, so `summary.json` says `"coverage": {"measured": false}`
and no `coverage.xml` is written. A failing suite still stops the run and exits 1.
Before a run, its results directory is cleared. If an old artifact cannot be
removed, the runner stops and reports the directory and removal error rather
than reusing stale evidence. Check the reported file permissions or lock before
trying again; a missing results directory is created normally.
These checks require no database and do not prove live CUBRID compatibility;
run the relevant example, a `make verify-*` lane or the full `make verify` against
CUBRID for that evidence (see [Live verification](#live-verification)).
`make clean` removes generated files, caches and test results (`.live-evidence/`,
`test-results/`, `__pycache__`, `.pytest_cache`, `.ruff_cache`, the staged docs pages and `site/`)
and never touches Docker; `make docker-down` (alias `make down`) stops the lab and keeps
its data, and only `make docker-clean` deletes the lab's containers and volumes, database
data included (see [Running Examples](#running-examples)).
CI runs the same `make check test` command on every pull request (see
[CI tiers](#ci-tiers) for which live lanes run on top of it). The blocking
documentation check has its own pinned tools; run it with
`python3 -m pip install -r .github/requirements-docs-check.txt` and `make docs-check`
(see [Documentation checks](#documentation-checks)).
The repository is an example collection, so `pip install -e .` is not supported.

### Agent evaluations

[`agent-evals/`](agent-evals/README.md) holds opt-in benchmark tasks for coding
agents that change recipes (#352): frozen historical fixes with their base SHA,
allowed files, goldens, documentation and the live checks they lack, graded offline
by `scripts/agent_eval.py`. `make agent-eval-check` (part of `make test`)
re-grades the recorded fixtures; it runs no model and needs no database. No
contributor needs an AI tool, and no agent score gates a pull request.
The fixed historical baseline SHA, file allowlists and scoring apply only inside
an opt-in evaluation; ordinary fixes always use current code and real issue
acceptance. If you change
the grader or a task, keep every fixture's `expected.json` truthful and rerun
`make agent-eval-check`. An offline or mocked result never counts as `make verify`
or a live suite: report those as not run when you have no CUBRID.

### Where a check on the tooling belongs

One file owns each kind of check. Add a case there instead of a second copy elsewhere.

| What is checked | Test file |
| --- | --- |
| What a Make target runs, golden comparison, the root Compose lab | `tests/test_make_commands.py` |
| Which CI lanes a change selects, and that the CI gate requires them | `tests/test_ci_scope.py` |
| Live results: when a run may pass, evidence, hidden credentials | `tests/test_live_gate.py` |
| Offline runner results and `summary.json` | `tests/test_report_results.py` |
| Rules for every workflow job: timeouts, permissions, checkout credentials, installs | `tests/test_workflow_*.py` |
| Links, anchors, fences and commands in Markdown (shared with pycubrid) | `tests/test_check_docs_links.py` |

Recipe suites under `templates/`, `quickstart/` and `performance/` test what a reader runs.
They may look alike, but each covers its own copy of the code, so keep them.

### CHANGELOG sections

`CHANGELOG.md` `###` headings use the standard list, in this order and only when
they have content: Upgrade notes, Added, Changed, Deprecated, Removed, Fixed,
Security, Performance, Documentation, CI, Tests. Write `Documentation`, not
`Docs`, and put tooling entries under `CI` or `Changed`. `make check-docs` runs
`scripts/lint_changelog.py`, which enforces this for `[Unreleased]` and for releases
after 0.2.0. A fenced `###` line is entry content, never a heading; a fenced `## [` release
header is an error (the release-notes extractor this lint matches, `extract_release_notes.py`
in pycubrid and cubrid-mcp-server, is not fence-aware and would truncate the Release body); an
unclosed fence is an error. Only fences that start at
column 0 with three backticks are recognised, not tilde or indented/nested fences.

A duplicate `###` heading within one version section is an error only in `[Unreleased]`
and in releases after 0.2.0 (`SECTION_POLICY_CUTOFF`); released history up to 0.2.0 is
never rewritten, and different releases may reuse the same heading names. A duplicate
heading before the first release header is always an error.
`scripts/lint_changelog.py` is identical in pycubrid, sqlalchemy-cubrid,
cubrid-mcp-server and this cookbook except for repository-specific data:
`SECTION_POLICY_CUTOFF`, and here also `PRE_CHANGELOG_TAGS` with the message for an
`[Unreleased]`-only changelog (only this cookbook has tags older than its changelog).

### Dependency updates

`.github/dependabot.yml` keeps dependencies current without flooding the queue:

- **GitHub Actions** — checked weekly; all action bumps arrive as one grouped
  PR. Workflows pin every action by full commit SHA with a `# vX.Y.Z` comment,
  and each action uses the same pin in every workflow;
  `tests/test_dependabot_config.py` (part of `make test`) enforces both.
- **Recipe requirements (pip)** — checked monthly across every standalone
  recipe directory. Updates are grouped by dependency name, so one PR bumps a
  package (for example `flask`) in every recipe that uses it instead of one PR
  per recipe. Major updates of the CUBRID drivers (`pycubrid`,
  `sqlalchemy-cubrid`, `cubrid-mcp-server`) are ignored: their floors are the
  support contract in `SUPPORT_MATRIX.md` and move deliberately.
- Dependabot PR titles use the `chore(deps):` prefix, matching the
  `type(scope): description` title rule.
- `dependabot-auto-merge.yml` enables squash auto-merge for patch and minor
  updates; it completes only after the required checks (`CI Gate` and
  `PR title`) pass. Major updates wait for a maintainer. The `docs-sync` and
  `translation-sync` gates skip Dependabot PRs, since dependency-only bumps
  carry no doc changes.

When a new recipe adds a `requirements.txt` outside the configured
`directories` globs, extend the globs in the same PR; the test above fails
until you do.

### Live verification

The standard sequence is `make test` (offline, no database), then `make verify`.
`make verify` is the full live verification: it
runs `scripts/live_gate.py all`, which reruns every golden and every existing live
pytest suite (it adds no test of its own; each suite runs in its own pytest
process) against real CUBRID databases, fails closed, and records what ran (#416).

`make verify` runs the lanes listed under [Advanced debugging lanes](#advanced-debugging-lanes)
in that order, one at a time, so suites with fixed table names never overlap.
The goldens leave their fixed tables in the `make docker-up` database, so
`CUBRID_TEST_URL` and `CUBRID_DASHBOARD_TEST_URL` must name two further dedicated,
empty databases, distinct from each other and from the `make docker-up` database:

```bash
python3 -m venv .venv && source .venv/bin/activate   # Python 3.11 or later
make deps        # every example's requirements.txt, in one pip call
make docker-up   # the examples' database on localhost:33000
# Two disposable CUBRID containers for the dedicated databases (never your lab container)
docker run -d --name cubrid-verify -p 127.0.0.1:33005:33000 -e CUBRID_DB=testdb cubrid/cubrid:11.2
docker run -d --name cubrid-verify-dashboard -p 127.0.0.1:33006:33000 -e CUBRID_DB=testdb cubrid/cubrid:11.2
export CUBRID_TEST_URL=cubrid+pycubrid://dba@localhost:33005/testdb
export CUBRID_DASHBOARD_TEST_URL=cubrid+pycubrid://dba@localhost:33006/testdb
make verify
docker rm -f cubrid-verify cubrid-verify-dashboard
```

Wait until the containers accept connections before running a lane (the gate
reports them as unreachable otherwise). A full run took about 6.5 minutes on
CUBRID 11.2. `make verify` first checks every URL, every server and the installed
example dependencies, and runs nothing if one of them fails. The lanes fail closed
(`CUBRID_LIVE_GATE=1` by default; `1`/`true`/`yes`/`on` enable it,
empty/`0`/`false`/`no`/`off` disable it, any other value is a usage error). Under
the gate a lane fails, with a nonzero exit, when:

- a URL it needs is missing, unreachable or not `cubrid+pycubrid://` (no SQLite
  fallback), names the `make docker-up` database, or the dashboard URL names the same
  database as `CUBRID_TEST_URL`; or the `make docker-up` database is unreachable;
- a dedicated database already holds any `cookbook_*` table before the lane: the
  suites drop and recreate their own tables, so use a dedicated, empty database;
- any suite fails, collects no test or skips a test, or a suite whose conftest prints a
  database header (the Flask, FastAPI recipe and dashboard suites) does not print
  `database: live CUBRID (...)`. The Django and async-worker suites print no header:
  they skip without `CUBRID_TEST_URL` (a gate failure) and fail on a
  non-`cubrid+pycubrid` URL;
- a suite leaves new tables behind or drops a table that existed before it ran
  (compared with a snapshot taken just before that suite; the quickstart may keep
  its own table);
- a golden fails, is skipped, or no golden ran.

The gate also drops `PYTEST_ADDOPTS` and `PYTEST_PLUGINS` from the suites'
environment. Only a gated run can PASS: `CUBRID_LIVE_GATE=0 make verify-django-celery` keeps the
suites' own skips for exploration, and its summary says
INCOMPLETE at best. The full `make verify` always runs gated, whatever
`CUBRID_LIVE_GATE` says; run directly without the gate, `scripts/live_gate.py all`
exits 3 for INCOMPLETE, never 0. The summaries count the root FastAPI template's
SQLite startup test apart from the live totals (`non_live_totals`). After an interrupted run, drop the leftover `cookbook_*` tables
in the dedicated databases or use fresh containers.

Each lane replaces only `.live-evidence/<lane>/` (ignored by version control; other
lanes' files there are kept) with one JUnit XML file and log per suite (the golden
lane keeps its log and a `results.tsv` with one line per golden) plus `summary.json` and
`summary.txt`: the commands, commit SHA, the Python, driver and framework versions of the
interpreter that runs pytest (`PYTHON`), the CUBRID server versions and the
selected/passed/failed/skipped counts and case outcomes per suite. `make verify` also
writes `.live-evidence/verify-summary.json` and `verify-summary.txt`, which report the
golden comparisons and the pytest lanes separately and name every failed golden.

Every live run also writes `test-results/verify/` (#462; ignored by version control,
removed by `make clean`), next to `make test`'s `test-results/test/` and built with the
same `scripts/report_results.py` helpers:

- `summary.json`: `schema_version`, the overall `status` (`PASS`, `FAIL` or
  `INCOMPLETE`), `scope` (`full` or `partial`) and `partial`, total counts, and one
  `lanes` entry per lane with its status, whether it `executed`, its counts, JUnit file,
  logs and failure reasons. A lane that never ran is `INCOMPLETE` with
  `"executed": false` and is listed in `not_run`, so a summary never reads `PASS` without
  every listed lane having run; the full `make verify` lists all seven lanes.
- `environment.json`: the command, the Python version and platform, the package versions
  of the interpreter that runs pytest, the CUBRID server versions with their URLs
  (password hidden), the commit, and the GitHub Actions workflow, job and run id when set.
- `junit/<lane>.xml`: one JUnit file per pytest lane (the goldens lane has none; its
  `results.tsv` is under `logs/goldens/`), and `logs/<lane>/`: the lane's logs and
  `summary.txt`.
- `summary.md`: `summary.json` rendered as a Markdown table, for a CI step summary.

The last console line, `verify results: <STATUS> (<scope>) <lane> <STATUS>, ... ->
test-results/verify/summary.json`, is built from `summary.json` alone. `make verify`
empties the directory first. A focused lane replaces only its own lane's files, and its
`summary.json` merges the other lanes recorded there for the same commit (records of
another commit are deleted), so consecutive `make verify-*` runs, as in the pull-request
smoke lanes, end with one summary of all of them; it stays `partial`. Database passwords
from `CUBRID_TEST_URL` and `CUBRID_DASHBOARD_TEST_URL`, as given, percent-encoded or
XML-escaped, are replaced with `***` in every file of `test-results/verify/` and
`.live-evidence/`. `.live-evidence/` keeps its layout for at least one release, because
`smoke-test.yml` and the pull-request smoke jobs read and upload it; new tooling should
read `test-results/verify/`.

Only a complete `make verify` run reports the full verification. Every other run is
labeled `PARTIAL` (#460): `make verify-goldens` (whether scoped by `VERIFY_PATHS` or
not) ends its output with a `PARTIAL: checked only the goldens under: <roots>` line,
and a focused lane (`make verify-quickstart`, `verify-web`, ..., or
`scripts/live_gate.py <lane>`) prints `PARTIAL: checked only the <lanes> lane(s)`,
repeats it in that lane's `summary.txt` and records `"partial": true` in its
`summary.json`. The lanes that `make verify` itself runs and its
`verify-summary.json` record `"partial": false`. A `PASS` or `Results:` line from a
partial run therefore never means the full verification passed; the label does not
change which goldens or suites run.

`make verify` is always the full verification: an exported `VERIFY_PATHS` does not
narrow it, and `make verify VERIFY_PATHS=<dirs>` on the command line fails with a
one-line message that names `make verify-goldens VERIFY_PATHS=<dirs>`, the partial
check of only the goldens under those roots (#437). CI calls the same targets: `smoke-test.yml` runs the
full `make verify` on CUBRID 11.4, and on 11.2 too on its weekly, manual and release runs, and the pull-request smoke lanes run
`make verify-goldens VERIFY_PATHS=<roots>` and the focused `verify-*` lanes their
changed paths select (see [CI tiers](#ci-tiers)). The other pull-request recipe
jobs keep their own per-recipe environments.

### Advanced debugging lanes

Use these to debug one family after `make test` and `make verify` (or instead of a
full run while iterating). Each lane runs on its own, prints `PARTIAL`, and a pass
is never the full verification (see the `PARTIAL` rules above). `make verify-templates`
runs `verify-web`, `verify-django-celery` and `verify-dashboard`; `make demo` starts
the database and runs `verify-goldens`.

| Lane (`make` target) | What runs | Database |
|----------------------|-----------|----------|
| goldens (`verify-goldens`) | every `expected/*.expected` golden, see [Golden Verification](#golden-verification) | the `make docker-up` database |
| `verify-quickstart` | `quickstart/5min-fastapi/tests/test_live.py`: `/health` and CRUD (#420) | the `make docker-up` database (the app connects to port 33000 and `testdb` only); it keeps its own `cookbook_quickstart_items` table |
| `verify-performance` | `performance/tests/test_benchmarks.py`: the five migration goldens and the three benchmarks (#423), see [Performance and migration lane](#performance-and-migration-lane) | the `make docker-up` database (the scripts hard-code it) |
| `verify-web` | `templates/flask/*/tests`, `templates/api-service-fastapi/recipes/*/tests`, `templates/batch-etl/tests`; `templates/api-service-fastapi/tests` (root template startup and `/health`) | `CUBRID_TEST_URL`; the root template test uses SQLite by design and is reported as startup-only, not live evidence or quickstart coverage |
| `verify-django-celery` | `templates/django/tests`, `templates/async-worker/tests` | `CUBRID_TEST_URL`; Celery tasks run directly (`.run()` / eager `.apply()`), without Redis or a worker |
| `verify-ai-agent` | `templates/ai-agent/tests/test_live.py`: agent state, MCP tools and RAG, each script run twice (#422) | `CUBRID_TEST_URL` |
| `verify-dashboard` | `templates/dashboard/tests` | `CUBRID_DASHBOARD_TEST_URL`: the suite drops and recreates its FK-linked tables |

### CI tiers

Two workflows share live CUBRID validation (#222). `scripts/ci_scope.py`
classifies each `ci.yml` run from its event and changed paths; a lane starts only
when selected, and the single required `CI Gate (all checks must pass)` accepts a
skipped lane only when the classifier said `false` for it. A failed, cancelled or
unexpectedly skipped lane, or a failed classification, fails the gate.

| Tier | When | What runs |
|------|------|-----------|
| 1 — cheap checks | every pull request | Ruff, `make check`, docs-sync, docs-check, doc-lint, classification and the gate; the strict docs-site build |
| 2 — path-selected live lanes | pull requests | only the touched family on CUBRID 11.4 / Python 3.12: Flask/FastAPI → the changed recipes' own suites (representative suites for shared files, see below); dashboard, async-worker, Django → their suite; CQRS recipe → its pinned job; golden examples → `Smoke Tests (CUBRID 11.4)` with `make verify-goldens` scoped to the touched examples; the FastAPI quickstart, `performance/` (and `performance/tests/test_benchmarks.py`) or AI-agent code (and `templates/ai-agent/tests/test_live.py`) → the same lane with every golden and the focused `make verify-quickstart` / `verify-performance` / `verify-ai-agent` lane; other files in example trees → the same lane with every golden and all three focused lanes |
| 2 — fan-out | pull requests changing shared live infrastructure (`Makefile`, `docker-compose.yml`, `scripts/normalize_output.sh`, readiness/coverage scripts), `ci.yml`, `scripts/ci_scope.py` or `.github/actions/` | every live lane, both smoke lanes and CQRS on 11.2 + 11.4 with every golden (`make verify-goldens VERIFY_PATHS=.`) and all three focused lanes, Python 3.11 + 3.14 compatibility |
| 3 — Python compatibility | push to `main`, weekly schedule, manual `ci.yml` run; pull requests changing `fundamentals/pycubrid`, `fundamentals/sqlalchemy` or fan-out paths | 3.11–3.14 on broad events; 3.11 + 3.14 endpoints on those pull requests |
| 4 — broad smoke | `smoke-test.yml`: push to `main`, daily schedule, weekly schedule, manual run, release verification (`repository_dispatch` / `workflow_call`) | the full, fail-closed `make verify` (every golden and every live suite: quickstart, migration and performance, Flask/FastAPI, Django/Celery, AI agent, dashboard), then `make verify-ai-agent` again, on job-owned CUBRID containers (Python 3.12): 11.4 only for a push to `main` and the daily schedule; 11.2 + 11.4 for the weekly schedule (Mondays), manual runs and release verification, which also adds one CUBRID 11.4 cell on Python 3.11, the supported minimum (#480) |

- Docs-only pull requests (`*.md`, `docs/`, `mkdocs.yml`, …) start no live CUBRID,
  except `SUPPORT_MATRIX.md`, which documents the driver floors.
- `Driver floors (CUBRID 11.4)` (#241) installs every documented driver floor
  exactly (`scripts/driver_floors.py`, one virtual environment per floor set,
  Python 3.12) and diffs representative goldens against live CUBRID 11.4. It runs
  on pull requests that change `SUPPORT_MATRIX.md`, the floor checker or lane, or
  the `requirements.txt` of a directory the lane runs (`ci_scope.FLOORS`), on the
  weekly `ci.yml` schedule and on manual `ci.yml` runs — not on pushes to `main`,
  since the floors are fixed releases; edits to a lane directory's code do not select it, the weekly schedule covers them. One job, about 3 minutes.
  Unknown paths fail closed to every recipe family lane and the 11.4 smoke lane
  with every golden (`make verify-goldens VERIFY_PATHS=.`) and all three focused
  lanes.
- CUBRID 11.2 runs on a pull request only for version-sensitive changes:
  `smoke-test.yml`, `scripts/release_smoke.py`, `scripts/mcp_smoke.py`, the
  fan-out paths, or recipe 10's `requirements.txt` (CQRS job only).
- `fundamentals/parameterized-queries`, the only example directory with no live
  consumer, is covered by the offline checks only, on every event.
- The PR smoke lanes (`.github/actions/pr-smoke`) use the same commands as a
  local run: `make deps` under the selected driver constraints,
  `make verify-goldens VERIFY_PATHS=<roots>` for the scoped goldens, then the
  focused lanes `scripts/ci_scope.py` names in `smoke_lanes`, one at a time on the
  examples database: `make verify-quickstart` (about 1 s) for
  `quickstart/5min-fastapi/` (other than Markdown), `make verify-performance` (about a
  minute, bounded at 5 minutes) for `performance/` and
  `performance/tests/test_benchmarks.py`, and `make verify-ai-agent` twice on a
  second, dedicated CUBRID container (`CUBRID_TEST_URL`; about 20 s each) for
  `templates/ai-agent/` and `templates/ai-agent/tests/test_live.py` (#425, #426, #428). Each of
  these paths runs every golden, even beside a changed golden root. Fan-out, CI
  policy, release smoke, unknown paths and example-tree files outside a golden root
  select all three lanes. Each smoke job appends `test-results/verify/summary.md` (one
  table of every live lane it ran, see [Live verification](#live-verification)) to the
  job's step summary, collects the CUBRID container and server logs into
  `test-results/cubrid-logs/` after a failure, and uploads `test-results/` and
  `.live-evidence/` once, as the `live-evidence-pr-cubrid-<version>` artifact with
  `test-results/` and `.live-evidence/` folders (also when it fails; 14-day
  retention; an upload failure never fails the lane). These steps add no permission,
  secret or trigger.
- The Flask/FastAPI lane (#227) runs the `tests/` suite of each changed recipe
  root (`ci_scope.web_suites`: a `templates/flask/` or
  `templates/api-service-fastapi/recipes/` recipe, the root FastAPI app or
  `templates/batch-etl`), each
  in a fresh venv with only its own `requirements.txt` and its own pytest
  process, against one CUBRID 11.4 container. Shared Flask/FastAPI files (for
  example `templates/flask/requirements.txt`), fan-out paths and unknown paths
  add the representative suites (`templates/flask/01-basic-crud`,
  `templates/api-service-fastapi/recipes/01-basic-crud`, the root FastAPI app).
  The representatives run on top of the changed recipes and never count toward
  the cap: at most `MAX_WEB_SUITES` (25) changed recipe roots run per pull
  request. A suite takes about 11 s, so the cap covers every suite in the
  repository (24 today; `tests/test_ci_scope.py` fails when a new recipe
  outgrows it), and a grouped Dependabot bump runs every suite it touches.
  Should changed roots ever exceed the cap, the first 25 by name and the
  representatives run, and the rest (`ci_scope.web_suites_skipped`) get a
  `::warning::` each and a "Not validated before merge" list in the job
  summary, so a green gate is never presented as their coverage; for live
  evidence before merging, run
  `gh workflow run smoke-test.yml -R cubrid-lab/cubrid-cookbook-python --ref <branch>`,
  otherwise `smoke-test.yml` covers them after merge.
  `dependabot-auto-merge.yml` does not read this list: with the cap above the
  suite count it cannot be non-empty on a real pull request. Recipe 10 runs
  only in its CQRS job. Every selected suite must pass at least one test
  (checked on pytest's final summary line) within 10 minutes, or the lane and
  `CI Gate` fail.
- `smoke-test.yml` runs the full `make verify` on three job-owned CUBRID
  containers of the matrix version: the examples database (`localhost:33000`,
  goldens, quickstart and performance), `CUBRID_TEST_URL` (`:33100`; web,
  Django/Celery, AI agent) and `CUBRID_DASHBOARD_TEST_URL` (`:33200`). It never
  passes `VERIFY_PATHS`, which `make verify` refuses on the command line. `make verify-ai-agent` then runs a second time on the same database, and
  both runs keep their evidence (`ai-agent-run-1/`, `ai-agent-run-2/`). The job
  uploads `.live-evidence/` once as `live-evidence-cubrid-<version>` (also when it
  fails, with `continue-on-error` so the upload can never change the release
  smoke result; a release workflow call uploads none into the caller's run).
- `smoke-test.yml` does not run on pull requests, so no pull request repeats the
  broad 11.2/11.4 matrix. Its exact release verification inputs, outputs and
  fail-closed reporting are unchanged. To test a change to it before merging, run
  `gh workflow run smoke-test.yml -R cubrid-lab/cubrid-cookbook-python --ref <branch>`.
- The check names `Smoke Tests (CUBRID 11.2)` and `Smoke Tests (CUBRID 11.4)`
  now come from the two `ci.yml` pull-request smoke lanes
  (`.github/actions/pr-smoke`). When the classifier skips a lane its check
  reports *skipped*. `CI Gate` enforces every selected lane, including these
  two, so the lanes are not separate required checks (see
  [Main branch protection](#main-branch-protection)).
- On `main` and schedule events `ci.yml` runs only what `smoke-test.yml` does not
  cover (Python 3.11–3.14 and the CQRS pins: on 11.4 for a push to `main`, on
  11.2 + 11.4 for the weekly schedule and manual runs, #480); its other live jobs
  report skipped there.
- Dependabot grouping is unchanged. A grouped multi-directory recipe bump starts
  only the families it touches (for example a Flask bump: one Flask/FastAPI lane)
  plus the cheap checks; a GitHub Actions group bump edits `ci.yml` and therefore
  fans out.
- The `smoke-test.yml` schedule stays daily: between 2026-09-01 and
  2026-10-07, 10 of 37 scheduled runs failed in `make verify`, most on days
  without a `main` push (2026-09-03 to 09-08, 09-25/26), so main pushes alone
  would have detected those regressions days later.
- **Per-event CUBRID cadence (#480).** Routine runs keep one full, fail-closed
  signal without repeating the historical server every time: a push to `main` and
  the daily cron (`0 0 * * 0,2-6`) run `make verify` on CUBRID 11.4 only; the
  weekly cron (`0 0 * * 1`, the Monday of the weekly `ci.yml` schedule; the daily
  cron skips Monday, so no slot runs both) and manual runs keep 11.2 + 11.4.
  Release verification (`repository_dispatch`, a pinned manual run, `workflow_call`
  and candidate mode) keeps exactly the three cells in
  `scripts/release_smoke.py` `RELEASE_CELLS`. The verify matrix narrows only for
  those two exact routine cases, so any other event or cron string runs both
  versions; `tests/test_ci_scope.py` evaluates the matrix expressions for every
  event, including a workflow call made from a caller's push or schedule.
- **Newest CUBRID image check (#480), advisory.** The weekly smoke run (and a
  manual full smoke) also runs the `Newest CUBRID image (advisory)` job: it pulls
  `cubrid/cubrid:latest` and `cubrid/cubrid:11.4` once, records each image digest
  and `cubrid_rel` engine version in the run summary, and lets
  `scripts/latest_server.py` decide. The same digest is reported as the
  newest-stable image with no extra database; every smoke cell records the image
  it actually ran (digest and `cubrid_rel`) in its own summary, so the run's 11.4
  cells tested that image only if they show the same digest;
  a `latest` that is not a newer engine build needs nothing more; only a newer
  build gets a focused canary (`SELECT VERSION()` on the running server, then
  `make verify-goldens VERIFY_PATHS=fundamentals/pycubrid`) on its immutable
  `cubrid/cubrid@sha256:…` reference. A failed pull or lookup is reported as
  UNVERIFIED (a warning), never as passed. The job is `continue-on-error`, is not
  part of the release report, and never changes `SUPPORT_MATRIX.md` or the
  release cells; a newer series is added to the support set only by a reviewed
  pull request. The `develop` and prerelease tags are never pulled.
- **Advisory driver-main lane (#239), never gated.** `.github/workflows/driver-main.yml`
  installs `pycubrid` and `sqlalchemy-cubrid` from their `main` branches (pinned
  to the commits resolved at the start of the run, and verified after install)
  and runs `make verify` on representative golden directories against CUBRID
  11.4. It has no schedule of its own: the weekly `ci.yml` schedule calls it
  (job `driver-main-advisory`, outside `CI Gate`), and it can be dispatched with
  `gh workflow run driver-main.yml -R cubrid-lab/cubrid-cookbook-python`. A
  scheduled call is skipped when neither driver's `main` has a commit from the
  last 8 days, and the lane runs only in the upstream repository. Its recipe job
  has `continue-on-error`, so a break leaves the run green; the run summary and
  one tracking issue ("ci: cookbook recipes failing against driver main",
  opened with the `ci`, `priority: medium` and `size: S` labels, commented on and
  closed automatically) carry the signal. The issue is
  closed only by the next run that actually executes the recipes; when both
  drivers are idle for 8 or more days, close it with a manual dispatch on `main`
  once the recipes pass (a dispatch from another branch never touches it). No pull
  request runs it, and it cannot block a merge.

Measured before/after (#222; "before" = median of real runs since 2026-10-03 with
the current job set; "after" = the classifier applied to the files of the last 40
merged pull requests, using the same per-job median durations; billed minutes
round each job up to a whole minute):

| Event | Before jobs (live) | Before job-min / billed | After jobs (live) | After job-min / billed |
|-------|-------------------|-------------------------|-------------------|------------------------|
| Docs-only PR | 21 (12) | 13.3 / 24 | 10 (0) | 1.6 / 10 |
| Dependabot pip recipe bump | 21 (12) | 13.3 / 24 | 11 (2) | 2.9 / 11 |
| Path-selected PR (median of `pr` tier) | 21 (12) | 13.3 / 24 | 11.5 (2) | 4.3 / 13 |
| CI or shared-infrastructure PR | 21 (12) | 13.3 / 24 | 20 (10) | 13.7 / 26 |
| Last 40 merged PRs, total | 840 (480) | 532 / 960 | 598 (204) | 323 / 734 |
| Push to `main` (`ci.yml` + `smoke-test.yml`) | 21 (12) | 16.3 / 28 | 17 (8) | 11.9 / 22 |
| Schedule | 2 (2) daily | 6.1 / 7 per day | unchanged daily, plus `ci.yml` weekly 15 (6) | + ~5.7 / 15 per week |

Measured for #480 (median job durations of the last 10 successful runs per event
before 2026-10-25; billed minutes round each job up): `smoke-test.yml` push jobs
took 5.6 min (11.4) and 4.9 min (11.2), scheduled jobs 3.9 min (11.4) and 3.7 min
(11.2), and the `ci.yml` CQRS 11.2 job 0.8 min. The newest-image job is new and
not yet measured.

| Event | Before live jobs | Before job-min / billed | After live jobs | After job-min / billed |
|-------|------------------|-------------------------|-----------------|------------------------|
| Push to `main` (smoke + CQRS) | 4 | 12.1 / 13 | 2 | 6.4 / 7 |
| Daily schedule (Tuesday–Sunday) | 2 | 7.7 / 8 | 1 | 3.9 / 4 |
| Weekly schedule (Monday) | 2 | 7.7 / 8 | 2, plus the advisory newest-image job | 7.7 / 8, plus that job |
| Schedules, per week | 14 | 53.7 / 56 | 8, plus 1 advisory | 31.3 / 32, plus that job |

---

### Job timeouts

Every executing job sets an integer `timeout-minutes` instead of GitHub's
360-minute default (#228): 2–5 minutes for gates and small jobs, 10 for lint and
the docs build, 15 for the offline checks and the docs deploy, 30 for the PR smoke
lanes, and 60 for `smoke-test.yml`'s `verify` job, whose step-level timeouts add up
to 57 (plus a few untimed setup steps; the observed maximum is 4 minutes).
Jobs that call the organization's reusable workflows (`doc-lint`, `live-smoke`)
cannot set a timeout; those callees are an exact allowlist.
`tests/test_workflow_timeouts.py` (run by `make test`) reads every workflow and
fails when an executing job lacks a bounded timeout, when a new external caller is
not allowlisted, or when `CI Gate` loses `if: always()` or its short timeout.

## Adding Examples

### Guidelines

1. **Every example must work** — verify against a live CUBRID instance before submitting
2. **Prefix all table names** with `cookbook_` to avoid conflicts
3. **Include a README** for each example with setup and run instructions
4. **Follow the existing directory structure**:

```
quickstart/          # 5-minute getting-started examples
fundamentals/        # Core CUBRID operations with Python
templates/           # Production-ready application templates
migration/           # Migration guides (Java → Python, CUBRIDdb → pycubrid)
performance/         # Benchmark-backed optimization patterns
pitfalls/            # Common mistakes and fixes
docs/                # Internal docs (PRD, agent playbook)
```

### Running Examples

```bash
# Start CUBRID
make docker-up

# Example: run a FastAPI template
cd templates/api-service-fastapi/recipes/01-basic-crud
pip install -r requirements.txt
uvicorn main:app --reload

# After stopping Uvicorn, return to the repository root for a fundamental
cd ../../../..
python fundamentals/pycubrid/01_connect.py
```

The root `docker-compose.yml` defines one service, `cubrid` (database `testdb`,
image `cubrid/cubrid:${CUBRID_VERSION:-11.2}`). It has no fixed container name or
host name: `CUBRID_DB_HOST: localhost` registers the database for `localhost`, so a
container recreated by `docker compose down` and `up` opens the database kept in the
named volumes. The broker is published on `127.0.0.1` only, because the lab's `dba`
account has no password.

The Docker lifecycle is `make docker-up`, `make docker-down` and `make docker-clean`;
`make up` and `make down` are aliases of the first two, and `make status` runs
`docker compose ps`. `make docker-down` removes the containers and the network and
keeps the volumes; `make docker-clean` also deletes the volumes, database data
included.

`make try` runs `make docker-up` and then shows the sample table of the
[first CUBRID tutorial](quickstart/first-cubrid/README.md). It runs the tutorial's
`02_save_and_verify.py` only when the table is missing, so a rerun keeps your rows;
`python quickstart/first-cubrid/04_cleanup.py` removes that one table. The script always
connects to port 33000, so `make try` stops if `CUBRID_TEST_PORT` names another port. `make csql`
opens the `csql` shell in the running container (`;exit` leaves it), and
`make csql SQL="..."` runs one statement and exits. `csql` commits each statement by
default. Inside double quotes the shell reads `$`, so write `\$`
for a dollar sign: `make csql SQL="SELECT '\$5'"` selects `$5`.

`make docker-up` starts Compose, then waits up to 120 seconds for the existing
in-container `csql` query to succeed. Each probe and failure diagnostic has a
5-second limit. To adjust these waits, use `UP_TIMEOUT`, `UP_PROBE_TIMEOUT`, and
`UP_INTERVAL`, for example `make docker-up UP_TIMEOUT=180`. Image pull/start time occurs
before the readiness deadline. This query checks the database inside the
container; it does not verify the driver's CAS connection. On failure the
command exits nonzero and prints bounded Compose status/log diagnostics, leaving
the containers and data available for inspection.

`CUBRID_TEST_PORT` publishes the broker on another host port (default `33000`), for
example `CUBRID_TEST_PORT=33005 COMPOSE_PROJECT_NAME=cookbook-verify make docker-up`
for a second lab next to the default one. The examples, their goldens and the
`make verify` lanes that use the examples database connect to `localhost:33000`, so
run them against a lab on the default port; a lab on another port is reachable only
through a URL such as `CUBRID_TEST_URL`.

The root Compose image defaults to CUBRID 11.2. Select another version without
editing the file: `make docker-down`, then `CUBRID_VERSION=11.4 make docker-up` (combine with
`UP_TIMEOUT=180` if needed). These commands retain the existing volume; changing
the server image is not a database-format upgrade. Use fresh, isolated test data
when switching incompatible versions, and never delete existing data implicitly.

### Golden Verification

Runnable examples are checked against committed golden output with `make verify-goldens`
(part of the full `make verify`),
which discovers each committed `<dir>/expected/<name>.expected`, runs the matching
`<dir>/<name>.py`, pipes it through `scripts/normalize_output.sh`, and diffs the
result against that golden file. When you add a one-shot example, capture its
golden output so CI can guard it.

`make verify-goldens` checks all goldens by default; use `VERIFY_PATHS=<directory>` to
select example roots (the pull-request smoke lanes and the driver-main canary call
it this way); it is a partial check. `make verify VERIFY_PATHS=<directory>` fails and
points to it. The comparison itself lives in `scripts/verify_goldens.sh`. Empty/missing roots, zero golden targets, a missing script
for an expected file, discovery/read errors, and failed scripts or normalizers
all fail the command. A successful summary has at least one pass and no failures
or skips. Ordinary recipe failures are collected so the remaining selected
recipes still produce diagnostics.

To reproduce it from a clean checkout, use a Python 3.11+ virtual environment and
run `make docker-up`, `make deps`, `make verify-goldens`. `make deps` installs `pytest`,
`pytest-asyncio`, `sqlalchemy-cubrid[pycubrid]` and the `requirements.txt` of every example (the
golden-backed ones and those of the live suites, `scripts/example_requirements.py
--all`) in one pip resolver call, so `PIP_CONSTRAINT` applies to all of them. The
golden-backed discovery (a directory that owns `expected/`; the same script without
`--all`) backs `scripts/release_smoke.py install-examples` in CI; it fails, and so
does `make deps`, if a `requirements.txt` path contains whitespace. Before running
anything, `make verify-goldens` checks that the
selected examples' requirements are installed and stops once with "run
`make deps` first" if not.

The dependency preflight uses `packaging` (installed with pytest by `make deps`)
to parse PEP 508 requirements and evaluate environment markers against the
Python interpreter and platform running the check. Inapplicable requirements
are skipped before looking up installed distributions. Applicable requirements
remain presence-only checks: versions and extras are not resolved. Pip options
and includes such as `-r` are ignored, not followed recursively; other unsupported
lines fail with their file and line number. Listing requirement files still
uses only the standard library, so initial `make deps` discovery works before
the checking tools are installed.

Each script runs through `scripts/run_example.py` with a `VERIFY_TIMEOUT`
wall-clock limit (default 60 seconds; the slowest golden took about 7 seconds on
CUBRID 11.4) and stdin redirected from `/dev/null`. The script runs in its own
process group, and the whole group (including helpers it started) is killed on
timeout, when the script exits, and when the runner gets SIGINT, SIGTERM or
SIGHUP (it then exits 128 + the signal number). The runner is POSIX-only and
exits with "run_example.py requires POSIX process groups" elsewhere. Every
result is classified as `✓ PASS`, `✗ MISMATCH` (with a diff), `✗ EXEC-ERROR`
(exit status and the last 20 output lines; a script killed by a signal N reports
128 + N), `⏱ TIMEOUT` (the last 20 lines; only when exit 124 comes with the
runner's `run_example: timed out after` line, so a script that itself exits 124
is an `EXEC-ERROR`),
`✗ NORMALIZE-ERROR`, `✗ READ-ERROR` (golden read error) or `? SKIP`, and the
summary counts each class. Under GitHub Actions each failure also emits an
`::error file=...::` annotation.

### Performance and migration lane

`make verify-performance` (also part of `make verify`) runs
`performance/tests/test_benchmarks.py` against the database
the examples hard-code (`localhost:33000`, `testdb`, `dba`; `make docker-up` and
`make deps` first) and writes a JUnit report and a summary to `.live-evidence/performance/`
(ignored by git). It has two groups, reported as separate JUnit classes:
`TestMigrationGoldens` runs the five `migration/java-to-python` goldens with the
`make verify` comparison (`scripts/run_example.py`, `scripts/normalize_output.sh`,
`expected/*.expected`), and `TestPerformanceBenchmarks` runs the three
`performance/*/benchmark.py` scripts. A benchmark passes when it exits 0 within
its time limit, prints every comparison line with a finite, nonnegative time and
the workload it was configured for, prints no error or traceback, and leaves no
benchmark table behind, also when a failure is injected after the table is
created; after each test that runs a script, an unrelated sentinel table must be
unchanged (a failure names that test). Timings are never
compared with each other or with a threshold, and never go into a golden. The
report records the CUBRID server, Python, pytest and driver versions.
The lane runs with `CUBRID_LIVE_GATE=1`: an unreachable database or a missing
driver fails every database test (the run fails), and the lane also fails if
the report counts a skipped test or the scripts leave or drop a table. The scripts use fixed table names
(`cookbook_fetch_test`, `cookbook_bulk_test`, `cookbook_jdbc_*`,
`cookbook_sensors`), so do not run `make verify-performance` at the same time as another
`make verify-performance`, `make verify` or a manual benchmark run against the same database. Without the variable, `pytest performance/tests/test_benchmarks.py`
skips when no database answers. A full run took about a minute on CUBRID 11.2
(longer on slow machines; the `bulk-insert` per-row COMMIT dominates). When you
change a benchmark, run it twice in a row to show that no stale table is left behind.

This is enforced: `scripts/check_expected_coverage.py` (run by `make verify` and
the smoke-test workflow) fails if any runnable `<dir>/*.py` inside a directory
that owns an `expected/` folder has no matching `expected/<name>.expected`
golden. To opt a script out, add it to `scripts/verify_exclusions.txt` with a
reason — but prefer making the example deterministic and adding a golden.

#### Dependency floors

Every standalone example/template `requirements.txt` is installed on its own
(`pip install -r requirements.txt` in that directory, per its README), so an
unversioned `pycubrid`/`sqlalchemy-cubrid` line can silently resolve to a
release far below anything this cookbook runs against. `SUPPORT_MATRIX.md`'s
"Driver & Framework Versions" table is the single documented floor
(`pycubrid>=1.6.1`, `sqlalchemy-cubrid>=1.0`); recipes that need more pin a
higher floor only when SUPPORT_MATRIX.md explains why (the `[^async]`
footnote's "advanced" SQLAlchemy recipes at `>=1.4.2` and `fundamentals/async` at `>=1.5`;
`fundamentals/orm-basics` and the full example apps under `templates/` at the
`>=1.7,<2` line the drivers are actually published as; `fundamentals/pycubrid`
at `>=1.9,<2` for errno-carrying batch errors, the CAS-session fix and typed collection binding;
`fundamentals/sqlalchemy` at `pycubrid>=1.9,<2` and `sqlalchemy-cubrid>=1.9` for typed collection binding).
`scripts/check_dependency_floors.py` (run by `make check`) fails on a bare
driver requirement, a floor below its applicable minimum, or an undocumented
custom floor — add it as a named exception in both the script and
SUPPORT_MATRIX.md instead of pinning it ad hoc. The checker accepts extras
(`sqlalchemy-cubrid[pycubrid]>=1.0`) and spaces around the specifier. Floors are
also installed and run: the `Driver floors (CUBRID 11.4)` CI lane
(`scripts/driver_floors.py`, see [CI tiers](#ci-tiers)) installs each floor with
`==` and runs representative goldens; a new directory-specific floor must be
added to a floor set there, or `tests/test_dependency_floors.py` fails. Run it
locally against `make docker-up` with `python scripts/driver_floors.py run`.

#### Release smoke dependencies

The smoke job selects `pycubrid` and `sqlalchemy-cubrid` from the package index,
then freezes their exact installed versions with `scripts/release_smoke.py`.
Every subsequent dependency install uses these constraints, including example
requirements, AI-agent and framework test dependencies, and the MCP server. An incompatible
requirement fails the job instead of replacing a selected driver.

After all installs, the job checks the driver versions and package-index origin
before recording **Tested upstream versions** and running examples or suites.
The AI-agent suite runs twice only after this final verification, on PRs too.
A same-version VCS or local install is also rejected. Golden-backed requirements
must use published driver releases; the `pycubrid`, `connect`, and `orm-basics`
fundamentals require the current `>=1.7,<2` release line.

Release dispatches accept `pycubrid`, `sqlalchemy-cubrid`, or `cubrid-mcp-server`
with a canonical `vMAJOR.MINOR.PATCH` ref, matching the upstream dispatch format.
The job reads the event JSON, validates the request before installation, and
installs that exact release from PyPI. Before installing, it polls the PyPI JSON
API (`https://pypi.org/pypi/<package>/<version>/json`, anonymous, no token) until
that exact version is listed with at least one wheel or sdist, backing off
5, 10, 20, then 30 seconds between polls within a 600-second wall-clock budget.
HTTP errors, malformed JSON, another version or a release without files all
count as "not served yet"; when the budget runs out the job fails with
`PyPI does not serve <package>==<version> after N s (<last reason>)`, naming
the last error or what PyPI served instead (version and wheel/sdist count),
and never falls back to another version. This absorbs stale PyPI CDN nodes, which on 2026-10-09 hid a
fresh driver upload from one smoke cell for about 95–106 seconds while the other
cell already installed it. Because the JSON API and the simple index can still
briefly disagree, the install itself (`pip install --no-cache-dir`) is then
retried up to six times, with a 60-second installer timeout and 10 seconds
between attempts (at most 410 seconds). The *Select released drivers* step allows
20 minutes for both budgets. Runs without a requested release never poll PyPI.
The requested package is pinned through later installs and checked again for its
exact version and package-index origin before tests.

The intentional MCP git-tag fallback applies only when MCP is not the requested
package. Its actual origin remains visible in the result summary. Requested
releases always use the exact PyPI artifact. The final summary runs on failures
too and includes the request, installed versions/origins, verification commit,
actual CUBRID server version when available, and job result. This handles the
tag/publication race in the receiver; upstream notification timing is unchanged.

When the upstream dispatch token is unavailable, maintainers verify a release by
running the workflow manually with the same package allowlist and an exact version
(`MAJOR.MINOR.PATCH` or `vMAJOR.MINOR.PATCH`):

```bash
gh workflow run smoke-test.yml -R cubrid-lab/cubrid-cookbook-python \
  -f package=pycubrid -f version=1.8.0
```

These inputs are read from the event JSON and follow the same validation, exact
PyPI install, bounded retry, pinning, origin check and summary as a release
dispatch; an invalid, unavailable or mismatched release fails instead of testing
the latest release. A manual run with the default inputs (`package=latest`, empty
`version`), like pushes and the scheduled runs, is an ordinary
smoke run on the latest published releases and is reported as not a release
verification.

##### Release verification contract (for upstream release workflows)

The automated releases in `pycubrid`, `sqlalchemy-cubrid` and `cubrid-mcp-server`
verify the cookbook either by **calling `smoke-test.yml` as a reusable workflow**
(preferred: no token, see [Calling the smoke test from a release workflow](#calling-the-smoke-test-from-a-release-workflow-no-token))
or by dispatching a verification and then waiting for **that** run. This repository
commits to the following interface; changing it is a breaking change for those
workflows.

**Request.** Either a `repository_dispatch` with `event_type: upstream-released`:

```json
{"event_type": "upstream-released",
 "client_payload": {"package": "pycubrid", "ref": "v1.8.0", "request_id": "pycubrid-v1.8.0-123456789-1"}}
```

or a manual run: `gh workflow run smoke-test.yml -R cubrid-lab/cubrid-cookbook-python
-f package=pycubrid -f version=1.8.0 -f request_id=<id>`.

| Field | Rule |
| --- | --- |
| `package` | `pycubrid`, `sqlalchemy-cubrid` or `cubrid-mcp-server` |
| `ref` (dispatch) | canonical `vMAJOR.MINOR.PATCH` |
| `version` (manual) | `MAJOR.MINOR.PATCH` or `vMAJOR.MINOR.PATCH` |
| `request_id` | optional, `^[A-Za-z0-9._-]{8,80}$`; required in practice to find the run |

All fields are read and validated from the event JSON by `scripts/release_smoke.py`
(from the call inputs for a workflow call); an invalid `request_id` fails the run
before any install. A manual `request_id`
without a pinned package is rejected.

**Finding the run.** A release verification run is named

```text
Release verification <package>@<ref or version as sent> [request_id=<request_id>]
```

(`[request_id=none]` when absent). Poll
`GET /repos/cubrid-lab/cubrid-cookbook-python/actions/workflows/smoke-test.yml/runs?event=repository_dispatch`
(or `event=workflow_dispatch`, optionally `created=>=<dispatch time>`) and select the
run whose `display_title` contains the exact token `[request_id=<request_id>]`. Other
runs (pushes, pull requests, the schedule, manual `latest` runs) keep the default name.
Each request gets its own non-cancelling concurrency group (event, package, version,
request id and run), so two verifications never replace each other and a called run
never shares the caller's group.

**Result.** The run's `conclusion` is `success` only when every smoke job passes (CUBRID 11.2 and
11.4 on Python 3.12, plus CUBRID 11.4 on Python 3.11) and every job installed exactly the requested version from PyPI. The
`Release verification report` job then publishes, for every release request:

- a job summary table (`request_id`, `package`, `requested_version`,
  `installed_version`, `status`, plus the failure reasons);
- step outputs `release`, `artifact`, `status`, `request_id`, `package`,
  `requested_version`, `installed_version`;
- an artifact named `release-verification-<request_id>` (or
  `release-verification-run-<run_id>` without a valid request id), retained 30 days
  and replaced when failed jobs are re-run in the same run,
  containing `release-verification.json`:

```json
{
  "schema_version": 1,
  "request_id": "pycubrid-v1.8.0-123456789-1",
  "package": "pycubrid",
  "requested_version": "1.8.0",
  "installed_version": "1.8.0",
  "status": "success",
  "reasons": [],
  "run": {"id": "…", "attempt": "1", "url": "https://github.com/…/actions/runs/…",
          "commit": "<cookbook SHA>", "event": "repository_dispatch"},
  "matrix": [
    {"cubrid": "11.2", "python": "3.12", "request_valid": true, "installed_version": "1.8.0",
     "origin": "package index", "server": "11.2.x", "verification": "passed",
     "result": "success"},
    {"cubrid": "11.4", "python": "3.12", "…": "…"},
    {"cubrid": "11.4", "python": "3.11", "…": "…"}
  ]
}
```

`status` is `success` or `failure`; `installed_version` is `null` unless every job
installed the same version, and a failure lists its `reasons` (invalid request,
missing or failed jobs, a smoke result download that did not succeed,
`installed X differs from requested Y`). The report job
itself fails whenever `status` is `failure`. An upstream verifier should require the
run conclusion `success` **and** the artifact's `status == "success"` with
`installed_version == requested_version`. Publication delay is absorbed inside the
run by the bounded retry above; a release that never appears fails, and the run never
falls back to the latest release or to `main`.

##### Calling the smoke test from a release workflow (no token)

This repository is public, so a release workflow can run the whole smoke test as a
job of its **own** run with its own `GITHUB_TOKEN` — no PAT, no
`COOKBOOK_DISPATCH_TOKEN`, no secrets and no polling:

```yaml
  cookbook-smoke:
    needs: publish                     # after the release is on PyPI
    permissions:
      contents: read                   # all the called workflow needs
    uses: cubrid-lab/cubrid-cookbook-python/.github/workflows/smoke-test.yml@<40-hex cookbook commit> # main
    with:
      package: pycubrid                # pycubrid | sqlalchemy-cubrid | cubrid-mcp-server
      version: ${{ needs.publish.outputs.version }}   # X.Y.Z or vX.Y.Z
      request_id: pycubrid-v${{ needs.publish.outputs.version }}-${{ github.run_id }}-${{ github.run_attempt }}

  require-cookbook:
    needs: cookbook-smoke
    if: ${{ always() }}
    runs-on: ubuntu-latest
    steps:
      - env:
          STATUS: ${{ needs.cookbook-smoke.outputs.status }}
          REQUESTED: ${{ needs.cookbook-smoke.outputs.requested_version }}
          INSTALLED: ${{ needs.cookbook-smoke.outputs.installed_version }}
        run: |
          [ "$STATUS" = success ] && [ -n "$INSTALLED" ] && [ "$INSTALLED" = "$REQUESTED" ]
```

| Input | Rule |
| --- | --- |
| `package` | required; `pycubrid`, `sqlalchemy-cubrid` or `cubrid-mcp-server` |
| `version` | required; `MAJOR.MINOR.PATCH` or `vMAJOR.MINOR.PATCH` |
| `request_id` | optional, `^[A-Za-z0-9._-]{8,80}$`; names the report artifact |

| Output | Value |
| --- | --- |
| `status` | `success` or `failure` (see **Result** above) |
| `requested_version` | normalized `MAJOR.MINOR.PATCH` |
| `installed_version` | the version every smoke job installed, empty unless they agree |
| `artifact` | report artifact name in the caller's run (`release-verification-<request_id>`) |

The called run behaves exactly like a release dispatch: the exact PyPI install after
the bounded PyPI publication wait and install retry, no fallback to the latest release or to `main`, both
CUBRID jobs, the same report job and `release-verification.json` schema (with
`run.event` = `workflow_call` and `run.commit` = the cookbook commit tested). The
caller job fails when the verification fails; the outputs are still set, so a
following job with `if: always()` can report them.

- **Pin a full commit SHA** of this repository (a `main` commit), like any
  third-party action. Every job checks out **this** repository at exactly that
  commit (`job.workflow_sha`), never the caller's repository or `main`.
- Under `workflow_call` GitHub gives the called jobs the caller's `github` context
  and event (for example the release `push`), so `smoke-test.yml` detects the call
  by comparing `job.workflow_ref` with `github.workflow_ref` and passes the call
  inputs to `scripts/release_smoke.py` as `RELEASE_INPUT_*` environment variables,
  never as shell code; the caller's event JSON is ignored.
- The calling job must grant at least `contents: read`. Nothing else is needed:
  artifacts are uploaded to and downloaded from the caller's run with the runner's
  own artifact token. The call inherits no secrets.
- The jobs appear in the caller's run as `<calling job> / Smoke Tests (CUBRID 11.2)`,
  `… (CUBRID 11.4)`, `… (CUBRID 11.4, Python 3.11)` and
  `… / Release verification report`, and upload the artifacts
  `release-verification-part-cubrid-11.2`, `release-verification-part-cubrid-11.4`,
  `release-verification-part-cubrid-11.4-py3.11` and `release-verification-<request_id>`. Call the workflow at most once per
  caller run in this mode.

A pre-publish **candidate mode** verifies the caller's own built wheel before
`publish` (#240). It is selected only with `mode: candidate` plus `candidate_artifact`,
`candidate_hashes` and `candidate_source_sha`, and requires a `request_id` that stays
the same across run attempts (use `github.run_id`, never `github.run_attempt`, and no
`--`), so `gh run rerun --failed` replaces only the failed cells' parts. The defaults keep the published
mode described above unchanged. In candidate mode the workflow verifies the
artifact's file set, SHA-256 digests and wheel metadata before installing, and
keeps that wheel installed through every later install. It adds the outputs
`evidence` and `candidate_sha256` and uses its own `release-candidate-*` artifact
names, so a caller may call it once per mode in one run. The full inputs, outputs,
report fields, failure modes and caller shape are in
[docs/internal/rc-verification-design.md, section 13](docs/internal/rc-verification-design.md#13-implemented-cookbook-contract-c1-c2).

Run the smoke dependency guards without a database or network:

```bash
python3 -m unittest discover -s tests -p 'test_release*.py' -v
```

#### Refreshing version statements

`SUPPORT_MATRIX.md` keeps three kinds of version information apart (#393), and
each has one source:

| Statement | Source of truth |
| --- | --- |
| Installation floors | each recipe's own `requirements.txt` (checked by `scripts/check_dependency_floors.py` and run by `scripts/driver_floors.py`) |
| Support policy | the reviewed text and table in `SUPPORT_MATRIX.md` (the SQLAlchemy range is pinned in `scripts/check_support_matrix_counts.py`) |
| Published package requirements | the published wheel's `METADATA`, with its SHA-256 matching the digest PyPI lists |
| Tested versions | the actual output of a run (**Tested upstream versions**, a job's `Successfully installed` line), with its run URL and date |

A driver's `main`, an open release PR or a project-level PyPI `info.version`
never proves an installable release, and a lookup that fails is "not
verified", never "unpublished" or "unchanged".

The documentation maintainer refreshes these statements after reviewing release
evidence: when a driver release is published, or when a release-verification
run shows that a changed combination was installed. Then:

1. Add a row to "Published package requirements" for the new artifact (wheel
   filename, its SHA-256 checked against PyPI, the declared requirement, the
   date). `make check-docs` rejects a row without that evidence, and any row
   for a `main`, candidate or unverified version.
2. Review only the current-facing statements that release changed, and leave
   dated records as they are: a dated record is replaced or extended only with
   a later run's actual output, never with versions no run installed.
3. When no new run is available yet, say so next to the affected statement
   ("refresh pending: <release>, not yet tested here") instead of letting the
   old text read as current. A stale advisory statement never makes a
   successful package publication count as failed.

#### Excluded from golden verification

Some examples are **intentionally** outside `make verify`. They are still real,
runnable examples — they just can't be captured as a deterministic one-shot
golden. If you see one of these without an `expected/` file, that is expected
and not missing coverage:

| Example | Why it is excluded |
|---------|--------------------|
| `quickstart/5min-fastapi` | Long-lived ASGI web service (`uvicorn`) exercised via HTTP, not a deterministic one-shot script — it runs until stopped, so there is no single terminal output to golden-capture. |
| `templates/django` | Long-lived Django HTTP service; its documented SQLAlchemy/CUBRID bridge is exercised by `templates/django/tests` against live CUBRID, not by a one-shot stdout golden. |
| `templates/async-worker` | The long-lived Celery worker requires an external broker (Redis), so it has no one-shot golden. Its CUBRID database tasks are tested separately by `templates/async-worker/tests` without a broker. |
| `performance/bulk-insert/benchmark.py` | Throughput benchmark — prints wall-clock timings and rows/sec that vary run-to-run. |
| `performance/connection-pooling/benchmark.py` | Throughput benchmark — timings and speedup factors are nondeterministic. |
| `performance/fetch-optimization/benchmark.py` | Throughput benchmark — per-strategy timings are nondeterministic. |

The three benchmarks are checked live by `make verify-performance` instead (see
[Performance and migration lane](#performance-and-migration-lane)), which parses their output without
comparing timings.

Where output is dynamic only in *presentation* (timings, absolute paths, peak
memory), prefer adding a presentation-only rule to `scripts/normalize_output.sh`
(see `make test-normalize`) so the example can be golden-captured instead of
excluded. Reserve exclusion for examples that never produce deterministic,
one-shot terminal output.

### Documentation site

The [documentation site](https://cubrid-lab.github.io/cubrid-cookbook-python/)
is built from the repository docs; the repository files stay the source of truth.

- `scripts/stage_docs.sh` (implemented in `scripts/stage_docs.py`) copies the
  root and topic READMEs listed there into `docs/` (the copies are gitignored)
  and rewrites their relative links: links to another staged page point at
  that page, and links to any other repository path (recipe directories,
  `.py` files, `LICENSE`, `docs/internal/`) become GitHub URLs on `main`.
  Keep writing ordinary repository-relative links in the sources; a link to a
  path that does not exist fails staging.
- `mkdocs.yml` turns unresolved, unrecognized and broken-anchor links into
  warnings, so `make docs` (`mkdocs build --strict`) fails on them. CI runs
  `make docs` on every PR (`Docs site build (strict)`).
- `docs/internal/` (planning material such as the PRD) is excluded from the
  rendered site and its search index.
- `docs/quickstart.md` is a hand-maintained compatibility page (#392): its
  headings keep old links working and point to the tutorial or to
  `GETTING_STARTED.md`, and it holds the recorded walkthroughs. It repeats no
  commands, so a change to `GETTING_STARTED.md` needs no copy there; update it
  only when a heading it points to is renamed.

### Documentation structure

The site has one beginner route and separate pages for tasks, reference and help
(#392). This map records, for each affected page, its source of truth, its site
page, its reader and question, and the decision for it. Edit only the source: the
staged copies under `docs/` are generated by `scripts/stage_docs.py` and ignored
by git. Korean pages under `docs/ko/` are authored there.

| Source | Site page | Reader and question | Decision | Before / after it |
|---|---|---|---|---|
| `quickstart/first-cubrid/README.md` | `first-cubrid/` | Newcomer: where do I start, and how do I prepare the lab? | The single beginner landing and lesson 1 (preparation). Steps 3 to 5 become lessons; every existing heading stays, so old links still land. | none / `first-cubrid-first-query/` |
| `quickstart/first-cubrid/first-query.md` | `first-cubrid-first-query/` | Newcomer: how do I connect and read one row? | Lesson 2 (`01_first_query.py`, unchanged). | lesson 1 / lesson 3 |
| `quickstart/first-cubrid/save-a-row.md` | `first-cubrid-save-a-row/` | Newcomer: how do I save rows and see them from another connection? | Lesson 3, split from step 4 (`02_save_and_verify.py`, unchanged). | lesson 2 / lesson 4 |
| `quickstart/first-cubrid/rollback.md` | `first-cubrid-rollback/` | Newcomer: what does `rollback()` discard? | Lesson 4, split from step 4 (`03_rollback.py`, unchanged). | lesson 3 / lesson 5 |
| `quickstart/first-cubrid/finish.md` | `first-cubrid-finish/` | Newcomer: how do I clean up, recover and stop the lab safely? | Lesson 5, split from step 5 (`04_cleanup.py`, unchanged), with the ownership check, recovery and `down -v` warning. | lesson 4 / the next task |
| `GETTING_STARTED.md` | `getting-started/` | Returning user: which path (driver, ORM, MCP), how do I verify a checkout, how do I recover an old lab? | Keep; How-to guide "Choose a path and verify a checkout", with a pointer for newcomers to the tutorial. | any page |
| `docs/quickstart.md` (authored) | `quickstart/` | Old links to the condensed copy of `GETTING_STARTED.md`; the recorded walkthroughs | Compatibility page: every old heading stays and points to the tutorial or to `getting-started/`; the recorded walkthroughs stay. How-to guide "Watch recorded walkthroughs". | any page |
| `quickstart/5min-fastapi/README.md`, `quickstart/5min-sqlalchemy/README.md` | `quickstart-fastapi/`, `quickstart-sqlalchemy/` | User with a framework goal | Keep, labelled as optional goals after the tutorial; the #386 instructions are not changed. | the tutorial / the templates |
| `docs/ko/first-cubrid.md`, `docs/ko/first-cubrid-first-query.md`, `docs/ko/getting-started.md`, `docs/ko/quickstart-*.md`, `docs/README.ko.md` | `ko/...` | Korean reader: the same questions | Mirror each English page and its lesson position, in a peer 한국어 group with the same order (moved from Project / Translations). | as in English |
| `README.md` | `catalog/` | Anyone: what is in this repository? | Keep; its start link already points to the landing. | — |
| `docs/index.md` | site home | Anyone: what is this site, where do I start? | Keep; one "Start here" link to the landing, and the path table links `getting-started/`. | — / the landing |
| `fundamentals/**/README.md`, `performance/`, `pitfalls/`, `templates/**` | `fundamentals*/`, `performance/`, `pitfalls/`, `template-*/` | User with a task | Keep as How-to guides. | any page |
| `TROUBLESHOOTING.md`, `docs/ko/troubleshooting.md` | `troubleshooting/`, `ko/troubleshooting/` | Newcomer whose first command failed: what does this error mean? | One page for errors before the first query works, linked from the tutorial lessons and `GETTING_STARTED.md`. SQL behaviour stays in `KNOWN_ISSUES.md`. | the lesson that failed |
| `SUPPORT_MATRIX.md`, `KNOWN_ISSUES.md` | `support-matrix/`, `known-issues/` | User looking up support or a known problem | Keep in Reference and Help (Help also links the issue forms and `SECURITY.md`). | any page |

#### Writing a tutorial lesson

Keep one beginner route: a new learning page joins the tutorial's lesson
sequence instead of starting another "Start here" page, and a task, reference or
recovery page links into the route instead of repeating it. Give each lesson:

1. **Goal**: one or two sentences and the lesson it follows.
2. **Before you start**: what earlier lessons must have produced (a printed
   checkpoint, a table, an active virtual environment); never an open Python
   session.
3. **The program and the command**: a named file in the repository and the
   command that runs it.
4. **Checkpoint**: the exact output, backed by the script's `expected/` golden.
5. **Explanation**: what the new calls did, with the warning that applies (for
   example, local-only credentials) beside it.
6. **Next step**: a link to the next lesson.

Put readiness, ownership and cleanup mechanics in the preparation or finish
lesson, keep their safety checks visible, and keep the Korean page in the same
position with the same code and output. Lesson sources live next to their
scripts and are staged; the Korean pages link the English page by its site URL.

### Documentation checks

Each documentation check has one job (#353):

| Check | What it enforces | Blocking |
|-------|------------------|----------|
| `docs-sync` (`scripts/check_docs_sync.py`) | every example directory is listed in `README.md` and `llms.txt`; smoke coverage | listing yes, coverage warns |
| `docs-site` (`make docs`) | links of the staged pages and of `docs/` resolve on the built site (`mkdocs build --strict`) | yes |
| `docs-check` (`make docs-check`, `scripts/check_docs_links.py`) | deterministic defects in every tracked Markdown file, offline | yes |
| `doc-lint` (organization workflow) | style, Mermaid and external links | advisory |

`docs-check` reports, for every tracked Markdown file:

- a relative link or image that does not exist, or an `#anchor` that is not a
  heading of its target. A `docs/` link to a staged page (`support-matrix.md`)
  resolves to its source (`SUPPORT_MATRIX.md`);
- an undefined `[text][label]` reference and an unclosed code fence;
- a paragraph line that starts with `#` and a digit on a page the site renders
  (`docs/` outside `docs/internal/`, and the staged sources); write `\#750`;
- a `make` goal that the Makefile does not define, and a `scripts/...` path
  that does not exist;
- a recipe command whose file is missing: the file of `pip install -r <file>`,
  `python <file>.py` or `uvicorn <module>:<app>`. It is looked up next to the
  Markdown file, at the repository root, and in each directory the file `cd`s
  into. Placeholders such as `python <file>.py` are skipped.

`CHANGELOG.md` keeps the commands of its time, so only its links are checked.
The job runs on every pull request, including rename- and delete-only ones that
touch no Markdown, and it never runs live CUBRID or golden suites.

A reviewed exception goes in `scripts/docs-check-allowlist.txt` as
`PATH TEXT  # reason`: it suppresses the findings of `PATH` whose message
contains `TEXT`. The reason is required, an entry that suppresses nothing
fails the check, and `scripts/` is maintainer-owned in CODEOWNERS, so every
entry gets a maintainer's review. Inline `<!-- docs-check: ignore -->` markers
are not honoured here, and nothing in a pull request body bypasses the check.
Prefer fixing the link or command.

---

## Code Style

### Python

This project uses [Ruff](https://docs.astral.sh/ruff/) for linting and formatting.

- **Line length**: 100 characters
- **Target Python**: 3.11+
- **Formatter**: `ruff format`
- **Linter**: `ruff check`

```bash
# Check lint
ruff check .

# Auto-fix lint issues
ruff check --fix .

# Check formatting
ruff format --check .

# Apply formatting
ruff format .
```

---

## PR review outcomes

Use the same decision labels for every PR, whether human-authored or AI-assisted:

- **`APPROVE`** a reviewed, non-blocking change; optional suggestions can accompany approval instead of delaying it.
- **`REQUEST_CHANGES`** for an actionable must-fix defect, with the affected code and required correction clearly identified.
- **`COMMENT`** when asking a question or when a review is not yet decisive. The author cannot approve their own PR; never imply an AI review is an independent human approval.
- Code approval and GitHub Actions **run approval** are separate. `action_required`, pending, failed or stale required CI checks do not permit merge, even if a code review is approved. Confirm final-head CI, resolved blocking findings, applicable independent/security/integration requirements and the maintainer's merge decision before merging.

See [Pull request guide — PR review outcomes](docs/internal/agents/pull-requests.md#pr-review-outcomes-common-decision-rules). Existing repository-specific branch, release, security and required-review safeguards continue to apply.

This repository also follows the CUBRID Lab [PR review standard](https://github.com/cubrid-lab/.github/blob/main/docs/PR_REVIEW_STANDARD.md): check automated review results and reply to every review comment before merging, get an independent review for library code, public API, CI/publish workflows and release notes, and never approve your own PR. Where another rule in this guide asks for less, the standard applies.

## Pull Request Guidelines

### Before Submitting

1. **Create a feature branch** from `main`:
   ```bash
   git checkout -b feature/my-example main
   ```

2. **Verify your example works** against a live CUBRID instance:
   ```bash
   make docker-up
   # Run your example and confirm it works
   ```

3. **Run lint checks** on Python code:
   ```bash
   ruff check .
   ruff format --check .
   ```

### PR Content

- Keep PRs focused — one example or fix per PR.
- Title the PR as described in
  [Pull request and commit titles](#pull-request-and-commit-titles), and write a
  description explaining _what_ and _why_.
- Reference any related issues in the PR body (e.g., `Fixes #42`), not in the title.
- Record commands actually executed, their results, and any checks not run with
  the reason. Optional AI/tool review is separate evidence and does not replace
  lint, tests, documentation checks, or live compatibility validation.

Behavior, SQL, installation, and compatibility changes need matching source docs
in the same PR. If docs are genuinely unaffected, add a standalone, unfenced line
such as `Docs: not needed - only regression test data changed` to the PR body.
Use a standalone physical source line outside quoted/commented/code examples.
A blank line or quoted blank line can end a preceding Markdown quote; ordinary
prose before or after the reason does not require a blank paragraph separator.
The docs gate rejects blank reasons, the literal `<reason>` placeholder, and
markers shown only in quotes, comments, or fenced examples. The explanation
must contain visible text: empty emphasized link captions such as
`[**<!-- empty -->**](/issue)` or `[**![](/img)**](/issue)` do not supply a reason,
while `[**tests only**](/issue)` does. The existing
`docs-not-needed` label remains a maintainer-managed exception for this gate.

When English `README.md` changes, Korean `docs/README.ko.md` must be updated
in the same PR. A missing Korean translation fails the `translation-sync` check;
other community translations produce advisory warnings. Contributors needing
a deferral must request maintainer approval through `translations-deferred`
with a recorded follow-up. The README check is independent of the required
Korean docs-site structure, documentation coverage and golden-test gates.

The shared documentation-lint and live-smoke callers use reviewed commit SHAs.
Maintainers update them through a PR after verifying the upstream commit,
workflow files and inputs, while retaining caller inputs, permissions and gates.
The documentation scanner and configuration still download from upstream main;
pinning the caller alone does not freeze those resources.

### Review Process

- The review process is identical for people and all coding agents.
  Required GitHub CI and relevant live CUBRID validation must pass.
- Review correctness, tests, security, maintainability and scope.
  AI review outputs are optional references, not mandatory approvals.
- Maintainers verify the final code, document blocking findings and
  make merge decisions. Changes to write-capable workflows, shared
  release verification (`smoke-test.yml`) or release smoke scripts
  require explicit independent security/invariant assessment.
- Outside contributors do not need internal AI tooling, label rights
  or database access. Maintainers arrange applicable hosted CI/lab checks.

### Agent-review evidence gate

`agent-review` is a non-blocking diagnostic of submitted review records.
Its current script may describe legacy tool-dependent evidence; that
classification is **not** the project's acceptance or merge policy.
Reviewers can use its findings as context, but GitHub's required CI
and the responsible maintainer's independent judgment decide readiness.
A PR may spoof GitHub Actions checks of the same name, so this advisory
check must not be added to required branch status checks.
Retain safe read-only fork-workflow handling and maintainer run approvals.

### Code ownership

`.github/CODEOWNERS` routes review requests for a small set of high-blast-radius
surfaces to the maintainers: `.github/workflows/` (including the reusable
`smoke-test.yml` release verification contract) and the composite actions in
`.github/actions/`, `.github/dependabot.yml`, `.github/CODEOWNERS`, `SECURITY.md`,
and the shared validation and golden-output infrastructure (`Makefile`,
`scripts/`, the shared tests in `tests/`, `docker-compose.yml`, `pyproject.toml`).
Individual recipes, and recipe-specific tests such as `templates/ai-agent/tests/test_*.py`,
are intentionally not owned, so ordinary recipe contributions need no special
reviewer. CODEOWNERS is routing only, not a security boundary, and does not by
itself make any approval mandatory.

### Main branch protection

Every change reaches `main` through a pull request. The maintainers apply this
baseline to `main` (the default branch) as a repository ruleset in the
repository settings. It is not stored in the repository, so a change to it is a
maintainer decision recorded on an issue, not a pull request:

- **No deletion** of `main`.
- **No force push** (non-fast-forward updates are rejected).
- **Pull request required.** Direct pushes to `main` are rejected. Merges are
  squash merges, so the pull request title becomes the commit title.
- **Required checks:** `CI Gate (all checks must pass)` (the aggregate gate
  described in [CI tiers](#ci-tiers)) and `PR title` (from `pr-title.yml`). The
  branch must be up to date with `main` before merging. The gate already fails
  when a selected lane fails, is cancelled or is skipped unexpectedly, so the
  individual lanes, including `Smoke Tests (CUBRID 11.2)` and
  `Smoke Tests (CUBRID 11.4)`, are not required checks themselves. A lane that
  the classifier did not select never blocks a merge.
- **The `agent-review` check is advisory and not a required check.** A pull
  request can publish a check with the same name (see
  [Agent-review evidence gate](#agent-review-evidence-gate)), so it must not be
  added to the ruleset until #378 is resolved.
- **No required human approval and no required code-owner approval.** The
  project has a small maintainer team. A mandatory approval would block a
  maintainer's own pull request whenever the other maintainers are away, and
  Dependabot updates would wait for a human approval instead of merging
  automatically once the required checks pass. The review route in
  [Review Process](#review-process) still applies before a maintainer merges,
  and `.github/CODEOWNERS` only routes review requests.
- **No bypass actor.** The rules also apply to administrators. No workflow
  pushes to `main`: `docs.yml` deploys the documentation site from a Pages
  artifact, `dependabot-auto-merge.yml` merges through the pull request with the
  same required checks, and this repository has no release automation.

The ruleset does not affect release verification. Sibling release workflows
call `smoke-test.yml` pinned to a full commit SHA (see
[Calling the smoke test from a release workflow](#calling-the-smoke-test-from-a-release-workflow-no-token)),
and the called jobs run in the caller's repository. Rules on this repository's
`main` govern pushes and merges to it, not reading a workflow at a commit, and
they do not restrict `repository_dispatch` either.

Changing the display name of the `ci-gate` job (`CI Gate (all checks must
pass)`) or of the `pr-title` job (`PR title`) changes the check name and blocks
every merge until the required checks are updated in the ruleset; change both
together.

---

## Repository-local issue ownership

Issues own implementation and acceptance in the repository whose files change.
Provide a self-contained local problem, scope, owner, tests, and closure
decision. Sibling repositories may be cited with Refs owner/repo#N when they
supply a real dependency or compatibility contract; their priorities and
completion are not inherited. Close only this repository's issues (Closes #N).
PRs with no local issue may state N/A and a reason. The existing PR title check
rejects direct cross-repository issue-closing keywords, including emphasized or
linked ones, in contributor PR bodies, all PR titles and commit messages.
Dependabot bodies quote upstream release notes, so only a PR authored by exactly
`dependabot[bot]` (from GitHub's event metadata) skips the body check. Its title
and commit messages still receive all checks. The actor that triggers or reruns
a workflow, a bot mention in the body, or another bot's name does not grant this
exemption. The title and commit messages make up the squash commit and are read
as plain text; an edit to the squash message at merge time is not checked. In the
body, the check ignores
fenced and indented code blocks and HTML comment blocks only where it can follow
the Markdown exactly, so anything uncertain is checked: code and comment blocks
inside list items, footnotes and block quotes are always checked; after a fence
it cannot track (in a list item, block quote or raw HTML, on an indented line,
or as a line that only looks like a fence), later fences and comments are
checked; after anything that may start an HTML tag, even in prose or inline
code, later comments are checked; and after a raw-text element name such as
`<textarea>` or `<select>`, nothing is ignored. Inline code and inline comments
are always checked. External contributors do not need to install internal agent
tools or create duplicate work.

### Good first issues and contribution claims

An unassigned `good first issue` is open to **human-led contributors**, including people who direct and review AI-assisted work. They can start and submit a PR **without prior maintainer approval, GitHub Assignee access, or internal AI tooling**.

Before beginning, check the issue's Assignees, comments and open PRs. A brief comment expressing interest helps avoid duplicate work but is optional; it is not a permission gate or an exclusive claim. If someone already owns the issue or is preparing a PR, coordinate first. Maintainers handle issue assignments and labels, including requests from contributors who cannot self-assign.

Autonomous agents (including externally or maintainer-operated agents) must never claim, comment on, edit, assign, relabel, close, implement, submit PRs for, or otherwise take over or bypass an existing `good first issue`; there are no exceptions, including specific maintainer authorization. Such work is exclusively human-led, including human-directed AI assistance. Agents may discover and report new newcomer opportunities without taking ownership.

Existing tests, docs requirements and PR review/merge policies remain unchanged.

### Bounded autonomous participation

External or maintainer-operated autonomous agents may participate in a bounded,
opt-in pilot only with explicit local issue-specific maintainer authorization,
an accountable human operator and a recorded GitHub assignment. Check ownership
and overlapping PRs before starting; leave newcomer opportunities available for
human-led contributors. This is not authorization for other tasks, privileged
workflows, merges or releases. Human-led participants do not need this extra
process.

For the pilot, agree on a narrowly scoped non-reserved recipe improvement or a
frozen historical evaluation and its stop conditions. Report the actual checks,
results, checks not run, and remaining risks; preserve the existing golden and
live CUBRID requirements for real changes. The opt-in [agent evaluations](agent-evals/README.md)
are not code or merge gates. Record observed outcomes and review before expanding
the pilot. In a PR, describe material agent involvement and the scope of human
verification; no particular AI tool is required. Do not claim human review or
approval that did not occur. See the [autonomous work guide](docs/internal/agents/autonomous-work.md#bounded-autonomous-contribution-pilot)
for the local pilot rules. All existing review, CI and security rules still apply.

## Pull request and commit titles

This section covers pull request titles and commit subjects. Issue titles use type-only prefixes, as described in the local issue forms and [AGENTS.md](AGENTS.md). Pull requests are squash-merged and the pull request
title becomes the commit title on `main`, so the pull request title is the one
that must be right. The `PR title` check enforces it.

```text
type: description
type(scope): description
type!: description
type(scope)!: description
```

- **type** (lowercase, exactly one of): `feat`, `fix`, `docs`, `test`, `perf`,
  `refactor`, `ci`, `build`, `chore`, `style`, `revert`.
- **scope** is optional: lowercase letters, digits, `-` or `_`, such as
  `compiler`, `aio`, `deps` or `release`.
- **`!`** before the colon marks a breaking change. Follow the repository's
  release policy for breaking changes as well.
- Exactly **one space** after the colon.
- **description**: English and specific (name the function, type or behavior
  that changed). Start with a lowercase letter unless the first word is an API
  name, acronym or proper noun. No trailing period.
- No bracket, status or priority prefixes (`[Bug]`, `[WIP]`, `Track:`,
  `epic:`, `P1`). Open a draft pull request for unfinished work; priority and
  size are labels.
- No issue or pull request numbers in the title. Put `Closes #123` or
  `Refs #123` in the pull request body. GitHub appends the pull request
  number, for example `(#456)`, to the squash commit by itself.

| Type | Use for |
|------|---------|
| `feat` | A new user-facing capability |
| `fix` | Corrects wrong behavior, including security fixes |
| `docs` | Documentation only |
| `test` | Tests only |
| `perf` | Faster or lighter with no behavior change |
| `refactor` | Restructuring with no behavior change |
| `ci` | CI workflows and their configuration |
| `build` | Packaging and the build system |
| `chore` | Maintenance: releases, dependency bumps, housekeeping |
| `style` | Formatting only |
| `revert` | Reverts an earlier change; name it in the description |

Examples:

```text
fix(protocol): keep the CAS session after OUT_TRAN
feat(aio): add a charset connection option
docs: document JSON as_numeric() input limits
chore(deps): bump ruff from 0.16.8 to 0.16.9
chore: release v1.9.0
refactor(compiler)!: drop legacy LIMIT rendering
```

Issue forms prefill a type prefix; keep it and write the rest of the title the
same way. A tracking issue (epic) uses the type of the work it tracks.

Maintainers merge with **squash merge only** and keep the pull request title as
the commit title. Branch commits are squashed into the commit body, so keep
their messages meaningful and keep any `Co-authored-by:` trailers intact.

---

## Reporting Issues

When reporting a bug in an example, please include:

- Which example you're running
- Python version
- CUBRID server version
- Full error output
- Steps to reproduce

For new example requests, describe the use case and framework.

Issue titles use type-only prefixes: `bug:` for a bug report and `feat:` for a feature request, without a module scope.

Describe urgency and the expected scope when useful. Maintainers or triagers
assign/create the canonical `priority:` and `size:` GitHub labels; reporters do
not need label permissions.

---

## Questions?

Ask how-to questions and get help with your setup in
[GitHub Discussions](https://github.com/cubrid-lab/cubrid-cookbook-python/discussions).
Use [GitHub Issues](https://github.com/cubrid-lab/cubrid-cookbook-python/issues/new/choose)
for bugs and requests.


## Issue difficulty (separate from size)

Alongside the existing priority and size review, maintainers and authorized
triagers apply **one difficulty label only when the evidence supports it**:

- `difficulty: beginner`: basic repository skills and clear, bounded checks.
- `difficulty: intermediate`: project-specific implementation or focused
  integration and failure-case validation.
- `difficulty: advanced`: specialist protocol, concurrency, data integrity,
  security, compatibility or architecture knowledge and correctness risk.

Consult the affected current default-branch source, issue evidence, acceptance
criteria, dependencies and overlapping PRs; do not infer difficulty from size,
priority, the title or keywords. If evidence is insufficient, leave difficulty
unset and record why. Re-fetch the saved labels and verify the difficulty or
the recorded reason it remains unset; remove the intake label only after
overall triage is complete. Do not change unrelated labels, priority, size,
ownership or triage status solely to classify difficulty.

Autonomous agents must never relabel existing newcomer-reserved issues; only
human maintainers may classify them without changing the reservation. Difficulty
does not authorize implementation, workflow execution, merging or release.
See the [shared difficulty rubric](https://github.com/cubrid-lab/.github/blob/main/docs/ISSUE_DIFFICULTY.md)
for examples. Existing repository-specific review and validation rules remain
unchanged.

## Issue handoff and development progress

Use the issue and PR's actual state as evidence. Classification, authorization,
implementation, review and completion are **different decisions**:

1. **Intake / triage:** A newly filed issue starts with `needs triage`.
   Check evidence or reproduction, duplicate open/closed issues and overlapping
   PRs, repository scope, type, priority, size, dependencies, and verifiable
   acceptance criteria. A maintainer removes the intake label only after
   confirming the saved GitHub metadata. Do not infer priority, size, difficulty, or triage
   completion automatically from the title or an AI suggestion.
2. **Ready:** Triage completion alone does not authorize development. Record
   the Ready decision in the issue only when the intended outcome and non-goals are bounded, blockers
   have been resolved, and any repository-specific product, architecture,
   safety or compatibility decisions have been accepted. Unresolved research
   remains investigation; blocked work records its dependency and next action.
3. **In Progress:** Before maintainer-directed or autonomous implementation,
   identify the actual implementer in the GitHub Assignee field, check whether
   another open PR already owns the change, and link the implementation PR to
   its issue. Human-led outside contributors may propose a change on an
   unclaimed issue without prior assignment or an AI-tool-specific approval;
   coordinate with existing assignees and follow the local contribution rules.
4. **In Review:** A PR is in review only when its scoped change and verification
   evidence are available. Check the required CI on the final PR head, test
   coverage appropriate to the risk, unresolved review findings and any
   repository-specific independent review or live-system validation. A bot
   review or passing CI cannot replace an outstanding product/safety decision.
5. **Done:** Record the actual disposition: a merged and validated change,
   a completed investigation with evidence, or an explained duplicate/not-
   planned closure. Use an issue-closing PR keyword only if merging actually
   satisfies its acceptance criteria. A merged PR is not proof that any
   deferred integration, fault, security or release verification has passed.

**Tracking without boards:** GitHub Issues and pull requests are the only
workflow tracker. The only intake label is `needs triage` for
unreviewed issues. Once triage is completed, remove that label after checking
the actual saved issue metadata; do not create `status: ready`, `status: in
progress`, or any other `status:*` workflow labels. Record the **Ready** decision,
remaining dependencies, and next action in the issue. For **In Progress**,
identify the actual implementer using Assignees and add a concise start/handoff
comment; link the working PR when it exists. **In Review** is visible from the
linked open, non-draft PR and its actual review/check status. A **Blocked**
issue records the blocker, responsible party, and unblock condition in a
comment. **Done** is the issue's Closed state with the recorded validated
outcome or explained disposition, not merely the existence of a merged PR.
Do not configure or depend on GitHub Projects/boards. Priority measures impact,
size estimates effort, and difficulty describes required expertise and correctness risk; none represents work-in-progress.
This guidance introduces no new automated merge gate and does not supersede
this repository's design, testing, security, or release requirements.
