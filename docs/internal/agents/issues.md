# Issue guide

> Moved from the root [AGENTS.md](../../../AGENTS.md) to keep that file short. Scope: writing, filing, triaging and labeling an issue.
> The root file still applies. Where a rule below says "this file", it means AGENTS.md and its guides.

## Issue and PR writing for cookbook contributors

Follow this repository's [CONTRIBUTING.md](../../../CONTRIBUTING.md) and local issue forms. Use type-only Issue titles (`feat: ...`, `bug: ...`, `docs: ...`) **without a required module scope**. Describe the problem or desired result in readable English and document observable acceptance criteria, distinguishing reproduced facts from assumptions. Triage decides validity, duplicates, priority and size. PRs and commits keep their existing Conventional Commits/CI rules; do not turn issue-body prose into agent narration or personal comments.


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

Issue titles use type-only prefixes such as `feat:` or `bug:` as described in this repository's [CONTRIBUTING.md](../../../CONTRIBUTING.md).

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
