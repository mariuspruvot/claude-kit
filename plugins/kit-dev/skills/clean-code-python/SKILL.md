---
name: clean-code-python
description: Clean code and clean architecture rules for Python. Use when writing, simplifying or reviewing Python code. Loaded by /implement in Python repos and preloaded by the implementer agent.
user-invocable: false
---

# Clean code in Python

The project's CLAUDE.md, its linters and the code around the change win over this file. These rules cover what a linter cannot see. They describe the target; apply them to the code you write or touch, never as a sweep of the whole repository.

## Before writing code

The goal is the smallest change that fully solves the task: code that does not exist needs no review, test or maintenance. So prefer, in that spirit, not building what is not needed (say so), reusing what the same service and layer already has, and using the standard library, the framework or an installed dependency over a reimplementation. Reuse never justifies an import across services, partners or layers that are independent: duplication is cheaper than the wrong coupling.

## Names

- A name says what the value is in the domain: `pending_operations`, not `data`, `result`, `items`, `tmp`.
- Use the project's domain vocabulary (glossary, lexicon, ADRs) over a synonym you prefer. One concept, one name, everywhere.
- A function name is a verb phrase that tells the whole truth: `load_offer` does not also write; if it does, rename it or split it.
- Booleans read as predicates: `is_expired`, `has_contract`. No negative names (`not_valid`).
- No abbreviations except universal ones (`id`, `url`, `http`, `db`).

## Functions

- One job per function. If its description needs "and", split it.
- Over ~30 lines or 3 levels of nesting is a signal: extract named helpers, use guard clauses and return early.
- No boolean flag parameters (`send(msg, True)`): two functions, or an enum.
- Many parameters: bundle the knobs into a frozen dataclass rather than growing the signature.
- Dispatch on a state, enum or literal value with `match`/`case` (with guards when needed), not an `if`/`elif` chain of equality tests. End with `case _:` raising, or use `assert_never` on an enum so a new member fails the type check.
- Pure computation apart from I/O: a function that decides should not also fetch or write.

## Types and data

- No `Any`, no `cast` to silence the checker, no `# type: ignore`, no `# noqa`: fix the code. If a library forces it, wrap the library at the edge.
- Model domain values with types: a frozen dataclass or a pydantic model at the boundary, an `Enum` or `Literal` for closed sets, `NewType` for ids that must not mix.
- Parse, don't validate: turn raw input (dicts, JSON, env) into typed objects once, at the edge; the core never receives a raw `dict`.
- Make illegal states unrepresentable: two optional fields that are always set together are one optional object.
- Immutable by default (`frozen=True`, tuples); mutate only where it is the point.

## Errors

- Fail loud and early. No bare `except`, no `except Exception: pass`, no returning `None` to mean "it failed".
- Catch only what you can handle, at the level that can handle it; let the rest propagate.
- Raise domain exceptions with the context needed to act (which id, which partner, which state), chained with `raise ... from err`.
- No None-checks for values that cannot be None: tighten the type instead.

## Architecture

- Dependencies point inwards: entry points (API, worker, CLI) → application/composition → adapters (database, HTTP clients) → domain. The domain imports the standard library and modelling libraries only, never a framework, an ORM or an HTTP client.
- The domain defines the ports (a `Protocol` for "what I need"); adapters implement them. Wiring happens in one composition place, not scattered constructors.
- Dependencies are explicit constructor or function parameters, mandatory, never `= None` with a hidden default and never a module-level singleton reached from inside.
- Keep the vocabulary of a partner or a library inside its adapter: translate to domain types at the boundary.
- No abstraction without a second use or a test that needs it: no interface with one implementation and no test double, no factory for one class, no "manager" or "utils" module that grows by accretion.
- Respect the existing layering contracts (import-linter, architecture tests). Never weaken one to make a change pass.

## Tests

- Test behaviour through the public interface, not private helpers or call sequences.
- Test doubles are small hand-written fakes implementing the port, not `unittest.mock` / `MagicMock`.
- One behaviour per test, named after it: `test_expired_offer_is_rejected`. Arrange, act, assert, visible in the test (DAMP over DRY).
- A bug fix starts with a test that fails for the reason of the bug.
- Never delete, skip or loosen an assertion to make a change pass; never lower a coverage threshold.

## Comments and docs

- Comments say why (a constraint, a partner quirk, a trade-off), never what the next line does.
- No commented-out code, no TODO without an owner or a link.
- Docstrings on public functions whose contract is not obvious from the name and types.

## Smells to act on

| Smell | Move |
|---|---|
| Nesting 3+ levels | Guard clauses, extract a named predicate or helper |
| `if/elif` chain on one value | `match`/`case` with `assert_never` or `case _: raise` |
| Same 5+ lines in two places | Extract a function, unless the two will diverge (then keep and say why) |
| Flag parameter | Two functions or an enum |
| Raw `dict` crossing a layer | Typed model at the boundary |
| Wrapper that only forwards | Inline it |
| Speculative extension point | Remove it; add it back when a second case exists |
| Dead branch, unused symbol | Delete it once you have checked no caller exists |
| Comment explaining what | Rename or extract until it is unnecessary |
