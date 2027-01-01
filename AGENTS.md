# AGENTS.md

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

**Verify the PR on GitHub.** Compare the base selector with the repository's
current default branch and inspect Files changed. With GitHub CLI, use
`gh repo view OWNER/REPO --json defaultBranchRef` and
`gh pr view NUMBER --repo OWNER/REPO --json baseRefName,headRefOid,isDraft`.
If the base differs, stop and confirm the documented exception. If the PR is
a draft or a prerequisite is open, wait. Repeat after retargeting or a new
commit and verify the diff, checks and review on the displayed commit.

## Issue and PR writing for cookbook contributors

Follow this repository's [CONTRIBUTING.md](CONTRIBUTING.md) and local issue forms. Use type-only Issue titles (`feat: ...`, `bug: ...`, `docs: ...`) **without a required module scope**. Describe the problem or desired result in readable English and document observable acceptance criteria, distinguishing reproduced facts from assumptions. Triage decides validity, duplicates, priority and size. PRs and commits keep their existing Conventional Commits/CI rules; do not turn issue-body prose into agent narration or personal comments.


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

## Development Workflow (cubrid-lab org standard)

The same review and merge criteria apply to human-authored work and code
produced with OpenCode, Codex, Claude Code, ChatGPT, Copilot or other tools.
AI design/post reviews and specific Copilot approval routes are never required
solely because of the tool used.

1. Keep the PR focused with tests and affected documentation. Explain when
   documentation updates are unnecessary.
2. Treat required GitHub Actions CI on the final head as the authoritative
   result. Preserve `make check test`, docs, and applicable live CUBRID
   verification. Local runs are encouraged but not a separate merge gate.
3. Review correctness, test coverage, maintainability, regression impact
   and security. Oracle, Copilot and `agent-review` are optional **advisory**
   evidence, not GitHub approval or a mandatory review stage.
4. Address or disposition findings and let the responsible maintainer make
   the final merge decision after required CI. Retain independent review for
   high-impact workflow permissions, protected release verification and
   publishing paths.

Do not relax code ownership routing, fork workflow safety, live validation
or the repository's required GitHub branch checks.

## Bounded autonomous contribution pilot

Human-only contributions and human-directed AI assistance remain equally welcome;
the normal unclaimed-issue path applies without extra authorization or mandatory
AI tools. Autonomous operation (including an externally operated agent) is
different: before implementation, a maintainer must explicitly authorize the
specific local issue and its narrow scope, record an accountable human operator
and assign the actual implementer in GitHub. Check active assignees, comments and
PRs; do not take over claimed work. Autonomous agents (including externally or maintainer-operated agents) must never claim, comment on, edit, assign, relabel, close, implement, submit PRs for, or otherwise take over or bypass an existing `good first issue`; there are no exceptions, including specific maintainer authorization. Such work is exclusively human-led, including human-directed AI assistance. Agents may discover and report new newcomer opportunities without taking ownership.
A pilot is not blanket permission to claim other work, run privileged workflows,
merge or release.

Choose one bounded, non-reserved recipe improvement or frozen historical
evaluation with observable acceptance criteria. Stop if scope, ownership,
permission, evidence or safety is uncertain. Use the existing offline checks,
goldens and applicable live CUBRID verification for real changes. Report executed
commands, observed results, checks not run and residual risks accurately. An
opt-in agent evaluation is not a code/merge gate and does not prove live behavior.
Record the pilot outcome and review before expanding participation.

Describe material agent involvement and the extent of human verification in the
PR; model names are optional unless needed for reproducibility. Preserve verified
contributor credits and do not represent agent review as human approval.
Existing local review, security, CI and release requirements remain unchanged.

## Agent PR scope and review guardrails

Apply these guardrails to every implementation tool:
- Define acceptance criteria, affected files, non-goals and validation before
  substantial work. Preserve a focused, independently reviewable scope.
- Triage AI findings against actual behavior and impact; never expand
  requirements just because an AI report assigns a severity.
