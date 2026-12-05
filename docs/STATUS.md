The project has not yet started.

- Docs reorganized for future changes: `docs/spec.md` describes the whole product, and each change has its own folder in `docs/changes/` (the first is `docs/changes/mvp/`).
- Checks added: `npm run check` (gitleaks; Prettier and ESLint with the TypeScript, React Hooks and accessibility rules; ruff format and ruff check; a complexity limit of 15 per function; tsc and ty; `npm test` with at least 80% unit test coverage), `npm run check:quick` (the same without the end-to-end tests) and `npm run format`. The backend has unit tests (pytest, 99% coverage). The frontend and `e2e/` have no code yet: their checks are set up and pass while empty, and apply as soon as code is added.
