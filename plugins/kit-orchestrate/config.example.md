# claude-kit orchestrate: machine config

<!-- Copy to ~/.config/claude-kit/orchestrate.md (profile `default`) or
~/.config/claude-kit/orchestrate/<name>.md (profile `<name>`, chosen at `init <slug> <name>`).
One fact per line. Git conventions (base branches, branch names, commit format) belong in your
CLAUDE.md or rules, where /implement reads them too. Project facts go in the project's contract.md. -->

## Paths

- projects_root: `~/notes/projects` (one folder per project: `<projects_root>/<slug>/`)
- archive_root: `~/notes/archive` (plans of batches in prod move to `<archive_root>/<yyyy>/<slug>/`)
- notes rules: none (or a file to read before creating any file, e.g. `~/notes/CLAUDE.md`)
- link style: relative Markdown links
- board: `none` (or `kanban`: a `<slug>_board.md` per project for Obsidian's Kanban plugin, a view kept by `/orchestrate`, never a source)

## Tracker

- tracker: `github` (one of `jira`, `github`, `none`)
- read status: `gh issue list --search "<numbers>" --json number,state,labels`
- stage mapping: plan validated = open; PR open = open, linked PR; in prod = closed
- writes without asking: only the project's standing authorisations in `contract.md`
- comment format: `Tracking | <project> | <YYYY-MM-DD>`, a blank line, then the proof

## Ticket context

- agent: `Explore` (or your own read-only agent that reads tickets and linked docs)

## Announcements

- release announcement: none (or the channel, the format, and whether it is sent or drafted)
- other chat posts: always drafts for the user

## Language

- to the user: English
- files, plans, commits, PRs, tracker comments: English

## Knowledge base

- none (or the index file where durable facts go; proposals are drafts, the user publishes them)
