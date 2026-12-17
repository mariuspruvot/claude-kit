---
name: implement
description: |
  Builds an approved implementation plan in a git worktree: test first, checks green, review, one checkpoint before push, then the PR. Use on "/implement <plan path>". Not for work that has no written plan yet.
argument-hint: "<plan path>"
disable-model-invocation: true
---

# Implement an approved plan

Run it in a fresh session (`/clear` first): the plan file is the hand-off, so the context holds the plan and the code it touches, nothing else. You write the code yourself, in this session.

Conventions (base branch, branch name, commit format, worktree location, PR target and footer) come from the user's rules and the repo's CLAUDE.md. Where they say nothing: base = the default branch, branch `feat/<slug>` or `fix/<slug>`, worktree `../<repo>-<slug>`, conventional commits.

## 1. Read the plan, set up

- Read the plan whole. If the conventions put an issue key in the branch or commit, take it from the plan; no key in the plan, ask.
- Repos: the ones the plan's files belong to. Unclear: ask before anything else.
- Per repo: `git fetch`, then a worktree on a new branch from `origin/<base>`. An existing worktree on the same branch: reuse it; on another branch: stop and say so. Never work in the main checkout.
- Python repo: load the `clean-code-python` skill now.

## 2. Each task, in order

1. Write the test for the new behaviour or the bug. Run it and show the failure: it must fail for the expected reason (an assertion, not an import error). A pure refactor or config change needs no new test: say so.
2. Write the least code that makes it pass, then clean up with the tests green.
3. Run the repo's tests, lint and typecheck (commands from its CLAUDE.md), quiet output: failures only (`-q`, no full logs in the conversation). Fix what fails; never skip, delete or loosen a test.
4. One commit for the task, in the repo's format.

Independent repos (or disjoint files) with substantial work: hand each to a `kit-dev:implementer` agent in parallel, with a self-contained brief (the task verbatim, the worktree path, the commit rule, "never push"), then check each `git log -1` and `git status` yourself. Otherwise stay inline.

The plan is the scope. The plan turns out wrong, ambiguous or incomplete: stop and ask, do not improvise around it.

## 3. Finish the branch

1. Large diff or visible duplication: run `/simplify`, then the checks. Green: commit as `refactor`. Red: discard its changes (`git checkout -- <files>`) and go on without it.
2. Run `/code-review` on the branch diff against `origin/<base>`. Fix what is worth fixing in one pass, checks again, one commit. No second review.

## 4. Checkpoint, the only one

Per repo: `git log --oneline origin/<base>..HEAD` and `git diff --stat origin/<base>..HEAD`, then ask whether to push and open the PR. Anything but a clear yes: print the worktree paths and stop.

## 5. Push and PR

- Push the branch. Write the description with the user's `pr` skill when there is one, else a short what/why/how-tested. Open the PR with `gh pr create` on the conventions' base. Several repos: link the PRs to each other.
- `gh pr create` fails: the branch is pushed; print the exact command to rerun and go on.
- Remove the worktree. If the work taught something durable about the repo, propose a CLAUDE.md update (`/claude-md-management:revise-claude-md` when that plugin is installed; do not run it without a yes).
- End with a 3-6 line recap: PR URLs, what changed, check results, what is left.

## Never

Push before the checkpoint's yes; commit from the main checkout; touch the issue tracker; do work the plan does not contain.