- AI review rounds are optional. Avoid duplicate bot requests, preserve
  contributor history, and seek re-review after relevant source updates.
- Never merge with unresolved critical/security defects or failed required CI.

## PR review outcomes (common decision rules)

Apply the same outcome rules to human-authored and AI-assisted PRs. Review the actual diff, linked issue, compatibility, tests, documentation, safety and risks on the **current head commit**.

- **`APPROVE`** when the reviewed code has no substantive blocking finding. An optional improvement may be suggested in the approval; do not leave a clean external PR at `COMMENT` solely because of non-blocking polish. Re-evaluate if the head changes.
- **`REQUEST_CHANGES`** for a concrete must-fix correctness, regression, test, compatibility, security, safety or policy finding. Point to the affected code and an observable failure/acceptance condition; re-review after a fix.
- **`COMMENT`** for a question, preliminary/undecided review, or a non-decisional note. For a PR authored by the same GitHub account, GitHub self-approval is unavailable: record review findings honestly instead of manufacturing an independent approval.
- **Approval is not CI or workflow authorization.** A code review may be approved before CI finishes, but `action_required`, pending, failed, stale, skipped required checks or a workflow awaiting an external-contributor run authorization are **not** passing CI. The workflow-run authorization is separate from a PR `APPROVE`.
- **Merge only after all applicable gates.** Check required statuses on the final head, unresolved threads, repository-specific integration/security/independent-review requirements, protected paths and the maintainer's explicit merge decision. AI/bot output is advisory, never human approval or executed-test evidence. An approval never waives a release/publishing gate, permits admin bypass of failing checks, or authorizes automatic merging of security/workflow changes.

This section standardizes review **outcomes**, not branch protection, required reviewer counts, contributor reservations, release cadence or project-specific safety gates.

## Organization PR review standard

