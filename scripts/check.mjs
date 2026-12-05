// Runs every check, even after one fails, then lists what failed. `--quick` leaves out the end-to-end tests.
import { spawnSync } from "node:child_process";

const quick = process.argv.includes("--quick");

const checks = [
  ["Secrets (gitleaks)", "npm run check:secrets"],
  ["Formatting (Prettier, ruff format)", "npm run check:format"],
  ["Linting (ESLint, ruff check)", "npm run check:lint"],
  ["Types (tsc, ty)", "npm run check:types"],
  ["Backend unit tests (pytest)", "npm run test:backend"],
  ["Frontend unit tests (Vitest)", "npm run test:frontend"],
  ...(quick ? [] : [["End-to-end tests (Playwright)", "npm run test:e2e"]]),
];

const failed = checks
  .filter(([name, command]) => {
    console.log(`\n=== ${name}`);
    return spawnSync(command, { stdio: "inherit", shell: true }).status !== 0;
  })
  .map(([name]) => name);

console.log("\n=== Summary");
for (const [name] of checks) console.log(`${failed.includes(name) ? "FAIL" : "pass"}  ${name}`);
process.exitCode = failed.length ? 1 : 0;
