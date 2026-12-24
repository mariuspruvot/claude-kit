---
name: orchestrate
description: |
  Works an epic (several batches, often several repos, over days) one batch per session, from three short state files: contract, progress, decisions. `<slug>` plans one batch with the user and hands it to /implement; `<slug> sync` checks reality and follows up what moved. Not for a single ticket: use a plan and /implement directly.
argument-hint: "init <slug> [profile] | <slug> | <slug> sync | list"
disable-model-invocation: true
---

# Orchestrate an epic

The user is the orchestrator; this session is their hands for one batch. It reads the state, plans the batch with the user, writes the plan, and stops at `/clear` then `/implement <plan>`. Follow-up of earlier batches (tracker stages, announcements, archive) is a separate `sync` session, so the planning session keeps a small context: every call rereads it. The next session picks up from the files.

## Config

Read the profile's config first: `~/.config/claude-kit/orchestrate.md` (profile `default`) or `~/.config/claude-kit/orchestrate/<name>.md`. It gives `projects_root`, `archive_root`, the notes and link rules, whether projects have a board, the tracker and its stage mapping, what may be written to it, announcements, the user's language, the knowledge base and extra rules. `init` takes the profile as argument and writes it as `profile:` in the contract's frontmatter; other modes find the project under each profile's `projects_root` and use its `profile:` (`default` when absent). Missing file: stop and say to copy `${CLAUDE_PLUGIN_ROOT}/config.example.md` there.

## Project folder: `<projects_root>/<slug>/`

| File | Content | Cap |
|---|---|---|
| `contract.md` | goal, deadline, batches (one row each: tickets, plan or PR link), out of scope, rules and standing authorisations, project facts (repos, tracker ids, channels, people, secret names) | 80 lines |
| `progress.md` | rewritten whole at each session end: where we are, in flight, next batch, waiting on the user, waiting on others | 60 lines |
| `decisions.md` | one line per decision: date, decision, why in a few words, link to its source | 100 lines |
| `l<n>_plan.md` | the plan of batch n, while it is not in prod | |

Nothing else, except the board when the config turns it on. Scratch reports go in the session scratchpad. No journal: git, the tracker and the chat are the history. Over a cap: cut, never move the excess to another file. One source of truth per fact: status in the tracker, PR state on the git host, detail in the plan.

## Board (only when the config says `board: kanban`)

`<slug>_board.md` in the project folder, in the format of Obsidian's Kanban plugin: a view of the batches for the user, never a source. Never read a status from it; when it disagrees with `progress.md` or a PR, the board is wrong. One card per batch, `- [ ] L<n> <title>` plus its target or its PR link:

| Column | The batch |
|---|---|
| Backlog | has no plan yet |
| Planned | has its `l<n>_plan.md`, no code yet |
| In progress | has a worktree or a branch, no PR |
| PR open | has an open PR |
| Done | is in prod; card checked, `- [x]`, with the date |

A new board is exactly this, cards added:

````
---

kanban-plugin: board

---

## Backlog

## Planned

## In progress

## PR open

## Done

%% kanban:settings
```
{"kanban-plugin":"board"}
```
%%
````

Move whole card lines and keep the header, the settings block and any card the user added. Board missing: create it from the contract's batches. No `board` line in the config, or `board: none`: no board, never create one.

## `list`

One line per project under each profile's `projects_root`: next batch, what waits on the user, deadline. Writes nothing.

## `init <slug> [profile]`

Ask the user, one question at a time: goal, deadline, the batches and their tickets, out of scope, what may be written to the tracker or the chat without asking. Then write the three files (progress: "Next: batch 1") and, if the config turns it on, the board with every batch in Backlog. If the project already has an index note, link the new files from it.

## `<slug>`: plan one batch

1. **Read** `contract.md`, `progress.md`, the last 10 lines of `decisions.md`. Nothing else yet.
2. **Propose** in 3 lines the batch to plan (the one `progress.md` names next, unless the user named one) and its tickets; wait for the user's OK. If `progress.md` was last checked more than a few days ago, say that a `sync` session is due; do not run it here. If the batch rests on an assumption nobody has tested, and the user has a `demo` skill, offer `/clear` then `/demo <question>` instead of a plan; the user decides, and the next planning session records the verdict in `decisions.md`.
3. **Ticket**: read the batch's tickets once from the tracker (description and comments). The config's ticket-context agent only for a named open question the ticket cannot answer (an owner, a past decision), briefed with that question.
4. **Code**: one `Explore` per repo, briefed to fetch and read `origin/<base>` (never the working tree), never run code, and to answer for each change the batch needs: the files and `path:line` to change, the smallest change that fits the code's own structure, the existing tests that pin today's behaviour, where a new test goes. Use its `path:line` as given; read a file yourself only when a decision rests on it.
5. **Plan**, in this session, with the user, in the files' language. At most ~60 lines:

   ```
   # Plan l<n> <tickets>: <title>
   Goal: <1-2 lines>. Base: <branch>. Out of scope: <...>.
   ### Task 1: <name>
   - Files: <repo>:<path>
   - Change: <1-3 lines>
   - Test: <the behaviour the failing test pins>
   - Done when: <check or observable result>
   ```

   Tasks in build order; the plan stops at the code: commit, push, PR and worktree removal are `/implement`'s job (one commit per repo), never a task. A risky batch: offer a fresh `general-purpose` review ("verify every path:line on origin/<base>, challenge the 3 claims the plan rests on, ignore style, report blockers only").
6. **Decisions**: every choice the tickets and `decisions.md` do not settle (scope beyond the tickets, a case they do not name, a change in another repo or for another consumer) goes to the user: one at a time, in plain words, the problem as the user sees it, options with trade-offs, recommendation first. Never settle one in the plan, even when the answer looks obvious; the plan holds only what the tickets and the user's answers decide. Each answer becomes a line in `decisions.md`.
7. **Close**: write `l<n>_plan.md`, link it in the batch row of `contract.md`, update the batch's lines of `progress.md`, move its card to Planned (board on), then tell the user: `/clear`, then `/implement <plan path>`.

## `<slug> sync`: check reality, follow up

1. **Read** `contract.md` and `progress.md`.
2. **Check reality** yourself, compact output only: the open and recently merged PRs of the epic (`gh pr list --search <keys> --state all --json number,title,state,mergedAt`), one tracker query for every ticket of the contract, `git status -sb` of any worktree `progress.md` lists.
3. **Follow up** what moved: tracker stage of each ticket per the config's mapping, with the proof, within the contract's authorisations; release announcement as the config says; a plan whose batch is in prod moves to `<archive_root>/<yyyy>/<slug>/` (no link rewriting; the contract row keeps the PR link).
4. **Close**: rewrite `progress.md`, move the cards to match it (board on), tell the user in 5 lines what moved and the next batch. No planning in this session.

`progress.md`, rewritten whole:

```
State checked on <YYYY-MM-DD HH:MM>.
## Where we are     (one line per batch group, proof link)
## In flight        (PR or worktree, what it waits for)
## Next             (the one batch for the next session)
## Waiting on the user
## Waiting on others
```

## Rules

- Never a fact without a source: a command you ran, a report with `path:line`, a link you opened.
- One batch per session. Any other request (another batch, a meeting prep, a side question needing research): say it belongs in a fresh session, and do it here only if the user insists.
- Nothing public without the user's explicit OK, beyond the contract's standing authorisations: no push, PR, tracker write, chat post.
- Everything to the user in the config's user language. A message ends with at most the one question of the current topic; other pending items live in `progress.md` and come back with their topic.
- A departure from the plan or a business rule that differs between two places is a decision for the user, never settled on the side.
