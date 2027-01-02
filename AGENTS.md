# AGENTS.md

## Rules that always apply

This is the short form. The guides in the next section have the full rules, and they win if the two differ.

- Make one focused change. Before you start, check current `main`, the issue, its assignee and open pull requests. Do not take over claimed work.
- An existing `good first issue` is for people, including people who direct an AI agent. An agent that works on its own must not claim, comment on, label, implement or close one.
- An agent that works on its own starts only on an issue that a maintainer explicitly authorized for it.
- In work that a maintainer directs, a new public interface, runtime dependency or supported version needs a recorded maintainer decision before you implement it. People outside the project may propose one in a pull request without asking first.
- Merge only when a maintainer tells you to. Never merge a release pull request, push a tag, publish, or change a version by hand.
- Library code, public APIs, CI and publish workflows, and release notes need an independent review before a merge.
- Do not weaken CI, security checks or branch protection, and do not skip a test to hide a failure.
- Never report a test, review or approval that did not happen. Say what you did not run, and what an AI agent did.
- Answer every review comment before a merge, including comments from bots.
- Pull request titles are `type: description` or `type(scope): description`, without an issue number or a final period. If no documentation change is needed, the body needs a line `Docs: not needed - ` with the reason.
- Write issues, pull requests and comments in plain English for a reader who does not know the work. Explain internal names and numbers.
- Report a vulnerability privately, as [SECURITY.md](SECURITY.md) says, never in a public issue or pull request.

## Guides to open for your task

Your tool loads this file but not the guides. Open the guide before you do that kind of work; its rules are as binding as the ones here.

| When you | Read first |
|---|---|
| Open, change, review or merge a pull request | [Pull request guide](docs/internal/agents/pull-requests.md) |
| File, check, triage or label an issue | [Issue guide](docs/internal/agents/issues.md) |
| Need another CUBRID version or a clean database | [Verification guide](docs/internal/agents/verification.md) |
| Write issue, pull request, review or documentation text, or code comments | [Writing guide](docs/internal/agents/writing.md) |
| Work without a person directing each step | [Autonomous work guide](docs/internal/agents/autonomous-work.md) |
| Touch a version, changelog, tag, release note or release workflow | [Release guide](docs/internal/agents/release.md) |

## Purpose

`cubrid-cookbook-python` provides use-case-centric, production-style Python examples for CUBRID.

## Read First
- `README.md`
- `docs/internal/PRD.md`
- `CONTRIBUTING.md`

## Repository Structure

```
quickstart/        → 5-minute getting-started examples
migration/         → Migration guides (Java → Python, CUBRIDdb → pycubrid)
templates/         → Copy-and-customize production starters
performance/       → Benchmark-backed optimization patterns
pitfalls/          → Common anti-patterns and fixes
fundamentals/      → Step-by-step reference for core operations
demos/             → Recording scripts and provenance for the README demo media
docs/              → MkDocs site sources, translations and internal design notes
scripts/           → CI, docs, golden-output and release-verification helpers
tests/             → Repository-wide tests and CI checks (recipe tests live beside examples)
```

Example counts and tested versions change often; `README.md` and
[`SUPPORT_MATRIX.md`](SUPPORT_MATRIX.md) are authoritative.

## Working Rules

- This is a **Python-only** repository. No Node.js, Go, Rust, or TypeScript content.
- Treat examples as user-facing reference implementations, not throwaway demos.
- Example content must be written in **English**.
- Use English for GitHub issues, pull requests, and comments; localized documentation is welcome, and no specific tool is required.
- Use `cookbook_` table prefix in all SQL examples.
- Avoid CUBRID reserved words in column names: `value` → `val`, `count` → `cnt`, `data` → `file_data`.
- Use `from __future__ import annotations` in new Python modules. Some existing FastAPI,
  Flask and Django template modules omit it; treat those as legacy module-level
  exceptions, not a pattern to copy.
- Use parameterized queries (`?` markers) — never string interpolation.
- If an example's setup or dependencies change, update the surrounding docs in the same change.
- Avoid adding hidden prerequisites that are not documented.

## Try it on a real CUBRID

Before you change SQL, connections, types or transactions in a recipe, reproduce the current behavior on a real server. Run the same thing again after the change.

```bash
make try                             # start CUBRID in Docker and wait for it
make csql SQL="SELECT VERSION()"     # run one statement; without SQL it opens the shell
```

Reproduce with the recipe itself, and use `make csql` to look at the data.

