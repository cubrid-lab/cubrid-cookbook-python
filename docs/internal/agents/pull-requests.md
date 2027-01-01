# Pull request guide

> Moved from the root [AGENTS.md](../../../AGENTS.md) to keep that file short. Scope: preparing, writing, reviewing and merging a pull request.
> The root file still applies. Where a rule below says "this file", it means AGENTS.md and its guides.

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

## Commit Convention

Pull request titles and commit subjects follow
[CONTRIBUTING.md - Pull request and commit titles](../../../CONTRIBUTING.md#pull-request-and-commit-titles):
`type(scope)!: description` with types `feat`, `fix`, `docs`, `test`, `perf`,
`refactor`, `ci`, `build`, `chore`, `style`, `revert`; English, lowercase start
unless the first word is an API name, acronym, or proper noun; no trailing
period, no issue numbers in pull request titles (use `Closes #N` /
`Refs #N` in the body). Pull requests are squash-merged and the pull request
title becomes the commit title. The `PR title` check enforces it.