This repository follows the CUBRID Lab [PR review standard](https://github.com/cubrid-lab/.github/blob/main/docs/PR_REVIEW_STANDARD.md): check the automated review results (CodeRabbit, Greptile and, where enabled, CodeQL) and reply to every review comment, including late ones, before merging; get an independent (agent or human) review for library code, public API, CI/publish workflows and release notes; the author does not approve their own PR. AI and bot findings stay advisory, but each one still gets a reply. The other review rules in this file apply in addition; where one of them asks for less, the standard applies.

## Review disposition and merge evidence

- Record the final reviewed head, required GitHub CI/live results, checks
  not run, material risks, findings and responsible maintainer decision.
- Fix and verify actionable defects, reject unsupported findings with
  reasons, or track genuinely separate follow-ups as local issues.
- Leave one final disposition reply per relevant thread; a reviewer or
  maintainer verifies the updated source before resolving it.
- If an agent contributes, keep concise status rather than repeated bot
  rounds; Oracle/Copilot/`agent-review` are always advisory.
- Before merging, verify final code, branch checks and independent approval
  on protected/security-sensitive paths where the project requires it.

## PR overlap and execution precedence

- Before opening a PR, check the linked issue's accepted scope and
  dependencies, other open PRs, and work merged into `main` since the branch
  was created. Mark relevant `Supersedes #N`, `Depends on #N` or
  `Parallel to #N` with a reason; otherwise write `None`.
- Pick a canonical PR by behavior, focused scope, test evidence and maintainer
  direction. Recheck before merging; neither a newer PR nor green CI overrides
  an unmet prerequisite, incomplete golden/live evidence or a protected
  workflow/release review.
- In the same review cycle after merging, explain and close truly superseded
  PRs or record why parallel work stays valid. Update linked issues and do not
  declare parent acceptance complete merely because sub-PRs merged. Keep
  contributor history and coordinate external work.
- After a policy change, reconcile contradictory older instructions in active
  issues/PRs and templates, or leave a narrow documented follow-up.
- `priority:` records urgency, `size:` effort; actual execution order also
  depends on readiness, verification and maintainer release decisions. Preserve
  the already-live `make verify` contract and do not redo merged Compose work.
  No additional automation, check or organization-level tracker is required.

## Issue specification and ownership

Issues and implementation acceptance are repository-local: file work in the
repository whose code, workflow, or documentation must change. Each repository
owns its scope, priority, assignee, validation, release decision and closure.
Every issue must be understandable without opening another repository's issue.
When several repositories need changes, create a separate, self-contained issue
and PR in each repository. Never use an issue here as an organization-wide
tracker, a shared implementation contract or an approval gate for other projects.
Link another repository's issue only when its concrete technical behavior is
essential evidence for local reproduction or verification; do not cross-link
implementation issues by default or inherit another repository's acceptance
criteria, ownership or closure requirements.

Before publishing or editing an issue, inspect its title and full body:
- Describe this repository's problem, evidence, affected files and actual Make
  targets, expected behavior and checkable completion criteria.
- Exclude contest/judging, assessment, submission, presentation rehearsal,
  evaluation-tag/SHA freezes and event-timed implementation gates. Commit or
  release identifiers belong only where needed to reproduce technical behavior.
- Do not invent `make spec-*` targets, assume a sibling project's commands apply
  here or prescribe a universal command/report format without checking this
  repository's Makefile and CI.
- Search for duplicate issues and conflicting target semantics before posting;
  reread the saved title/body and correct misplaced scope or references.
Never use issue auto-closing keywords with another repository's issue; its
maintainer controls closure. The existing required PR title check rejects
direct foreign-repository closing references in contributor PR bodies, all PR
titles and commit messages while allowing Refs links. Only the body of a PR
whose GitHub event author is exactly `dependabot[bot]` is exempt, because it
quotes upstream release notes; its title and commits remain checked. The actor,
body text and other bot accounts cannot grant this exemption. `main` is
squash-merged with the PR title and the commit messages; an edit to the squash
message at merge time is not checked, so do not add foreign closing keywords there.

- An issue body is the current work specification, not a session transcript. Keep
  it current; put dated progress, pause and review outcomes in comments, and
  preserve historical evidence together with its limits.
- For non-trivial work capture the applicable fields: problem/impact, evidence with
  revision/environment, reproduction or investigation question, expected behavior,
  scope and non-goals, relevant files, completion criteria, validation and actual
  dependencies. Small docs/example tasks use only the fields that apply.
- For maintainer-operated autonomous agents and internally assigned work, maintainers must set the actual implementer in GitHub Assignees before implementation. Comments alone are not a substitute for this agent assignment; autonomous agents must not take or modify `good first issue` work under any circumstances.
- Human-led outside contributors (including those using AI assistance under their direction) may work on an unclaimed issue and open a PR without prior approval or Assignee permissions. Check active assignments, comments, and PRs; an interest comment is encouraged but optional. Do not silently take over another contributor's claimed work.
- Maintainers own assignment updates, handoffs and issue labels; preserve contributor evidence and coordinate release-blocker handoffs.
- Before closing, preserve contributor evidence and open PRs, and recheck stale
  dependency/checklist state.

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
- File at most three issues per task, the ones that affect users most. List the others in your final report.
- Never put a vulnerability in a public issue, including a server crash or a way around a safety check; follow [SECURITY.md](SECURITY.md).
- Leave out passwords, connection details, and private code or data.

## Verify before you claim

"Reproduced", "fixed" and "works" need output from a real CUBRID in the current task. Reading the code or passing offline tests is not enough for a claim about database behavior.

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

Use this for another CUBRID version or a clean database, so that the person's database is not touched. Never open existing data with another CUBRID version. `make try` works only on port 33000, so this uses `make docker-up`.

Choose a random number for this check and write it instead of `NNNN` in every command below, so that two checks at the same time never share a server. Docker Compose rejects the name if you leave `NNNN` in it. If port 33114 is taken, use another free port everywhere.

Then check that the name is free. Both commands must print nothing; otherwise choose another number.

```bash
docker ps -aq --filter label=com.docker.compose.project=cubrid-cookbook-python-verify-NNNN
docker volume ls -q --filter label=com.docker.compose.project=cubrid-cookbook-python-verify-NNNN
```

Start it, and repeat the settings on every command:

```bash
make docker-up COMPOSE_PROJECT_NAME=cubrid-cookbook-python-verify-NNNN CUBRID_TEST_PORT=33114 CUBRID_VERSION=11.4
make csql COMPOSE_PROJECT_NAME=cubrid-cookbook-python-verify-NNNN CUBRID_TEST_PORT=33114 CUBRID_VERSION=11.4 SQL="SELECT VERSION()"
```

Many recipes always connect to `localhost:33000`, which is the person's database, and some drop tables. Before you run one, read its connection settings and change a temporary copy to `127.0.0.1:33114`. If you cannot do that, do not run it, and report "not verified".

When all checks are done, remove the server that you started, and only that one. This deletes its data:

```bash
docker compose -p cubrid-cookbook-python-verify-NNNN down -v
```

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

## Commit Convention

Pull request titles and commit subjects follow
[CONTRIBUTING.md - Pull request and commit titles](CONTRIBUTING.md#pull-request-and-commit-titles):
`type(scope)!: description` with types `feat`, `fix`, `docs`, `test`, `perf`,
`refactor`, `ci`, `build`, `chore`, `style`, `revert`; English, lowercase start
unless the first word is an API name, acronym, or proper noun; no trailing
period, no issue numbers in pull request titles (use `Closes #N` /
`Refs #N` in the body). Pull requests are squash-merged and the pull request
title becomes the commit title. The `PR title` check enforces it.

## GitHub Release Policy

This repository currently publishes no GitHub Releases, and no release automation is
added. If Releases are introduced later, these rules apply unchanged.

### Titles

- A Release title equals its tag exactly. Stable tags and titles are `vMAJOR.MINOR.PATCH`.
- No package name, feature, date or suffix in a title (not `cubrid-cookbook-python 1.2.3`,
  `v1.2.3 — Foo`, `v1.2.3 (corrected)` or `Release v1.2.3`). Drafts follow the same rule.
- Never move, delete or recreate a tag to fix a title. Never delete and recreate a
  published Release.
- Metadata edits keep the notes, assets, published state and prerelease state. When
  editing a draft through the API, always resend `tag_name`: a PATCH without it resets
  the draft's tag to `untagged-…`. `gh release edit` resends `tag_name` automatically;
  raw `gh api` PATCHes must include it.
- Agents verify these rules whenever they touch release automation.

### Stale drafts

- Inspect drafts before preparing a release. Never assume a draft is pending.
- Classify each draft against its tag:
  - Already shipped (the tag exists): publish it with `make_latest=false`, or remove
    it, only after maintainer approval.
  - Never shipped: never publish it. Delete it only after maintainer approval.
- Never delete drafts automatically. Preserve their notes and assets.

### Release notes

- `CHANGELOG.md` is the single source of truth. The Release body is the extracted
  CHANGELOG section plus one `**Full Changelog**` compare link.
- Allowed `###` sections, in this order, only when they have content: Upgrade notes,
  Added, Changed, Deprecated, Removed, Fixed, Security, Performance, Documentation, CI,
  Tests. `scripts/lint_changelog.py` enforces this for `[Unreleased]` and for releases
  after 0.2.0.
- Use `Documentation`, not `Docs`. Put release automation and tooling entries under
  `CI` or `Changed`.
- Never bulk-rewrite historical notes or regenerate them from current `main`. A
  selective fix needs a dry-run diff and maintainer approval. Never invent PR or commit
  references. Note formatting never changes tags, dates, artifacts or publish state.

## Issue triage lifecycle

Every new issue here starts with the single intake label `needs triage`; templates
attach it, while the `issues: opened` workflow covers other user submissions.
Automation using `GITHUB_TOKEN` must include it on issue creation since
those events may not trigger a subsequent workflow. Do not add `status:*`
labels to represent development progress.

1. Verify problem, evidence and unknowns, duplicate/open-PR overlap, correct
   repository/type, scope/non-goals, acceptance criteria and prerequisites.
   Close a duplicate or invalid issue with an explicit reason.
2. Compare with **the full current open-issue list in this repository**,
   following pagination. Weigh effect on users, security, active work,
   priority labels, and ready versus blocked dependencies. Record a reason
   when changing another issue's priority; do not rank by number or age.
3. Apply exactly one `priority: critical/high/medium/low` and one of the
   existing `size: XS/S/M/L/XL`. Size measures work, not urgency; split large
   implementations into independently verifiable tasks when appropriate.
4. Read the saved issue's **actual GitHub labels** and reviewed scope again.
   Remove `needs triage` only when type, priority, size, duplicate
   disposition and relative queue position have been verified. Keep it while
   a substantive decision remains unresolved.

Human review owns prioritization and triage completion. Never use a CI rule
to auto-score, close or approve ordinary work; the existing live CUBRID,
golden, security and release review criteria remain unchanged.

## Issue Labeling (cubrid-lab org standard)

When creating an issue in this repository, first assign `needs triage`.
After review, assign exactly one `priority: <value>` and one `size: <value>`,
alongside a type label (`bug`/`enhancement`/`documentation`/`chore`/`ci`/…) and an
`area:` label when applicable. These must be GitHub labels, not just text in the
issue title or body.

Issue titles use type-only prefixes such as `feat:` or `bug:` as described in this repository's [CONTRIBUTING.md](CONTRIBUTING.md).

Use the following exact names, with **one space after the colon**:

- Priority: `priority: critical`, `priority: high`, `priority: medium`, `priority: low`.
- Size: `size: XS`, `size: S`, `size: M`, `size: L`, `size: XL`.

Do not introduce variants such as `priority:high`, `priority-high`, `P1`, or
`size:S`. Reuse the repository's canonical labels; if a required label is missing,
create it with the exact name above before filing the issue. This policy governs
new issue creation, not bulk renaming or relabeling existing issues unless
explicitly requested.

Maintainers/triagers own label policy and assignment. An authorized agent filing
or triaging on a maintainer's behalf may apply the canonical labels above. Outside
reporters describe urgency and scope without needing GitHub label permissions.

Priority reflects urgency and impact; size estimates implementation effort and
helps contributors pick appropriately scoped work.

| Label | Meaning | Rough guide |
|-------|---------|-------------|
| `size: XS` | Trivial change | < ~10 lines; single-file typo/config/one-liner |
| `size: S` | Small change | One file or one focused function; a single test or doc page |
| `size: M` | Medium change | A few files; a new test module, a bug fix with tests, a CI job |
| `size: L` | Large change | Cross-cutting change across many files; multi-artifact (e.g. demo GIF + video + docs) |
| `size: XL` | Very large | Consider splitting into smaller issues before starting |

Rules:

1. **Size reflects effort, not importance** — a one-line fix for a critical bug is still `size: XS`.
2. **Finalize `priority:` and `size:` during maintainer triage.**
   Uncertainty or a provisional label means `needs triage` remains.
3. **`good first issue` should be `size: XS` or `size: S`.** If a good-first-issue grows
   past `size: S`, re-scope it or drop the `good first issue` label.
4. **`size: XL` is a signal to split**, not a green light to start a sprawling change.

### Good first issue lifecycle

- **Human-led community contributors, including people directing AI-assisted code:** an unassigned `good first issue` is open for participation. They may start and submit a PR without prior maintainer authorization, GitHub Assignee permissions, or internal agent tooling.
- Before starting, check existing Assignees, comments, and open PRs. An interest comment is welcome but optional; it is neither an approval requirement nor an exclusive reservation. Coordinate before overlapping or taking over claimed work.
- **Autonomous coding agents:** Autonomous agents (including externally or maintainer-operated agents) must never claim, comment on, edit, assign, relabel, close, implement, submit PRs for, or otherwise take over or bypass an existing `good first issue`; there are no exceptions, including specific maintainer authorization. Such work is exclusively human-led, including human-directed AI assistance. Agents may discover and report new newcomer opportunities without taking ownership.
- Human maintainers alone handle Assignees and labels for newcomer issues. The lifecycle below is human-maintainer work, not autonomous-agent authorization. Human contributors without assignment rights may still submit PRs; ordinary CI and review gates remain mandatory.
- Unclaimed: retain `good first issue`.
- On opening a PR: maintainers remove `good first issue`, link the PR and coordinate the real Assignee/ownership without adding a progress label.
- On merge: close the issue. If a PR closes unmerged: check for other open PRs before restoring `good first issue` and updating the assignment/handoff.
- Keep at least three genuinely unclaimed XS/S good first issues with a small blast radius and an existing reference pattern.
- A non-newcomer release-blocker handoff to an autonomous agent needs a recorded maintainer decision after checking Assignees, comments and open PRs.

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

## Human-readable communication (all agents)

Use this rule for text authored or edited by Codex, Claude Code, OpenCode,
ChatGPT, Copilot, or any other agent. It applies to issues, PRs, reviews,
comments, checklists, status updates, commit summaries, release notes,
documentation, presentations, and other maintainer-facing writing.

- Write for a reader unfamiliar with the underlying script, storyboard,
  automation run, or agent plan. Name the actual project, component,
  action, evidence, and location in ordinary, clear language.
- Never use unexplained internal identifiers as reader-facing labels or
  checklist instructions (for example, `H1, P1, C1, K1, F2` or `A1/B1/R1/R2`).
  Do not substitute `P1`/`P2` for repository priority labels.
- When an internal identifier is necessary for accurate cross-reference,
  **describe the subject first**, then add the identifier in context:
  `cookbook lesson introduction (0:20; section 1)`. Use descriptive
  names and timestamps, section titles, or paths wherever practical.
- Use natural, actionable wording. Prefer `Listen to the full narration and
  verify the pronunciation of each project name` to `Maintainer full listen`.
  Avoid compressed task fragments, unexplained acronyms, and generated
  process/status jargon.
- Keep legitimate technical identifiers unchanged in code, tests, structured
  data, logs, specifications, and exact evidence references. Issue numbers,
  filenames, command names, APIs, error codes, and hashes are not prohibited.
  Do not break machine-readable references to improve prose.
- Before publishing, reread the text as a first-time maintainer. It should
  state what happened or needs to happen, why, and where without requiring a
  separate lookup table. Edit an existing editable comment to correct unclear
  wording rather than adding redundant follow-up comments.

Learner-facing recipe comments, sample code, test names, run instructions,
PR descriptions and review replies or summaries follow the local explanation rule below.
Explain what a pattern does, why it is safe or useful and the CUBRID or driver
constraint behind it, not which issue introduced it; an issue number may follow
for traceability. Keep comments next to the code they describe, and do not
change test names, golden files, expected output or exact commands to satisfy
this rule. Revise existing comments only where a learner would be confused.

These are local writing expectations, not an extra CI check, reviewer approval,
or merge gate. This repository's recipe, golden/live validation, security and
release requirements remain authoritative.

## Local design and evidence authority

This repository owns **Python learning recipes, reproducible examples and tutorials for CUBRID**. Even when an issue, PR or release note mentions another CUBRID Lab project, its title, opening rationale, test evidence, ADR decision and implementation acceptance must be independently understandable using recipe entry points, pinned sample dependency ranges, actual SQL/example outputs, tested Compose environment and learner-facing instructions. Do not copy another repository's language/tool requirements, issue tracking, architecture approval or release schedule.

pycubrid, sqlalchemy-cubrid and the MCP server may be actual recipe dependencies or instructional links. Their ADRs and release plans do not become cookbook acceptance criteria. Use external links as explicit dependency or research context; keep local tests, review decisions and issue closure local. Verify the relevant PR title/body, issue, contributor instructions and published docs for pasted foreign terminology. This is a manual writing check and leaves existing CI and maintainer approval unchanged.
