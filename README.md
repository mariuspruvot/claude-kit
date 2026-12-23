# claude-kit

A Claude Code plugin marketplace: the generic skills and agents I use on every machine to work on epics batch by batch while keeping each session's context small. Company-specific facts never live here; each machine keeps them in a small config file under `~/.config/claude-kit/`.

**Status: experimental.** This is a workflow I am still testing, not a finished one, and it is opinionated (Python, uv, test first, one batch per session). Expect breaking changes: the manifests set no `version`, so installs follow `main`. Take the parts that fit you.

## Design principles

- **Context is a budget, not a reservoir.** Quality drops as the window fills; around 250k tokens (absolute, not a percentage of a 1M window) write an artefact and `/clear` ([context rot](https://research.trychroma.com/context-rot), [ace-fca](https://github.com/humanlayer/advanced-context-engineering-for-coding-agents/blob/main/ace-fca.md)).
- **Pointers, not content.** Load an index that links; a link costs nothing until it is read. SKILL.md under 500 lines, references one level deep ([skill best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)).
- **Reset over compaction.** Long work survives in short state files that a blank session rereads ([harness design](https://www.anthropic.com/research/harness-design-long-running-apps)).
- **One source of truth per fact.** Ticket status in the tracker, PR state on the git host, detail in the plan; state files hold links ([an index, not a store](https://github.com/mattpocock/skills/blob/main/skills/engineering/wayfinder/SKILL.md)).
- **Verification is the main lever.** Give Claude something that comes back pass or fail; the reviewer is never the author ([best practices](https://code.claude.com/docs/en/best-practices)).
- **Delegate noise, keep decisions linear.** Subagents read, search and review; planning and coding stay in the main thread, with you; parallelise only what shares no file ([multi-agent research](https://www.anthropic.com/engineering/multi-agent-research-system), [sub-agents](https://code.claude.com/docs/en/sub-agents)).
- **What must happen every time is a hook, not a sentence** ([best practices](https://code.claude.com/docs/en/best-practices)).

## Requirements

- Claude Code with plugin support, `git`, and `gh` authenticated (`/orchestrate` and `/implement` read and open PRs with it).
- `uv` on the PATH: the `quality_guard` hook runs with `uv run --script` on every Edit and Write.
- Optional: the `claude-md-management` plugin, which `/implement` proposes after a PR to capture what the work taught about the repo.

## Install

Quick path, from a clone: `scripts/setup.sh` checks the tools, installs both plugins at user scope and creates `~/.config/claude-kit/orchestrate.md` from the example (it never overwrites one). Then fill in your personal config, below.

By hand:

```bash
# 1. Register the marketplace (GitHub, or a local clone)
claude plugin marketplace add mariuspruvot/claude-kit      # or: claude plugin marketplace add <clone>

# 2. Install the plugins at user scope
claude plugin install kit-orchestrate@claude-kit --scope user
claude plugin install kit-dev@claude-kit --scope user
claude plugin list                                         # both: Status enabled

# 3. Create this machine's orchestrate config, then fill it in
mkdir -p ~/.config/claude-kit
cp <clone>/plugins/kit-orchestrate/config.example.md ~/.config/claude-kit/orchestrate.md
# optional, one more profile (e.g. personal projects): ~/.config/claude-kit/orchestrate/<name>.md
```

A local-path marketplace loads the plugin files in place: an edit or a `git pull` applies at the next session or after `/reload-plugins`. A GitHub install is a cached copy: run `claude plugin marketplace update claude-kit` (or turn on auto-update in `/plugin`, Marketplaces tab). The manifests set no `version`, so installs track commits.

## Your personal config

The kit holds no convention of its own: it reads yours. Without these files it falls back to bare defaults (default branch, `feat/<slug>`, conventional commits) and `/orchestrate` stops at once.

| File | What goes in it | Read by |
|---|---|---|
| `~/.config/claude-kit/orchestrate.md` | where project folders live, the tracker (`jira`, `github`, `none`) and how to read it, what may be written without asking, announcements, your language | `/orchestrate` (required) |
| `~/.claude/CLAUDE.md` or `~/.claude/rules/*.md` | git conventions: base branch per repo, branch and commit format, worktree location, PR target and footer, a writing-style file for PRs | `/implement`, `/pr`, `implementer` |
| each repo's `CLAUDE.md` | the test, lint and typecheck commands | `/implement`, `implementer` |

Keep these in a personal dotfiles repo and symlink them into place, so every machine gets the same setup and a change is versioned. With a work and a personal context on one machine, use two orchestrate profiles (`orchestrate.md` and `orchestrate/<name>.md`) and keep the work one out of any public repo.

A minimal `~/.claude/CLAUDE.md` block the kit can use:

```markdown
## Git
- PRs target `main`. Branch `feat/<slug>` or `fix/<slug>`, from `origin/main`.
- Commits: conventional commits, `type: description`.
- Worktrees in `../.worktrees/<repo>-<slug>`.
```

## Plugins

### kit-orchestrate

- **`/orchestrate` skill.** Works an epic one batch per session. Each session reads three capped files (contract, progress, decisions), plans the batch with you, writes the plan and hands it to `/clear` then `/implement`. `/orchestrate <slug> sync`, in its own session, checks the state against the git host and the tracker and follows up what moved (tracker stages, announcements, archive). With `board: kanban` in the config, it also keeps one Obsidian Kanban board per project, as a view. You stay the orchestrator; no agent sits between you and the plan.

### kit-dev

- **`/implement` skill.** Builds an approved plan in a git worktree, inline in the session: test first for each task, the full checks once at the end, a self-check of the diff against the plan, one commit, one checkpoint before push, then the PR. Thin on purpose: in a first eval the plan, not the execution layer, carried the quality gain, so no review subagent, no per-task commits or full checks, no style skill loaded (`/code-review` stays one command away). Conventions (base, branch, commit, worktree location) come from your rules and the repo's CLAUDE.md. Slash-only (`disable-model-invocation`). Hands work to `implementer` only for independent repos run in parallel.
- **`/pr` skill.** Writes a PR description (What, Why, Changes, Test plan) from the branch diff; base branch, footer and writing style come from your rules.
- **`implementer` agent.** Implements one well-specified task end to end, test first for every new behaviour and bug fix: red run, code, tests, lint, typecheck. It reports the red run, the files changed and the check output, copied.
- **`clean-code-python` skill.** Clean code and clean architecture rules a linter cannot see (names, functions, types, errors, layering, tests, smells). Not user-invocable; preloaded into `implementer` through its `skills` frontmatter, and Claude loads it when writing or reviewing Python code.
- **`quality_guard` hook.** PreToolUse on `Edit|Write`, a stdlib script run with `uv run --script` (about 50 ms). Denies a new `# noqa`, `# type: ignore` or `# pyright: ignore` in a Python file; asks before a new skip, xfail or `pragma: no cover`, a removed `test_` function or a lowered `fail_under`. It counts before and after the edit, so code that already carries a suppression stays editable. Plugin-wide: it applies in every session where kit-dev is enabled.

## Launch skills and agents

- **Skills** are namespaced by plugin: `/kit-orchestrate:orchestrate <args>`. The bare `/orchestrate <args>` also works while no other command uses that name. Arguments follow the name, e.g. `/orchestrate init billing-migration`, `/orchestrate billing-migration`.
- **Auto-invocation.** By default Claude can load a skill when its description matches the request. A skill with `disable-model-invocation: true` (every action skill here, `/orchestrate` included) runs only when you type it, and its description costs no context.
- **Agents** are namespaced the same way: `kit-dev:implementer`. Use that id as the Agent tool's `subagent_type`, or mention one with `@agent-kit-dev:implementer`. Don't pass `model`: the frontmatter sets it.
- Plugin agents ignore the `hooks`, `mcpServers` and `permissionMode` frontmatter fields.

## Manage them

- `/context all`: what fills the context window, item by item, skills and agents included.
- `/skill-doctor`: context cost and use count of each skill, and which ones are worth turning off.
- `/skills`: cycles a personal or project skill between `on`, `name-only`, `user-only` and `off` (saved as `skillOverrides`). It does not apply to plugin skills.
- `/plugin`, or `claude plugin enable|disable kit-orchestrate@claude-kit`: turn a whole plugin on or off.
- Per project: `enabledPlugins` in the repo's `.claude/settings.json`, e.g. `{"enabledPlugins": {"kit-orchestrate@claude-kit": false}}`.
- MCP connectors cost context too: `/mcp disable <server>` for the ones a project never uses.

## The orchestrate workflow

`/orchestrate` first reads the project's profile config: `~/.config/claude-kit/orchestrate.md` for the `default` profile, `~/.config/claude-kit/orchestrate/<name>.md` for another one (`/orchestrate init <slug> <name>` picks it, the contract's `profile:` line keeps it). The config holds `projects_root`, `archive_root`, the tracker and its stage mapping, announcements, the language and the knowledge base. Git conventions stay in your CLAUDE.md or rules.

| Command | What it does |
|---|---|
| `/orchestrate list` | One line per project: next batch, what waits on you, deadline. Writes nothing. |
| `/orchestrate init <slug>` | Questions one at a time, then the three state files. |
| `/orchestrate <slug>` | Read the three files, check PRs, tracker and worktrees, follow up what moved, then plan one batch with you and end on `/clear` + `/implement <plan>`. |

Project folder:

```text
<projects_root>/<slug>/
├── contract.md     goal, deadline, batches, out of scope, authorisations, project facts (cap 80)
├── progress.md     where we are, in flight, next, waits (cap 60, rewritten whole)
├── decisions.md    one line per decision with a link (cap 100)
└── l<n>_plan.md    the plan of a batch not yet in prod
```

No journal, no research or docs folders: git, the tracker and the chat are the history, scratch reports stay in the session scratchpad. A plan whose batch is in prod moves to `<archive_root>/<yyyy>/<slug>/`, without rewriting links.

## Add a skill or agent

1. Put it in the plugin it belongs to: `plugins/<plugin>/skills/<name>/SKILL.md` or `plugins/<plugin>/agents/<name>.md`. A new plugin needs `.claude-plugin/plugin.json` and an entry in `.claude-plugin/marketplace.json` with the same name.
2. Description in the third person, key use case first ("Runs X when Y. Not for Z."): it is all Claude sees until the skill loads, and it is cut at 1,536 characters. Agent descriptions are paid in every session: 1-3 sentences, no `<example>` blocks; guidance goes in the body.
3. `SKILL.md` under 500 lines; move detail into files it links, one level deep (`reference.md`, `templates/`).
4. `disable-model-invocation: true` for any skill with side effects or whose timing you control.
5. Agents: a fixed model, the smallest tool list, a report file written as they go, at most 10 lines returned. Agents that read code never run it.
6. Write three evals (realistic prompts, run in a fresh session with and without the plugin, `claude plugin eval`) before growing a skill. None exist yet: the skills are still changing too fast.
7. Generic only: machine or company facts go in the config file, never in the skill.
8. Check before committing:

```bash
claude plugin validate .                      # marketplace and every plugin
claude plugin validate plugins/kit-orchestrate
scripts/check_no_company_data.sh              # the whole repo; the pre-commit hook checks staged content
uvx --with pytest pytest -o pythonpath=plugins/kit-dev/hooks tests   # hook tests
```

## Company-data guard

`scripts/check_no_company_data.sh` fails when a file holds one of your forbidden patterns (company names, ticket keys, tracker hosts) or a chat id (`C...`/`U...` with a digit). It runs on the whole repo with no argument, on staged content with `--staged` (what `scripts/hooks/pre-commit` calls), or on the files you pass.

Only a clone you commit from needs it: `git -C <clone> config core.hooksPath scripts/hooks`. The patterns stay out of the repo, so publishing it reveals nothing: one extended regex per line in `~/.config/claude-kit/company-patterns.txt` (or the file `CLAUDE_KIT_PATTERNS` names), `#` for comments, matched case-insensitively. Without that file the script stops with exit 2.

## Repository layout

```text
claude-kit/
├── .claude-plugin/
│   └── marketplace.json
├── plugins/
│   ├── kit-orchestrate/
│   │   ├── .claude-plugin/plugin.json
│   │   ├── config.example.md
│   │   └── skills/orchestrate/SKILL.md
│   └── kit-dev/
│       ├── .claude-plugin/plugin.json
│       ├── agents/      implementer
│       ├── skills/      implement, pr, clean-code-python
│       └── hooks/       hooks.json, quality_guard.py
├── scripts/
│   ├── setup.sh
│   ├── check_no_company_data.sh
│   └── hooks/pre-commit
├── tests/kit_dev/   quality_guard tests
├── LICENSE
└── README.md
```
