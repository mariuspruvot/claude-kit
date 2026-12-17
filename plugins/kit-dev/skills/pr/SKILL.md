---
name: pr
description: Writes a pull request description from the current branch's changes. Use when the user asks for a "PR description", "pull request description", "PR body", or invokes /pr.
argument-hint: "[base branch or extra context]"
allowed-tools: Bash(git diff *), Bash(git log *), Bash(git status), Bash(git branch *), Bash(git rev-parse *)
---

Write a concise pull request description for the current branch.

## Steps

1. Base branch: the one `$ARGUMENTS` names, else the one the user's rules or the repo's CLAUDE.md set for this repo, else the default branch (`git rev-parse --abbrev-ref origin/HEAD`).
2. `git log <base>...HEAD --oneline` and `git diff <base>...HEAD --stat`; the full diff only where the stat is not enough.
3. Output the description as one markdown block, nothing else.

## Template

```markdown
## What

[1-3 sentences: what changes, in plain language. No "This PR" prefix.]

## Why

[1-2 sentences: the problem solved. Omit when obvious from What.]

## Changes

- [one bullet per logical change, grouped by module if many]

## Test plan

- [ ] [concrete, checkable: a command, a test, a manual check]
```

## Rules

- Specific, not generic: "fix session stuck in CREATED state", not "fix bug".
- No emojis, no filler ("This PR introduces...").
- The sentences follow the user's writing-style file when their rules name one; the headers stay as above.
- The last line is the PR footer the user's rules set, if any.
