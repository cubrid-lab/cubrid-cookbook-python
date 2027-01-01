# Writing guide

> Moved from the root [AGENTS.md](../../../AGENTS.md) to keep that file short. Scope: issues, pull requests, reviews, documentation and code comments.
> The root file still applies. Where a rule below says "this file", it means AGENTS.md and its guides.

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