- If a command fails, for example because port 33000 is taken, stop and report it. Do not test another server instead.
- Start both runs from the same data: use tables of your own, and recreate them in between. Check first which tables your run drops or rewrites, because the database may already hold the person's tables.
- Show the person you work with the command, the CUBRID version and both results, and suggest that they run it themselves.
- While the server is running, also try the cases next to your change: NULL, empty and Korean values, the smallest and largest values, and a second run on the same connection. For a problem outside your task, follow "Report problems you find along the way" below.
- If Docker is not available, say that this was not run. Offline tests do not replace it.
- Changes to documentation only do not need it.
- When both runs are done, `make docker-down` stops CUBRID and keeps the data. If CUBRID was already running before you started, leave it running. Do not delete the Docker volumes unless the person asks: the data may be theirs.

## Report problems you find along the way

When you find a problem outside your current task, do not fix it in the same pull request, and do not leave it only in the chat. Reproduce it on a real CUBRID, then file an issue in the repository whose code or documentation must change.

1. **Ask once, before the first issue.** Ask the person you work with whether you may file the problems you find in this task as issues from their account. A yes covers the whole task. If they already asked you to file issues, do not ask again.
2. **Reproduce it on a real server.** Use the commands in "Try it on a real CUBRID", and run the reproduction twice, each time from fresh tables of your own.
3. **Search for duplicates.** Look at open and closed issues and pull requests, including merged ones. If it is already open, show the person that link instead. If a fixed problem is back, file a new issue that links the old one.
4. **File it and show the link.** Use the fields of the bug report form: a minimal reproduction, the expected and actual results, and the CUBRID, Python and package versions you used. Say that an AI agent found it and that it was reproduced on a real server.

Show a draft instead of filing when the person has not said yes, when you could not run CUBRID, or when the two runs differ. Mark what you did not run as "not verified". If nobody can answer, put the draft in your final report.

- Worth an issue: a bug, documentation that does not match the real behavior, or something that works differently on a supported CUBRID version. Style preferences, guesses and general refactoring ideas are not.
- When the cause is in CUBRID itself or in another project outside cubrid-lab, show the person a draft instead of filing it. Those projects have their own process.
- File at most three issues per task, the ones that affect users most. List the others in your final report.
- Never put a vulnerability in a public issue, including a server crash or a way around a safety check; follow [SECURITY.md](SECURITY.md).
- Leave out passwords, connection details, and private code or data.

## Verify before you claim

"Reproduced", "fixed" and "works" need output from a real CUBRID in the current task. Reading the code or passing offline tests is not enough for a claim about database behavior.

When reviewing issue difficulty (`difficulty: beginner`, `difficulty: intermediate`, or `difficulty: advanced`), follow the [issue guide](docs/internal/agents/issues.md); difficulty depends on evidence, not size. Leave it unset when evidence is insufficient, and never relabel newcomer-reserved issues as an autonomous agent.

### Check an issue

Someone other than the finder should do this: another person, or an agent in a new session.

1. **Use only what the issue says.** Run its reproduction on fresh tables. If you need a step that is not written there, note it.
2. **Find where it goes wrong.** Read the SQL that the recipe sends. If it does not match what the recipe teaches, the cause is the recipe. If it does, run it with pycubrid alone and with `make csql`. If those results are right, look at how the recipe or a library handles them. First check that the script and `make csql` use the same server and database: `make csql` ignores settings such as the port in a recipe.
3. **Check what is expected.** Compare with this repository's documentation and with a supported CUBRID version. A documented limit is not a bug.
4. **Give one result:** reproduced, not reproduced, or not enough information, with the evidence below. Comment on the issue only if the person agreed. For an existing `good first issue`, give the result to the person instead.

A maintainer decides what happens next. Do not close, relabel or prioritize the issue because of your result.

### Check a fix

- Show that the new test fails without the fix and passes with it. Run both.
- Write the value, commit, and read it back on a new connection.
- Cause the error once, then show that the same connection still works after a rollback.
- Run the cases next to the change again, not only the one from the issue.

### Evidence

Give the commit, the exact commands, the output of `SELECT VERSION()`, the package versions, and the output of both runs. Copy the output as it is. You may cut it with `...`, and you must remove passwords and private data. For anything that you did not run, write "not verified" and why.

### A separate server for checking

For another CUBRID version or a clean database, follow the [verification guide](docs/internal/agents/verification.md). Never open existing data with another CUBRID version, and delete only a server that you started for the check. Many recipes always connect to `localhost:33000`, so the guide also says how to run one safely.

## Validation

- `make check test` from the repository root (offline contributor checks, as CI runs them; the
  documented pre-PR command, `make check` stays contributor-facing as part of it)
