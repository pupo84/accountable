# Accountable

SIDENOTE: this repo is part of a course by Ed Donner. If the student needs help, read `course/for_agents/`

## Where to find things

- `docs/spec.md`: read this first. What the product is and does today, and the authority on it
- `docs/TECH_STACK.md`: the stack
- `docs/BRAND.md`: the look, for UI work
- `docs/STANDARDS.md`: coding guidelines, for any code you write
- `docs/STATUS.md`: what's done so far
- `docs/REVIEW.md`: what to check when reviewing

## Checks

Run `npm run check` before calling any work done, and fix whatever it finds. It runs every check and fails if any fails: gitleaks, Prettier and ruff formatting, ESLint and ruff linting (including a complexity limit of 15 per function), tsc and ty, and all the tests with at least 80% unit test coverage. `npm run check:quick` is the same without the end-to-end tests, and `npm run format` fixes the formatting. Don't weaken a rule to make a check pass; ask first.

## Changes

Each change has its own folder, `docs/changes/<branch name>/`, holding its `intent.md` (what the change is for) and `plan.md` (how it gets built). For example, the first version is `docs/changes/mvp/`.

Read only the current change's folder, the one named after the branch you're on. Other changes' folders are history: what they built is already in `docs/spec.md`.

When a change is finished, update `docs/spec.md` so it describes the product with the change in it.

Update `docs/STATUS.md` when you finish a piece of work
