# Autonomous work guide

> Moved from the root [AGENTS.md](../../../AGENTS.md) to keep that file short. Scope: agents that work without a person directing each step.
> The root file still applies. Where a rule below says "this file", it means AGENTS.md and its guides.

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