- Standard sequence: `make test` (offline), then `make verify` (complete live validation); the
  focused lanes below are advanced / debugging lanes and print `PARTIAL`
- `make check` (non-test quality gate: `lint`, `format-check`, `check-docs`, `check-coverage`;
  changes no file); `make format` is the only target that rewrites files
- `make test` (every offline suite, including `test-normalize`; no database or Docker;
  `make test-offline` is an alias; suite list in `scripts/run_offline_tests.py`)
- `make docker-up` (alias `make up`; starts the Compose service `cubrid` with CUBRID 11.2 by default,
  `CUBRID_VERSION=11.4` to override, with bounded readiness checking)
- `make deps` (installs the drivers, pytest and every example's requirements)
- Run the relevant example: `python <file>.py`
- `make verify-goldens VERIFY_PATHS=<example-directory>` for matching live goldens (a partial
  check; `make verify` refuses `VERIFY_PATHS`)
- Advanced / debugging: a focused live lane (`make verify-quickstart`, `verify-performance`, `verify-web`,
  `verify-django-celery`, `verify-ai-agent`, `verify-dashboard`) or the full `make verify`
  (every golden and live suite; needs dedicated `CUBRID_TEST_URL` and
  `CUBRID_DASHBOARD_TEST_URL` databases, see CONTRIBUTING.md "Live verification")
- `make docs` for staged docs and strict MkDocs validation
- `make docs-check` for links, anchors and recipe commands in every Markdown file (pinned tools: `.github/requirements-docs-check.txt`)
- `make docker-down` (alias `make down`) after live checks (keeps the data; `make clean` removes
  only generated files and caches, and `make docker-clean` is the one target that deletes the
  lab's volumes)

Record executed commands/results separately from AI review and checks not run.
Agent benchmark tasks and their offline grader live in
[`agent-evals/`](agent-evals/README.md) (`make agent-eval-check`); they never replace
the checks above. Their frozen fixtures and historical revisions apply **only**
to optional agent evaluations, not ordinary recipe issues or PR merge criteria.
Never claim an offline score or a partial golden lane proves a live, complete
`make verify` run. Explain gaps; maintainers coordinate the remaining
required CI/live validation.

## Documentation definition of done

Any change that adds, renames, removes, or alters the behavior of an example — or changes supported CUBRID/driver/Python versions — MUST update the matching documentation in the **same PR**. At minimum keep in sync: `SUPPORT_MATRIX.md`, `CHANGELOG.md`, `README.md` (incl. version badges/claims), and any affected `docs/`.

If no documentation change is needed, put a real, nonempty reason on a standalone
`Docs: not needed - <reason>` PR-body line, outside quotes/comments/code fences.
The literal placeholder is not a reason. The existing `docs-not-needed` label is
a maintainer-managed alternative for the docs gate only.

Korean `docs/README.ko.md` synchronization is required when English
`README.md` changes; missing Korean translation fails `translation-sync`.
Other community translations are advisory. Contributors needing a deferral
must request explicit maintainer approval via `translations-deferred`, with a
recorded follow-up. Separate documentation, example coverage and golden-test
policies remain required.

Shared doc-lint/live-smoke callers are pinned to reviewed upstream commits.
Before updating, verify the commit, workflow files and inputs, preserve caller
inputs/permissions/advisory mode, and run checks through a PR. Upstream doc-lint
still downloads its scanner/configuration from main, so the pin is not a claim
that every fetched resource is immutable.

Do not mark work complete until code, tests, and documentation are consistent.

## Project Context

> This repo is the **Python cookbook** for the CUBRID ecosystem.

### Role

cubrid-cookbook-python provides copy-and-run examples for Python developers adopting CUBRID.
All examples must be independently runnable against CUBRID via Docker (`make docker-up` starts
11.2 by default). The golden-backed examples and most template suites are CI-verified on
CUBRID 11.2 and 11.4; [`SUPPORT_MATRIX.md`](SUPPORT_MATRIX.md) lists each recipe's coverage and
the exceptions (offline-only or not live-covered).

### Key Sections

| Section | Purpose |
|---------|---------|
| `quickstart/` | Get running in 5 minutes |
| `migration/java-to-python/` | Side-by-side Java JDBC → Python migration (killer content) |
| `templates/` | Production-ready application starters |
| `performance/` | Benchmark-backed optimization (linked to cubrid-benchmark data) |
| `pitfalls/` | Common mistakes with CUBRID reserved words, auto-commit, etc. |
| `fundamentals/` | Core DB operations: connect, CRUD, transactions, ORM |
